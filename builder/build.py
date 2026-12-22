from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator

from audit import Locale, baseline
from publish import publish
from quality import GENDERS, RAW, clean_name
from ranked import prepare, vocabulary
from sources import (
    ISO,
    Record,
    athletes,
    census_lists,
    csv_rows,
    damegender,
    dictionaries,
    faker_person,
    french_registers,
    national,
    popular,
)

type Entry = tuple[int, int, str, str]
type Pool = dict[str, dict[str, Entry]]


def original(filename: str = "baseline.zip", *, short_only: bool = False) -> Iterator[Record]:
    for item in baseline(filename):
        for label, values in item["first_names"].items():
            for rank, name in enumerate(values):
                if short_only and len(name) > 2:
                    continue
                if len(name.split()) <= 2:
                    yield item["country"], name, label, -rank
        for rank, name in enumerate(item["last_names"]):
            if short_only and len(name) > 2:
                continue
            if len(name.split()) <= 2 or name.casefold().startswith(
                ("de ", "del ", "van ", "von ", "da ")
            ):
                yield item["country"], name, "last", -rank


def additional(kind: str, known: set[str]) -> Iterator[Record]:
    known.update(vocabulary(kind))
    path = RAW / f"ranked-{kind}.csv"
    for code, name, label, rank in csv_rows(path):
        if name.casefold() in known:
            yield code, name, label, -int(rank)


class Builder:
    def __init__(self) -> None:
        self.first: Pool = defaultdict(dict)
        self.last: Pool = defaultdict(dict)
        self.counts: Counter[str] = Counter()

    def merge(self, records: Iterable[Record], priority: int) -> None:
        for code, raw, label, frequency in records:
            surname = label == "last"
            self.counts["last_seen" if surname else "first_seen"] += 1
            if code not in ISO:
                continue
            name = clean_name(raw)
            if not name:
                continue
            pool = (self.last if surname else self.first)[code]
            key = name.casefold()
            entry = (priority, -frequency, name, label)
            previous = pool.get(key)
            if previous and previous[:2] == entry[:2] and previous[3] != label:
                pool[key] = (*previous[:3], "unisex")
            elif previous is None or entry[:2] < previous[:2]:
                pool[key] = entry

    def load(self) -> None:
        sources = (
            national,
            popular,
            census_lists,
            damegender,
            french_registers,
            athletes,
            dictionaries,
            faker_person,
        )
        for priority, source in enumerate(sources):
            print(source.__name__, flush=True)
            self.merge(source(), priority)
        for kind, pool in (("first", self.first), ("last", self.last)):
            known = {key for country in pool.values() for key in country}
            self.merge(additional(kind, known), len(sources) + 1)
        self.merge(original(), len(sources))
        self.merge(original("pre-integrity.zip", short_only=True), len(sources) + 2)

    def drain(self) -> Iterator[Locale]:
        for code in sorted(self.first.keys() | self.last.keys()):
            groups: dict[str, list[str]] = {label: [] for label in GENDERS}
            for _, _, name, label in sorted(self.first.pop(code, {}).values()):
                groups[label].append(name)
            last = [row[2] for row in sorted(self.last.pop(code, {}).values())]
            yield {"country": code, "first_names": groups, "last_names": last}


def main() -> None:
    if not all((RAW / f"ranked-{kind}.csv").exists() for kind in ("first", "last")):
        prepare()
    builder = Builder()
    builder.load()
    publish(builder.drain(), builder.counts)


if __name__ == "__main__":
    main()
