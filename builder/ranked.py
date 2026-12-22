import csv
import gzip
import pickle
from collections.abc import Iterator
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Never
from zipfile import ZipFile

from quality import RAW, clean_name, gender


class PlainData(pickle.Unpickler):
    def find_class(self, module: str, name: str) -> Never:
        raise pickle.UnpicklingError(f"Unexpected global: {module}.{name}")


def vocabulary(kind: str) -> set[str]:
    words: set[str] = set()
    with ZipFile(RAW / "names.io.zip") as archive:
        raw = archive.read(f"names.io-master/{kind}_names.all.txt")
        words.update(raw.decode("utf-8-sig").casefold().splitlines())
    sol = RAW / "solvenium-names" / "dataset"
    files = ("Male_given_names.txt", "Female_given_names.txt") if kind == "first" else ("Surnames.txt",)
    for filename in files:
        path = sol / filename
        if path.exists():
            words.update(path.read_text(encoding="utf-8-sig", errors="ignore").casefold().splitlines())
    return words


def ranked_names(kind: str) -> Iterator[tuple[str, str, str, int]]:
    known = vocabulary(kind)
    source = RAW / "name-dataset" / "names_dataset" / "v3" / f"{kind}_names.pkl.gz"
    with gzip.open(source, "rb") as stream:
        records = PlainData(stream).load()
    for raw, info in records.items():
        name = clean_name(raw)
        if not name:
            continue
        ranks = info["rank"]
        rates = info["gender"]
        label = gender(rates.get("M", 0), rates.get("F", 0)) if kind == "first" else "last"
        supported = name.casefold() in known
        for code, rank in ranks.items():
            if rank <= 50000 and (rank <= 10000 or supported or len(name) >= 3):
                yield code, name, label, rank
        if not supported:
            continue
        for code, share in info["country"].items():
            if code not in ranks and share >= 0.03:
                yield code, name, label, 50001


def prepare() -> None:
    with TemporaryDirectory(dir=RAW) as staging:
        for kind in ("first", "last"):
            path = Path(staging) / f"ranked-{kind}.csv"
            with path.open("w", encoding="utf-8", newline="") as stream:
                csv.writer(stream).writerows(ranked_names(kind))
        for path in sorted(Path(staging).glob("*.csv")):
            path.replace(RAW / path.name)


if __name__ == "__main__":
    prepare()
