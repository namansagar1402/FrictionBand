"""Parsing of both NSE F&O bhavcopy layouts into canonical Quote records."""
from __future__ import annotations

import dataclasses
import datetime as dt
import math
import zipfile
from collections.abc import Iterator
from pathlib import Path

import pytest

from frictionband.ingest.bhavcopy import (
    FORMAT_OLD,
    FORMAT_UDIFF,
    Quote,
    detect_format,
    parse_old_date,
    read_quotes,
)

OLD_COLUMNS = ("INSTRUMENT,SYMBOL,EXPIRY_DT,STRIKE_PR,OPTION_TYP,OPEN,HIGH,LOW,CLOSE,SETTLE_PR,"
               "CONTRACTS,VAL_INLAKH,OPEN_INT,CHG_IN_OI,TIMESTAMP")
UDIFF_COLUMNS = ("TradDt,BizDt,Sgmt,Src,FinInstrmTp,FinInstrmId,ISIN,TckrSymb,SctySrs,XpryDt,"
                 "FininstrmActlXpryDt,StrkPric,OptnTp,FinInstrmNm,OpnPric,HghPric,LwPric,ClsPric,LastPric,"
                 "PrvsClsgPric,UndrlygPric,SttlmPric,OpnIntrst,ChngInOpnIntrst,TtlTradgVol,TtlTrfVal,"
                 "TtlNbOfTxsExctd,SsnId,NewBrdLotQty,Rmks,Rsvd1,Rsvd2,Rsvd3,Rsvd4")

# The same three contracts on the same day, written in each layout.
OLD_ROWS = (
    "FUTIDX,NIFTY,29-Aug-2019,0,XX,11000,11050,10900,10950.5,10948.1,1500,99.5,750000,-1200,29-AUG-2019",
    "OPTIDX,NIFTY,29-Aug-2019,10900,CE,60,70,40,49.25,0,2500,10.5,300000,5000,29-AUG-2019",
    "OPTIDX,NIFTY,05-Sep-2019,11000,PE,80,95,70,88.4,88.4,40,1.5,90000,150,29-AUG-2019",
    "OPTIDX,BANKNIFTY,29-Aug-2019,27500,CE,10,12,8,9.5,0,700,4.5,12000,10,29-AUG-2019",
    "FUTSTK,ACC,29-Aug-2019,0,XX,1500,1510,1490,1502,1502,100,6.5,4000,10,29-AUG-2019",
)
UDIFF_ROWS = (
    "2019-08-29,2019-08-29,FO,NSE,IDF,1,,NIFTY,,2019-08-29,2019-08-29,,,NIFTY19AUGFUT,11000,11050,10900,"
    "10950.5,10950,10900,10948,10948.1,750000,-1200,1500,99.5,900,F1,75,,,,,",
    "2019-08-29,2019-08-29,FO,NSE,IDO,2,,NIFTY,,2019-08-29,2019-08-29,10900.00,CE,NIFTY19AUG10900CE,60,70,"
    "40,49.25,49,55,10948,0,300000,5000,2500,10.5,800,F1,75,,,,,",
    "2019-08-29,2019-08-29,FO,NSE,IDO,3,,NIFTY,,2019-09-05,2019-09-05,11000.00,PE,NIFTY19SEP11000PE,80,95,"
    "70,88.4,88,85,10948,88.4,90000,150,40,1.5,30,F1,75,,,,,",
    "2019-08-29,2019-08-29,FO,NSE,IDO,4,,BANKNIFTY,,2019-08-29,2019-08-29,27500.00,CE,BANKNIFTY19AUG27500CE,"
    "10,12,8,9.5,9.5,9,27600,0,12000,10,700,4.5,60,F1,20,,,,,",
    "2019-08-29,2019-08-29,FO,NSE,STF,5,,ACC,,2019-08-29,2019-08-29,,,ACC19AUGFUT,1500,1510,1490,1502,1502,"
    "1500,1501,1502,4000,10,100,6.5,50,F1,400,,,,,",
)


def write_zip(path: Path, header: str, rows: tuple[str, ...], line_end: str = "\n") -> Path:
    text = line_end.join((header, *rows)) + line_end
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(path.name.removesuffix(".zip"), text)
    return path


def old_zip(directory: Path, trailing_comma: bool = True, name: str = "fo29AUG2019bhav.csv.zip") -> Path:
    suffix = "," if trailing_comma else ""
    return write_zip(directory / name, OLD_COLUMNS + suffix, tuple(row + suffix for row in OLD_ROWS))


def udiff_zip(directory: Path, name: str = "BhavCopy_NSE_FO_0_0_0_20190829_F_0000.csv.zip") -> Path:
    return write_zip(directory / name, UDIFF_COLUMNS, UDIFF_ROWS)


def test_detect_format_recognises_old_header_with_trailing_empty_column() -> None:
    header = [*OLD_COLUMNS.split(","), ""]

    assert detect_format(header) == FORMAT_OLD


def test_detect_format_recognises_udiff_header() -> None:
    header = UDIFF_COLUMNS.split(",")

    assert detect_format(header) == FORMAT_UDIFF


def test_detect_format_tolerates_padding_and_byte_order_mark() -> None:
    header = ["﻿INSTRUMENT", " SYMBOL ", *OLD_COLUMNS.split(",")[2:]]

    assert detect_format(header) == FORMAT_OLD


def test_detect_format_rejects_unknown_header() -> None:
    with pytest.raises(ValueError, match="unrecognised bhavcopy header"):
        detect_format(["Date", "Open", "Close"])


def test_parse_old_date_accepts_both_casings_used_by_the_exchange() -> None:
    assert parse_old_date("29-Aug-2019") == dt.date(2019, 8, 29)
    assert parse_old_date("29-AUG-2019") == dt.date(2019, 8, 29)
    assert parse_old_date(" 05-sep-2019 ") == dt.date(2019, 9, 5)


def test_parse_old_date_rejects_garbage() -> None:
    with pytest.raises(ValueError):
        parse_old_date("2019-08-29")


def test_read_quotes_parses_old_format_rows_for_requested_symbols(tmp_path: Path) -> None:
    path = old_zip(tmp_path)

    quotes = list(read_quotes(path, ("NIFTY",)))

    assert quotes == [
        Quote(dt.date(2019, 8, 29), "NIFTY", "FUT", dt.date(2019, 8, 29), 0.0, 10950.5, 10948.1,
              1500.0, 750000.0, None, FORMAT_OLD),
        Quote(dt.date(2019, 8, 29), "NIFTY", "CE", dt.date(2019, 8, 29), 10900.0, 49.25, 0.0,
              2500.0, 300000.0, None, FORMAT_OLD),
        Quote(dt.date(2019, 8, 29), "NIFTY", "PE", dt.date(2019, 9, 5), 11000.0, 88.4, 88.4,
              40.0, 90000.0, None, FORMAT_OLD),
    ]


def test_read_quotes_gives_same_records_with_and_without_trailing_empty_column(tmp_path: Path) -> None:
    with_comma = old_zip(tmp_path, trailing_comma=True, name="with.zip")
    without_comma = old_zip(tmp_path, trailing_comma=False, name="without.zip")

    first = list(read_quotes(with_comma, ("NIFTY", "BANKNIFTY")))
    second = list(read_quotes(without_comma, ("NIFTY", "BANKNIFTY")))

    assert len(first) == 4
    assert first == second


def test_read_quotes_parses_udiff_rows_with_lot_size_and_future_kind(tmp_path: Path) -> None:
    path = udiff_zip(tmp_path)

    quotes = list(read_quotes(path, ("NIFTY",)))

    assert [quote.kind for quote in quotes] == ["FUT", "CE", "PE"]
    assert quotes[0] == Quote(dt.date(2019, 8, 29), "NIFTY", "FUT", dt.date(2019, 8, 29), 0.0, 10950.5,
                              10948.1, 1500.0, 750000.0, 75.0, FORMAT_UDIFF)
    assert quotes[2].expiry == dt.date(2019, 9, 5)
    assert quotes[2].strike == 11000.0
    assert quotes[2].volume == 40.0


def test_both_formats_yield_equivalent_quotes_for_equivalent_content(tmp_path: Path) -> None:
    symbols = ("NIFTY", "BANKNIFTY", "ACC")
    old = list(read_quotes(old_zip(tmp_path), symbols))
    udiff = list(read_quotes(udiff_zip(tmp_path), symbols))

    comparable = [dataclasses.replace(quote, source_format=FORMAT_OLD, lot_size=None) for quote in udiff]

    assert len(old) == 5
    assert comparable == old
    assert {quote.source_format for quote in udiff} == {FORMAT_UDIFF}


def test_format_is_detected_from_header_not_from_file_name_or_date(tmp_path: Path) -> None:
    old_named_as_udiff = old_zip(tmp_path, name="BhavCopy_NSE_FO_0_0_0_20260401_F_0000.csv.zip")
    udiff_named_as_old = udiff_zip(tmp_path, name="fo29AUG2019bhav.csv.zip")

    first = next(read_quotes(old_named_as_udiff, ("NIFTY",)))
    second = next(read_quotes(udiff_named_as_old, ("NIFTY",)))

    assert first.source_format == FORMAT_OLD
    assert second.source_format == FORMAT_UDIFF


def test_read_quotes_is_lazy_and_skips_unrequested_symbols(tmp_path: Path) -> None:
    path = old_zip(tmp_path)

    result = read_quotes(path, ("BANKNIFTY",))

    assert isinstance(result, Iterator)
    assert [quote.symbol for quote in result] == ["BANKNIFTY"]


def test_read_quotes_maps_unparseable_numbers_to_nan_and_handles_crlf(tmp_path: Path) -> None:
    row = "OPTIDX,NIFTY,29-Aug-2019,10900,CE,-,-,-,-,0,0,0,300000,0,29-AUG-2019,"
    path = write_zip(tmp_path / "odd.zip", OLD_COLUMNS + ",", (row,), line_end="\r\n")

    quotes = list(read_quotes(path, ("NIFTY",)))

    assert len(quotes) == 1
    assert math.isnan(quotes[0].close)
    assert quotes[0].volume == 0.0
    assert quotes[0].open_interest == 300000.0


def test_read_quotes_skips_option_rows_of_unknown_type(tmp_path: Path) -> None:
    row = "OPTSTK,ACC,29-Aug-2019,1500,CA,1,1,1,1,1,5,0.1,100,0,29-AUG-2019,"
    path = write_zip(tmp_path / "american.zip", OLD_COLUMNS + ",", (row,))

    assert list(read_quotes(path, ("ACC",))) == []


def test_read_quotes_raises_on_unknown_layout(tmp_path: Path) -> None:
    path = write_zip(tmp_path / "other.zip", "Date,Open,Close", ("2019-08-29,1,2",))

    with pytest.raises(ValueError, match="other.zip"):
        list(read_quotes(path, ("NIFTY",)))


def test_read_quotes_names_the_path_of_a_file_that_is_not_a_zip_archive(tmp_path: Path) -> None:
    path = tmp_path / "fo29AUG2019bhav.csv.zip"
    path.write_bytes(b"<html>Access denied</html>")

    with pytest.raises(ValueError) as caught:
        list(read_quotes(path, ("NIFTY",)))

    assert str(path) in str(caught.value)
    assert "zip" in str(caught.value)


def test_read_quotes_names_the_path_of_a_truncated_archive(tmp_path: Path) -> None:
    whole = old_zip(tmp_path).read_bytes()
    path = tmp_path / "cut_short.zip"
    path.write_bytes(whole[: len(whole) // 2])

    with pytest.raises(ValueError) as caught:
        list(read_quotes(path, ("NIFTY",)))

    assert str(path) in str(caught.value)


def test_read_quotes_names_the_path_of_an_archive_whose_member_is_damaged(tmp_path: Path) -> None:
    damaged = bytearray(old_zip(tmp_path).read_bytes())
    start = damaged.index(b"OPTIDX,NIFTY")
    damaged[start:start + 6] = b"XXXXXX"                       # stored member no longer matches its checksum
    path = tmp_path / "damaged.zip"
    path.write_bytes(bytes(damaged))

    with pytest.raises(ValueError) as caught:
        list(read_quotes(path, ("NIFTY",)))

    assert str(path) in str(caught.value)


def test_read_quotes_names_the_path_of_an_archive_with_no_member(tmp_path: Path) -> None:
    path = tmp_path / "empty.zip"
    with zipfile.ZipFile(path, "w"):
        pass

    with pytest.raises(ValueError) as caught:
        list(read_quotes(path, ("NIFTY",)))

    assert str(path) in str(caught.value)
    assert "empty" in str(caught.value)


def test_read_quotes_reports_file_and_line_for_a_bad_date(tmp_path: Path) -> None:
    row = "OPTIDX,NIFTY,not-a-date,10900,CE,1,1,1,1,0,5,0.1,100,0,29-AUG-2019,"
    path = write_zip(tmp_path / "bad.zip", OLD_COLUMNS + ",", (row,))

    with pytest.raises(ValueError, match=r"bad\.zip.*line 2"):
        list(read_quotes(path, ("NIFTY",)))
