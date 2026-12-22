from collections.abc import Iterable
from enum import StrEnum
from importlib.resources import files
from pathlib import Path
from random import Random
from typing import NamedTuple

from .locales import Locale


class Gender(StrEnum):
    ANY = "any"
    MALE = "male"
    FEMALE = "female"
    UNISEX = "unisex"


class Stats(NamedTuple):
    male: int
    female: int
    unisex: int
    last: int

    @property
    def first(self) -> int:
        return self.male + self.female + self.unisex


def _ascii_mode(ascii: bool, native: bool | None) -> bool:
    if native and ascii:
        raise ValueError("Choose either native or ASCII spelling")
    return ascii or native is False


def _parse(line: str) -> tuple[Locale, list[list[str]]]:
    code, *fields = line.rstrip("\r\n").split("\t")
    groups = [field.split("|") if field else [] for field in fields]
    if len(groups) != 4 or not any(groups[:3]) or not groups[3] or code == "MIXED":
        raise ValueError(f"Malformed locale: {code}")
    return Locale(code), groups


class Faker:
    def __init__(self, path: str | Path | None = None, seed: int | None = None) -> None:
        self._rng = Random(seed)
        self._data: dict[Locale, list[list[str]]] = {}
        source = Path(path) if path else files(__package__).joinpath("lite.tsv")
        with source.open("r", encoding="utf-8") as stream:
            self._load(stream)

    def _load(self, stream: Iterable[str]) -> None:
        for line in stream:
            code, groups = _parse(line)
            if code in self._data:
                raise ValueError(f"Repeated locale: {code}")
            self._data[code] = groups
        if not self._data:
            raise ValueError("Empty dataset")

    def locales(self) -> tuple[Locale, ...]:
        return tuple(self._data)

    def stats(self, locale: Locale | str = Locale.MIXED) -> Stats:
        code = Locale(locale)
        rows = self._data.values() if code == Locale.MIXED else [self._data[code]]
        return Stats(*(sum(len(row[i]) for row in rows) for i in range(4)))

    def _select(self, locale: str, gender: str, rng: Random) -> tuple[list[list[str]], int]:
        code = Locale(locale)
        index = tuple(Gender).index(Gender(gender)) - 1
        if code == Locale.MIXED:
            choices = [row for row in self._data.values() if index < 0 or row[index]]
            if not choices:
                raise ValueError(f"No names for {gender}")
            return rng.choice(choices), index
        row = self._data[code]
        if index >= 0 and not row[index]:
            raise ValueError(f"No {gender} names for {code}")
        return row, index

    @staticmethod
    def _pick(row: list[list[str]], index: int, ascii: bool, rng: Random) -> str:
        groups = row[:3] if index < 0 else [row[index]]
        position = rng.randrange(sum(map(len, groups)))
        for group in groups:
            if position < len(group):
                native, _, folded = group[position].partition("~")
                return folded if ascii and folded else native
            position -= len(group)
        raise ValueError("Missing name")

    def first_name(
        self,
        locale: str = Locale.MIXED,
        gender: str = Gender.ANY,
        ascii: bool = False,
        *,
        native: bool | None = None,
    ) -> str:
        ascii = _ascii_mode(ascii, native)
        return self._pick(*self._select(locale, gender, self._rng), ascii, self._rng)

    def last_name(
        self, locale: str = Locale.MIXED, ascii: bool = False, *, native: bool | None = None
    ) -> str:
        ascii = _ascii_mode(ascii, native)
        row, _ = self._select(locale, Gender.ANY, self._rng)
        return self._pick(row, 3, ascii, self._rng)

    def full_name(
        self,
        locale: str = Locale.MIXED,
        gender: str = Gender.ANY,
        ascii: bool = False,
        *,
        native: bool | None = None,
    ) -> str:
        ascii = _ascii_mode(ascii, native)
        row, index = self._select(locale, gender, self._rng)
        return self._pick(row, index, ascii, self._rng) + " " + self._pick(row, 3, ascii, self._rng)

_default = Faker()
first_name = _default.first_name
last_name = _default.last_name
full_name = _default.full_name
locales = _default.locales
stats = _default.stats
