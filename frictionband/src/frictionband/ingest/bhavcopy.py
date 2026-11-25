"""Parse NSE F&O bhavcopy archives of either layout into canonical quotes.

Two layouts exist: the old one (until July 2024) and UDiFF (from July 2024).
The layout is recognised from the CSV header, never from the file name or date.

Units follow the exchange files: ``volume`` is traded contracts (lots) and
``open_interest`` is in units of the underlying, in both layouts. An untraded
UDiFF strike carries the previous close and a theoretical settlement price, so
callers must filter legs on ``volume``.
"""
from __future__ import annotations

import csv
import datetime as dt
import io
import math
import zipfile
from collections.abc import Callable, Collection, Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path

FORMAT_OLD = "old"
FORMAT_UDIFF = "udiff"
KIND_FUTURE = "FUT"
OPTION_KINDS = ("CE", "PE")
ENCODING = "utf-8-sig"

OLD_REQUIRED = ("INSTRUMENT", "SYMBOL", "EXPIRY_DT", "STRIKE_PR", "OPTION_TYP", "CLOSE", "SETTLE_PR",
                "CONTRACTS", "OPEN_INT", "TIMESTAMP")
UDIFF_REQUIRED = ("TradDt", "TckrSymb", "XpryDt", "StrkPric", "OptnTp", "ClsPric", "SttlmPric",
                  "OpnIntrst", "TtlTradgVol", "NewBrdLotQty")
MONTHS = {name: number for number, name in enumerate(
    ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"), start=1)}


@dataclass(frozen=True, slots=True)
class Quote:
    """One contract on one trading day, in the same terms for both layouts."""

    day: dt.date
    symbol: str
    kind: str                 # "FUT", "CE" or "PE"
    expiry: dt.date
    strike: float             # 0.0 for futures
    close: float
    settle: float
    volume: float             # contracts (lots) traded
    open_interest: float      # units of the underlying
    lot_size: float | None    # units per contract; not published in the old layout
    source_format: str        # FORMAT_OLD or FORMAT_UDIFF


RowParser = Callable[[Sequence[str]], Quote | None]


def to_float(text: str | None) -> float:
    """Number in a cell, or NaN when the cell is empty or not numeric."""
    if text is None:
        return math.nan
    try:
        return float(text)
    except ValueError:
        return math.nan


def parse_old_date(text: str) -> dt.date:
    """Date written as 29-Aug-2019 or 29-AUG-2019, independent of the system locale."""
    parts = text.strip().split("-")
    if len(parts) != 3 or parts[1].lower() not in MONTHS:
        raise ValueError(f"not a dd-Mon-yyyy date: {text!r}")
    return dt.date(int(parts[2]), MONTHS[parts[1].lower()], int(parts[0]))


def clean_header(header: Sequence[str]) -> list[str]:
    return [name.strip().lstrip("﻿") for name in header]


def detect_format(header: Sequence[str]) -> str:
    """Layout of a bhavcopy CSV, judged only by its column names."""
    names = set(clean_header(header))
    if names.issuperset(UDIFF_REQUIRED):
        return FORMAT_UDIFF
    if names.issuperset(OLD_REQUIRED):
        return FORMAT_OLD
    raise ValueError(f"unrecognised bhavcopy header: {list(header)[:8]}")


def old_row_parser(header: Sequence[str], symbols: Collection[str]) -> RowParser:
    (instrument, symbol, expiry, strike, option, close, settle, contracts, interest,
     stamp) = (header.index(name) for name in OLD_REQUIRED)

    def parse(row: Sequence[str]) -> Quote | None:
        name = row[symbol].strip()
        if name not in symbols:
            return None
        is_future = row[instrument].strip().upper().startswith(KIND_FUTURE)
        kind = KIND_FUTURE if is_future else row[option].strip().upper()
        if kind != KIND_FUTURE and kind not in OPTION_KINDS:
            return None
        return Quote(parse_old_date(row[stamp]), name, kind, parse_old_date(row[expiry]),
                     0.0 if is_future else to_float(row[strike]), to_float(row[close]),
                     to_float(row[settle]), to_float(row[contracts]), to_float(row[interest]),
                     None, FORMAT_OLD)
    return parse


def udiff_row_parser(header: Sequence[str], symbols: Collection[str]) -> RowParser:
    (day, symbol, expiry, strike, option, close, settle, interest, lots,
     lot_size) = (header.index(name) for name in UDIFF_REQUIRED)

    def parse(row: Sequence[str]) -> Quote | None:
        name = row[symbol].strip()
        if name not in symbols:
            return None
        option_type = row[option].strip().upper()
        is_future = option_type not in OPTION_KINDS
        return Quote(dt.date.fromisoformat(row[day].strip()), name, KIND_FUTURE if is_future else option_type,
                     dt.date.fromisoformat(row[expiry].strip()), 0.0 if is_future else to_float(row[strike]),
                     to_float(row[close]), to_float(row[settle]), to_float(row[lots]),
                     to_float(row[interest]), to_float(row[lot_size]), FORMAT_UDIFF)
    return parse


def row_parser(header: Sequence[str], symbols: Collection[str]) -> RowParser:
    names = clean_header(header)
    wanted = frozenset(symbols)
    if detect_format(names) == FORMAT_UDIFF:
        return udiff_row_parser(names, wanted)
    return old_row_parser(names, wanted)


def read_quotes(path: Path, symbols: Collection[str]) -> Iterator[Quote]:
    """Quotes for the given symbols from one bhavcopy zip (its first member), in file order.

    ``ValueError`` naming the file is raised for an archive that cannot be read
    or has no member, as it is for an unknown layout or a malformed line.
    """
    try:
        yield from member_quotes(path, symbols)
    except zipfile.BadZipFile as error:
        raise ValueError(f"{path}: not a readable zip archive ({error})") from error


def member_quotes(path: Path, symbols: Collection[str]) -> Iterator[Quote]:
    with zipfile.ZipFile(path) as archive:
        members = archive.namelist()
        if not members:
            raise ValueError(f"{path}: archive is empty")
        with archive.open(members[0]) as handle:
            reader = csv.reader(io.TextIOWrapper(handle, encoding=ENCODING, errors="replace", newline=""))
            header = next(reader, None)
            if header is None:
                raise ValueError(f"{path.name}: no header row")
            try:
                parse = row_parser(header, symbols)
            except ValueError as error:
                raise ValueError(f"{path.name}: {error}") from error
            width = len(header)
            for row in reader:
                if not row:
                    continue
                if len(row) < width:
                    row = row + [""] * (width - len(row))
                try:
                    quote = parse(row)
                except ValueError as error:
                    raise ValueError(f"{path.name}, line {reader.line_num}: {error}") from error
                if quote is not None:
                    yield quote
