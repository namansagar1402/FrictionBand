"""Builders for tiny synthetic bhavcopy archives, and the real-data marker."""
from __future__ import annotations

import datetime as dt
import zipfile
from collections.abc import Callable, Iterable
from pathlib import Path

import pytest

MONTHS = ("JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC")
OLD_HEADER = ("INSTRUMENT,SYMBOL,EXPIRY_DT,STRIKE_PR,OPTION_TYP,OPEN,HIGH,LOW,CLOSE,SETTLE_PR,"
              "CONTRACTS,VAL_INLAKH,OPEN_INT,CHG_IN_OI,TIMESTAMP,")
UDIFF_HEADER = ("TradDt,BizDt,Sgmt,Src,FinInstrmTp,FinInstrmId,ISIN,TckrSymb,SctySrs,XpryDt,"
                "FininstrmActlXpryDt,StrkPric,OptnTp,FinInstrmNm,OpnPric,HghPric,LwPric,ClsPric,LastPric,"
                "PrvsClsgPric,UndrlygPric,SttlmPric,OpnIntrst,ChngInOpnIntrst,TtlTradgVol,TtlTrfVal,"
                "TtlNbOfTxsExctd,SsnId,NewBrdLotQty,Rmks,Rsvd1,Rsvd2,Rsvd3,Rsvd4")

# (symbol, expiry, kind, strike, close, settle, contracts, open_interest)
OldLeg = tuple[str, dt.date, str, float, float, float, float, float]
# (symbol, expiry, kind, strike, close, lots, open_interest, lot_size)
UdiffLeg = tuple[str, dt.date, str, float, float, float, float, float]


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line(
        "markers",
        "realdata: needs the downloaded NSE archives (FRICTIONBAND_RAW_OLD / FRICTIONBAND_RAW_UDIFF)")


def old_date(day: dt.date, upper: bool) -> str:
    month = MONTHS[day.month - 1]
    return f"{day.day:02d}-{month if upper else month.title()}-{day.year}"


def old_line(day: dt.date, leg: OldLeg) -> str:
    symbol, expiry, kind, strike, close, settle, contracts, open_interest = leg
    instrument, option_type = ("FUTIDX", "XX") if kind == "FUT" else ("OPTIDX", kind)
    return (f"{instrument},{symbol},{old_date(expiry, False)},{strike:g},{option_type},0,0,0,{close!r},"
            f"{settle!r},{contracts:g},0,{open_interest:g},0,{old_date(day, True)},")


def udiff_line(day: dt.date, leg: UdiffLeg) -> str:
    symbol, expiry, kind, strike, close, lots, open_interest, lot_size = leg
    is_future = kind == "FUT"
    return (f"{day.isoformat()},{day.isoformat()},FO,NSE,{'IDF' if is_future else 'IDO'},1,,{symbol},,"
            f"{expiry.isoformat()},{expiry.isoformat()},{'' if is_future else f'{strike:.2f}'},"
            f"{'' if is_future else kind},NAME,0,0,0,{close!r},0,0,0,{close!r},{open_interest:g},0,{lots:g},"
            f"0,0,F1,{lot_size:g},,,,,")


def write_archive(path: Path, header: str, lines: Iterable[str]) -> Path:
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(path.name.removesuffix(".zip"), "\n".join((header, *lines)) + "\n")
    return path


@pytest.fixture
def write_old_zip() -> Callable[[Path, dt.date, Iterable[OldLeg]], Path]:
    def write(directory: Path, day: dt.date, legs: Iterable[OldLeg]) -> Path:
        name = f"fo{day.day:02d}{MONTHS[day.month - 1]}{day.year}bhav.csv.zip"
        return write_archive(directory / name, OLD_HEADER, (old_line(day, leg) for leg in legs))
    return write


@pytest.fixture
def write_udiff_zip() -> Callable[[Path, dt.date, Iterable[UdiffLeg]], Path]:
    def write(directory: Path, day: dt.date, legs: Iterable[UdiffLeg]) -> Path:
        name = f"BhavCopy_NSE_FO_0_0_0_{day:%Y%m%d}_F_0000.csv.zip"
        return write_archive(directory / name, UDIFF_HEADER, (udiff_line(day, leg) for leg in legs))
    return write
