import json
from collections import Counter
from collections.abc import Iterable
from pathlib import Path
from tempfile import TemporaryDirectory

from audit import (
    Counts,
    Locale,
    Summary,
    baseline,
    read_json,
    read_locales,
    report,
    summarize,
)
from normalization import POLICY, normalize_groups
from quality import DATA
from sources import ISO


def stage_locales(items: Iterable[Locale], directory: Path) -> Counter[str]:
    counts: Counter[str] = Counter()
    for item in items:
        code = item["country"]
        if code not in ISO:
            raise ValueError(f"Invalid country: {code}")
        first, last = normalize_groups(item["first_names"], item["last_names"], counts)
        payload: Locale = {"country": code, "first_names": first, "last_names": last}
        with (directory / f"{code}.json").open("x", encoding="utf-8") as stream:
            json.dump(payload, stream, ensure_ascii=False, separators=(",", ":"))
    return counts


def stage_manifest(path: Path, summary: Summary, raw: Counts) -> None:
    manifest = summary | {"normalization": POLICY, "raw_records_processed": raw}
    text = json.dumps(manifest, ensure_ascii=False, indent=2)
    path.write_text(text + "\n", encoding="utf-8", newline="\n")
    if read_json(path) != manifest:
        raise ValueError("Manifest roundtrip failed")


def check_inventory(current: set[str], required: set[str], expected: set[str] | None) -> None:
    if expected is not None and current != expected:
        raise ValueError(f"Changed locale inventory: {sorted(current ^ expected)}")
    if missing := required - current:
        raise ValueError(f"Missing locales: {sorted(missing)}")


def publish(items: Iterable[Locale], raw: Counts, expected: set[str] | None = None) -> None:
    before = summarize(baseline(), strict=False)
    output = DATA / "locales"
    existing = {p.stem for p in output.glob("*.json")}
    required = existing | (set(before["countries"]) & ISO)
    with TemporaryDirectory(dir=DATA) as tmp:
        stage = Path(tmp)
        counts = stage_locales(items, stage)
        after = summarize(read_locales(stage))
        check_inventory(set(after["countries"]), required, expected)
        stage_manifest(stage / "manifest.json", after, raw)
        report(before, after, stage / "coverage.csv")
        output.mkdir(exist_ok=True)
        for code in sorted(after["countries"]):
            (stage / f"{code}.json").replace(output / f"{code}.json")
        for filename in ("coverage.csv", "manifest.json"):
            (stage / filename).replace(DATA / filename)
    print("Normalization", dict(counts))
