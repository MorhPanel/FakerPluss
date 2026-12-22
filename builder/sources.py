import ast
import csv
import gzip
from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator
from io import TextIOWrapper
from pathlib import Path
from zipfile import ZipFile

from quality import RAW, gender

type Record = tuple[str, str, str, int]
type Frequency = tuple[str, str, int, int]


def csv_rows(path: Path, *, header: bool = False) -> Iterator[list[str]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream)
        if header and next(rows, None) is None:
            raise ValueError(f"Missing header in {path.name}")
        yield from rows


def country_reference() -> dict[str, str]:
    countries = dict(csv_rows(RAW / "iso.csv", header=True))
    codes = set(countries.values())
    if len(codes) != 249 or any(not valid_code(code) for code in codes):
        raise ValueError("Invalid ISO country reference")
    return countries


def valid_code(code: str) -> bool:
    return len(code) == 2 and code.isascii() and code.isalpha() and code.isupper()


COUNTRIES = country_reference()
ISO = frozenset(COUNTRIES.values())

DEPARTMENTS = {
    "971": "GP",
    "972": "MQ",
    "973": "GF",
    "974": "RE",
    "976": "YT",
    "9A": "GP",
    "9B": "MQ",
    "9C": "GF",
    "9D": "RE",
    "9E": "PM",
}
TERRITORIES = {
    "CUR": "CW",
    "NCD": "NC",
    "FPN": "PF",
    "GUE": "GG",
    "IOM": "IM",
    "AGU": "AI",
    "MTS": "MS",
    "TKS": "TC",
    "GIB": "GI",
    "WAF": "WF",
    "SMT": "SX",
    "SPM": "PM",
    "NFI": "NF",
    "FLI": "FK",
    "GRL": "GL",
    "JER": "JE",
    "FAR": "FO",
}
FRENCH_REGIONS = {
    "Guadeloupe": "GP",
    "Martinique": "MQ",
    "Guyane": "GF",
    "La Réunion": "RE",
    "Mayotte": "YT",
    "Saint-Pierre-Et-Miquelon": "PM",
    "Saint-Barthélemy": "BL",
    "Saint-Martin": "MF",
    "Wallis Et Futuna": "WF",
    "Nouvelle-Calédonie": "NC",
    "Polynésie Française": "PF",
}
NOC = COUNTRIES | {
    "Great Britain": "GB",
    "People's Republic of China": "CN",
    "Republic of Korea": "KR",
    "Democratic People's Republic of Korea": "KP",
    "Chinese Taipei": "TW",
    "Venezuela": "VE",
    "Islamic Republic of Iran": "IR",
    "Hong Kong, China": "HK",
    "Kingdom of Saudi Arabia": "SA",
    "The Bahamas": "BS",
    "United States Virgin Islands": "VI",
    "Republic of Moldova": "MD",
    "Vietnam": "VN",
    "United Republic of Tanzania": "TZ",
    "Bolivia": "BO",
    "Democratic Republic of the Congo": "CD",
    "The Gambia": "GM",
    "British Virgin Islands": "VG",
    "Palestine": "PS",
    "Federated States of Micronesia": "FM",
    "Guinea Bissau": "GW",
    "São Tomé and Príncipe": "ST",
}


def zipped_rows(filename: str, delimiter: str, prefix: str = "") -> Iterator[list[str]]:
    with ZipFile(RAW / filename) as archive:
        members = sorted(
            p for p in archive.namelist() if p.startswith(prefix) and not p.endswith("/")
        )
        if not members:
            raise ValueError(f"No tables matching {prefix!r} in {filename}")
        for member in members:
            with TextIOWrapper(archive.open(member), encoding="utf-8-sig", newline="") as stream:
                yield from csv.reader(stream, delimiter=delimiter)


def combine(rows: Iterable[Frequency], minimum: int = 1) -> Iterator[Record]:
    counts: dict[tuple[str, str], list[int]] = defaultdict(lambda: [0, 0])
    for code, name, male, female in rows:
        pair = counts[code, name]
        pair[0] += male
        pair[1] += female
    for (code, name), (male, female) in counts.items():
        if male + female >= minimum:
            yield code, name, gender(male, female), male + female


def frequency(code: str, name: str, count: int, male: bool) -> Frequency:
    return (code, name, count, 0) if male else (code, name, 0, count)


def french_births() -> Iterator[Frequency]:
    for filename in ("insee.zip", "prenoms-2024-dpt_csv.zip"):
        rows = zipped_rows(filename, ";")
        next(rows)
        for sex, name, _, *department, count in rows:
            code = DEPARTMENTS.get(department[0]) if department else "FR"
            if code and name != "_PRENOMS_RARES":
                yield frequency(code, name, int(count), {"1": True, "2": False}[sex])


def births() -> Iterator[Frequency]:
    for resource in ("1159669", "1159670"):
        for name, sex, count in csv_rows(RAW / f"{resource}.csv", header=True):
            yield frequency("PL", name, int(count), {"MĘŻCZYZNA": True, "KOBIETA": False}[sex])
    for name, sex, count in zipped_rows("ssa.zip", ",", "yob"):
        yield frequency("US", name, int(count), {"M": True, "F": False}[sex])
    yield from french_births()
    with (RAW / "uk.csv").open(encoding="utf8") as stream:
        for row in csv.DictReader(stream):
            yield "GB", row["Name"], int(row["M"]), int(row["F"])
    with gzip.open(RAW / "brasil.gz", "rt", encoding="utf8") as stream:
        for row in csv.DictReader(stream):
            yield (
                "BR",
                row["first_name"],
                int(row["frequency_male"] or 0),
                int(row["frequency_female"] or 0),
            )


def polish_surnames() -> Iterator[Record]:
    surnames: Counter[str] = Counter()
    for resource in ("1148808", "1148811"):
        for name, count in csv_rows(RAW / f"{resource}.csv", header=True):
            surnames[name] += int(count)
    for name, count in surnames.items():
        if count >= 5:
            yield "PL", name, "last", count


def census_surnames() -> Iterator[Record]:
    for filename, code, field, count in (
        ("census.csv", "US", "name", "count"),
        ("familyname.csv", "CN", "surname", "n.1930_2008"),
    ):
        with (RAW / filename).open(encoding="utf-8-sig") as stream:
            for row in csv.DictReader(stream):
                if row[field] != "ALL OTHER NAMES":
                    yield code, row[field], "last", int(row[count])


def french_surnames() -> Iterator[Record]:
    for level in ("nat", "dep"):
        rows = zipped_rows(f"noms2008{level}_txt.zip", "\t")
        next(rows)
        for name, *fields in rows:
            code = DEPARTMENTS.get(fields.pop(0)) if level == "dep" else "FR"
            if code and name != "AUTRES NOMS":
                yield code, name, "last", sum(map(int, fields))


def national() -> Iterator[Record]:
    yield from combine(births(), 5)
    yield from polish_surnames()
    yield from census_surnames()
    yield from french_surnames()


def dame_rows(code: str, table: str) -> Iterator[tuple[str, int]]:
    path = RAW / "damegender" / f"{code.lower()}{table}.csv"
    if not path.exists():
        return
    for row in csv_rows(path):
        if len(row) != 2 or not row[1].isdecimal():
            continue
        name, count = row[0].strip(), int(row[1])
        if not count or name.casefold().startswith(
            ("house of ", "family of ", "list of ", "given name ")
        ):
            continue
        if " " in name and count == 1 and table != "surnames":
            continue
        yield name, count


def dame_first(code: str) -> Iterator[Frequency]:
    for table in ("males", "females"):
        for name, count in dame_rows(code, table):
            yield frequency(code, name, count, table == "males")


def damegender() -> Iterator[Record]:
    paths = list((RAW / "damegender").glob("*.csv"))
    if len(paths) != 573:
        raise ValueError("Incomplete DameGender snapshot")
    for code in sorted({path.name[:2].upper() for path in paths}):
        if code not in ISO:
            raise ValueError(code)
        if code not in {"CN", "BR", "US", "FR"}:
            minimum = 3 if code in {"AR", "AU", "CA", "CL", "DK", "UY"} else 1
            yield from combine(dame_first(code), minimum)
        for name, count in dame_rows(code, "surnames"):
            if code != "AR" or count >= 2:
                yield code, name, "last", count


def athletes() -> Iterator[Record]:
    counts: Counter[tuple[str, str, str]] = Counter()
    with (RAW / "bios.csv").open(encoding="utf8") as stream:
        for row in csv.DictReader(stream):
            territory = TERRITORIES.get(row["Born"][-4:-1]) if row["Born"].endswith(")") else None
            codes = sorted({code for code in (NOC.get(row["NOC"]), territory) if code})
            parts = row["Used name"].split("•")
            if not codes or len(parts) != 2 or not all(parts):
                continue
            if row["Name order"] == "Oriental":
                parts.reverse()
            for code in codes:
                counts[code, parts[0], row["Sex"].lower()] += 1
                counts[code, parts[1], "last"] += 1
    for (code, name, label), count in counts.items():
        yield code, name, label, count


def popular() -> Iterator[Record]:
    for role in ("forenames", "surnames"):
        path = RAW / "popular-names" / f"common-{role}-by-country.csv"
        with path.open(encoding="utf-8-sig") as stream:
            for row in csv.DictReader(stream):
                label = {"M": "male", "F": "female"}.get(row.get("Gender", ""), "unisex")
                rank = -int(row.get("Rank") or row["Index"])
                for field in ("Localized Name", "Romanized Name"):
                    yield row["Country"], row[field], "last" if role == "surnames" else label, rank


def census_lists() -> Iterator[Record]:
    for role in ("first-name", "surname"):
        rows = zipped_rows("top100.zip", ";", f"name-census-top-100-HEAD/{role}-database.csv")
        fields = next(rows)
        for values in rows:
            row = dict(zip(fields, values, strict=True))
            if (
                row["Quality"] != "ok"
                or row["Official"] != "y"
                or row["Frequency source"] != "count"
            ):
                continue
            label = {"m": "male", "f": "female"}.get(row["Gender"], "unisex")
            if row.get("Unisex") == "y":
                label = "unisex"
            yield (
                row["Country code"],
                row["Name"],
                "last" if role == "surname" else label,
                int(row["Frequency"]),
            )


def french_registers() -> Iterator[Record]:
    labels = {"M": "male", "F": "female", "last": "last"}
    for filename in ("rne-cm.csv", "rne-ma.csv"):
        for region, name, sex, count in csv_rows(RAW / filename):
            if region:
                yield FRENCH_REGIONS.get(region, "FR"), name, labels[sex], int(count)
    departments = DEPARTMENTS | {"975": "PM", "986": "WF", "987": "PF", "988": "NC"}
    with (RAW / "candidatures.csv").open(encoding="utf8") as stream:
        for row in csv.DictReader(stream):
            department = row["departement"]
            if department in {"ZZ", "ZX"}:
                continue
            code = departments.get(department, "FR")
            yield (
                code,
                row["prenomCandidat"],
                {"M.": "male", "Mme": "female"}[row["civiliteCandidat"]],
                1,
            )
            yield code, row["nomCandidat"], "last", 1


def dictionaries() -> Iterator[Record]:
    files = {
        "cn": "CN",
        "cz": "CZ",
        "non-normalized/de": "DE",
        "es": "ES",
        "fr": "FR",
        "gk": "GR",
        "hi": "IN",
        "ie": "IE",
        "it": "IT",
        "kr": "KR",
        "ne": "NL",
        "non-normalized/pt": "PT",
        "ru": "RU",
        "uk": "GB",
        "us": "US",
    }
    with ZipFile(RAW / "NameDatabases.zip") as archive:
        base = "NameDatabases-master/NamesDatabases/"
        for file, code in files.items():
            encoding = "latin1" if code == "PT" else "utf-8-sig"
            for name in archive.read(f"{base}surnames/{file}.txt").decode(encoding).splitlines():
                yield code, name, "last", 1
        for name in (
            archive.read(base + "first names/non-normalized/es.txt").decode("latin1").splitlines()
        ):
            yield "ES", name, "unisex", 1
    for prefix, label in (("male-first", "male"), ("female-first", "female"), ("last", "last")):
        for (name,) in zipped_rows("se.zip", ",", f"personal-names-HEAD/{prefix}-names.csv"):
            yield "SE", name, label, 1


FAKER_LANG_MAP = {
    "ar": "SA",
    "cs": "CZ",
    "da": "DK",
    "el": "GR",
    "en": "GB",
    "et": "EE",
    "fa": "IR",
    "fi": "FI",
    "fr": "FR",
    "he": "IL",
    "hr": "HR",
    "hu": "HU",
    "hy": "AM",
    "id": "ID",
    "it": "IT",
    "ja": "JP",
    "ka": "GE",
    "ko": "KR",
    "lt": "LT",
    "lv": "LV",
    "nb": "NO",
    "ne": "NP",
    "nl": "NL",
    "no": "NO",
    "or": "IN",
    "pl": "PL",
    "pt": "PT",
    "ro": "RO",
    "ru": "RU",
    "sk": "SK",
    "sl": "SI",
    "sv": "SE",
    "ta": "IN",
    "th": "TH",
    "tr": "TR",
    "tw": "TW",
    "uk": "UA",
    "vi": "VN",
    "zh": "CN",
}

FAKER_FIELDS = {
    "first_names": "unisex",
    "first_names_male": "male",
    "first_names_female": "female",
    "first_names_nonbinary": "unisex",
    "last_names": "last",
    "last_names_male": "last",
    "last_names_female": "last",
}


def _faker_country(folder: str) -> str | None:
    if "_" in folder:
        tail = folder.rsplit("_", 1)[1].upper()
        if tail in ISO:
            return tail
    return FAKER_LANG_MAP.get(folder.lower())


def _extract_strings(node: ast.AST) -> Iterator[str]:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        yield node.value
    elif isinstance(node, (ast.Tuple, ast.List, ast.Set)):
        for elt in node.elts:
            yield from _extract_strings(elt)
    elif isinstance(node, ast.Dict):
        for key in node.keys:
            if key is not None:
                yield from _extract_strings(key)


def faker_person() -> Iterator[Record]:
    root = RAW / "joke2k-faker" / "faker" / "providers" / "person"
    if not root.exists():
        return
    for folder in sorted(root.iterdir()):
        if not folder.is_dir() or folder.name.startswith("_"):
            continue
        code = _faker_country(folder.name)
        init_file = folder / "__init__.py"
        if not code or not init_file.exists():
            continue
        tree = ast.parse(init_file.read_text(encoding="utf-8", errors="ignore"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name) and target.id in FAKER_FIELDS:
                        label = FAKER_FIELDS[target.id]
                        for val in _extract_strings(node.value):
                            yield code, val, label, 1
