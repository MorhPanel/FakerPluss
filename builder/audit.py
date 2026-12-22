import csv
import hashlib
import json
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any, TypedDict, cast
from zipfile import ZipFile

from normalization import POLICY, comparison_key, display_name
from quality import DATA, GENDERS, RAW, identity
from sources import ISO


class Locale(TypedDict):
    country: str
    first_names: dict[str, list[str]]
    last_names: list[str]


type Counts = dict[str, int]


class Summary(TypedDict):
    countries_count: int
    total_first_names: int
    total_last_names: int
    unique_first_names: int
    unique_last_names: int
    distinct_first_spellings: int
    distinct_last_spellings: int
    countries: dict[str, Counts]


def baseline(filename: str = "baseline.zip") -> Iterator[Locale]:
    with ZipFile(RAW / filename) as archive:
        for member in sorted(archive.namelist()):
            if member.startswith("locales/") and member.endswith(".json"):
                yield json.loads(archive.read(member))


def verify_inputs() -> None:
    with (RAW / "checksums.csv").open(encoding="utf8") as stream:
        for row in csv.DictReader(stream):
            path = (RAW / row["path"]).resolve()
            if not path.is_relative_to(RAW.resolve()):
                raise ValueError("Invalid snapshot path")
            with path.open("rb") as source:
                if hashlib.file_digest(source, "sha256").hexdigest() != row["sha256"]:
                    raise ValueError(f"Changed input: {path.name}")


def unique_fields(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Repeated JSON object key")
    return result


def read_json(path: Path) -> dict[str, Any]:
    try:
        item = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_fields)
    except ValueError as error:
        raise ValueError(f"{path.name}: {error}") from error
    if not isinstance(item, dict):
        raise TypeError(f"Expected a JSON object: {path.name}")
    return item


def read_locale(path: Path) -> Locale:
    item = read_json(path)
    if set(item) != {"country", "first_names", "last_names"}:
        raise ValueError(f"Unexpected fields: {path.name}")
    if path.stem != item["country"] or path.stem not in ISO:
        raise ValueError(f"Invalid country: {path.name}")
    groups = item["first_names"]
    if not isinstance(groups, dict) or set(groups) != set(GENDERS):
        raise ValueError(f"Unexpected first-name groups: {path.name}")
    for names in (*groups.values(), item["last_names"]):
        if not isinstance(names, list) or not all(isinstance(n, str) for n in names):
            raise ValueError(f"Expected arrays of strings: {path.name}")
    return cast(Locale, item)


def read_locales(directory: Path) -> Iterator[Locale]:
    paths = sorted(directory.glob("*.json"))
    if not paths:
        raise ValueError(f"No locale files in {directory}")
    for path in paths:
        yield read_locale(path)


def validated_keys(names: Iterable[str], context: str) -> set[str]:
    keys: set[str] = set()
    for name in names:
        if display_name(name) != name:
            raise ValueError(f"{context}: invalid name {name!a}")
        key = comparison_key(name)
        if not key or key in keys:
            raise ValueError(f"{context}: duplicate or empty normalized name {name!a}")
        keys.add(key)
    return keys


def summarize(items: Iterable[Locale], strict: bool = True) -> Summary:
    first: set[str] = set()
    last: set[str] = set()
    countries: dict[str, Counts] = {}
    for item in items:
        code = item["country"]
        groups = item["first_names"]
        names = [name for group in groups.values() for name in group]
        surnames = item["last_names"]
        if code in countries or set(groups) != set(GENDERS) or not (names or surnames):
            raise ValueError(code)
        if strict:
            validated_keys(names, f"{code}/first_names")
            validated_keys(surnames, f"{code}/last_names")
        first.update(names)
        last.update(surnames)
        countries[code] = {g: len(groups[g]) for g in GENDERS} | {
            "first_total": len(names),
            "last_total": len(surnames),
        }
    return {
        "countries_count": len(countries),
        "total_first_names": sum(c["first_total"] for c in countries.values()),
        "total_last_names": sum(c["last_total"] for c in countries.values()),
        "unique_first_names": len({identity(n) for n in first}),
        "unique_last_names": len({identity(n) for n in last}),
        "distinct_first_spellings": len(first),
        "distinct_last_spellings": len(last),
        "countries": countries,
    }


def report(before: Summary, after: Summary, path: Path) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(
            [
                "country",
                "first_before",
                "first_after",
                "first_delta",
                "last_before",
                "last_after",
                "last_delta",
            ]
        )
        for code in sorted(before["countries"].keys() | after["countries"].keys()):
            old, new = (s["countries"].get(code, {}) for s in (before, after))
            row: list[str | int] = [code]
            for field in ("first_total", "last_total"):
                a, b = old.get(field, 0), new.get(field, 0)
                row.extend((a, b, b - a))
            writer.writerow(row)
        for label, a, b, x, y in (
            (
                "TOTAL",
                before["total_first_names"],
                after["total_first_names"],
                before["total_last_names"],
                after["total_last_names"],
            ),
            (
                "UNIQUE",
                before["unique_first_names"],
                after["unique_first_names"],
                before["unique_last_names"],
                after["unique_last_names"],
            ),
            (
                "SPELLINGS",
                before["distinct_first_spellings"],
                after["distinct_first_spellings"],
                before["distinct_last_spellings"],
                after["distinct_last_spellings"],
            ),
        ):
            writer.writerow([label, a, b, b - a, x, y, y - x])
            print(label, a, b, x, y)
    print("COUNTRIES", before["countries_count"], after["countries_count"])


def main() -> None:
    verify_inputs()
    current = summarize(read_locales(DATA / "locales"))
    manifest = read_json(DATA / "manifest.json")
    if manifest.get("normalization") != POLICY or any(
        manifest[key] != value for key, value in current.items()
    ):
        raise ValueError("Manifest disagrees with locale files")
    report(summarize(baseline(), strict=False), current, DATA / "coverage.csv")


if __name__ == "__main__":
    main()
