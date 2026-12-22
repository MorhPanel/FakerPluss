import argparse
import re
import shutil
import subprocess
from collections.abc import Iterator
from functools import lru_cache
from pathlib import Path

from audit import Locale, read_json, read_locales
from quality import DATA, GENDERS, RAW, ROOT

BUILDER = Path(__file__).resolve().parent
PACKAGES = ROOT / "packages"
TEMPLATES = BUILDER / "templates"
LIMIT = 1000
READINGS: dict[str, dict[str, str]] = read_json(BUILDER / "readings.json")
FOLD = read_json(BUILDER / "folding.json") | {
    "ا": "a",
    "أ": "a",
    "إ": "i",
    "ٱ": "a",
    "ع": "a",
    "א": "a",
    "ע": "a",
    "ء": "a",
}


@lru_cache(maxsize=65536)
def encode_name(name: str, reading: str = "") -> str:
    if not name or not all(char.isalpha() or char == " " or ord(char) > 127 for char in name):
        raise ValueError(f"Invalid name in dataset: {name!a}")
    if name.isascii():
        return name
    try:
        folded = reading or "".join(c if c.isascii() else FOLD[c] for c in name)
    except KeyError as error:
        raise ValueError(f"Extend folding.json for {error.args[0]!a} in {name!a}") from error
    folded = " ".join(folded.split())
    if not re.fullmatch("[A-Za-z ]+", folded):
        raise ValueError(f"Missing transliteration for {name!a}")
    return f"{name}~{folded}"


def encode_locale(item: Locale, limit: int | None) -> str:
    code = item["country"]
    fields = [code]
    for group in (*GENDERS, "last"):
        names = item["last_names"] if group == "last" else item["first_names"][group]
        role = "surnames" if group == "last" else "forenames"
        readings = READINGS.get(f"{code}:{role}", {})
        fields.append("|".join(encode_name(n, readings.get(n, "")) for n in names[:limit]))
    return "\t".join(fields)


def dataset() -> dict[str, str]:
    manifest = read_json(DATA / "manifest.json")
    lite: dict[str, str] = {}
    target = DATA / "faker_plus.full.tsv"
    temporary = target.with_suffix(".tmp")
    try:
        with temporary.open("w", encoding="utf-8", newline="\n") as stream:
            for item in read_locales(DATA / "locales"):
                code = item["country"]
                sizes = {g: len(item["first_names"][g]) for g in GENDERS}
                sizes.update(first_total=sum(sizes.values()), last_total=len(item["last_names"]))
                if sizes != manifest["countries"][code]:
                    raise ValueError(f"Incorrect manifest counts for {code}")
                lite[code] = encode_locale(item, LIMIT)
                stream.write(encode_locale(item, None) + "\n")
        if set(lite) != set(manifest["countries"]) or len(lite) != manifest["countries_count"]:
            raise ValueError("Manifest inventory mismatch")
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)
    return lite


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def templates() -> None:
    for path in sorted(TEMPLATES.rglob("*.in")):
        target = PACKAGES / path.relative_to(TEMPLATES).with_suffix("")
        write(target, path.read_text(encoding="utf-8"))
    for language in ("python", "js", "go", "rust", "cpp"):
        shutil.copyfile(
            BUILDER / "AnyAscii-LICENSE.txt", PACKAGES / language / "AnyAscii-LICENSE.txt"
        )


def constants(codes: list[str]) -> None:
    forms = (
        (
            "python/faker_plus/locales.py",
            "from enum import StrEnum\n\n\nclass Locale(StrEnum):\n",
            '    {0} = "{0}"',
            "",
        ),
        ("go/locales.go", "package faker_plus\n\nconst (\n", '\t{0:<5} Locale = "{0}"', ")\n"),
        ("rust/src/locales.rs", "", 'pub const {0}: &str = "{0}";', ""),
        (
            "cpp/locales.hpp",
            "#pragma once\n#include <string_view>\nnamespace faker_plus::Locale {\n",
            'inline constexpr std::string_view {0} = "{0}";',
            "}\n",
        ),
        ("js/src/locales.ts", "export enum Locale {\n", '  {0} = "{0}",', "}\n"),
    )
    for filename, start, pattern, end in forms:
        body = "".join(pattern.format(code) + "\n" for code in ["MIXED", *codes])
        write(PACKAGES / filename, start + body + end)


def cpp_chunks(text: str) -> Iterator[str]:
    for offset in range(0, len(text), 3500):
        yield 'R"data(' + text[offset : offset + 3500] + ')data",\n'


def embedded(lite: dict[str, str]) -> None:
    text = "\n".join(lite.values()) + "\n"
    write(PACKAGES / "python/faker_plus/lite.tsv", text)
    write(PACKAGES / "rust/src/lite.tsv", text)
    write(PACKAGES / "go/lite.go", "package faker_plus\n\nconst lite = `" + text + "`\n")
    write(PACKAGES / "cpp/lite.inc", "".join(cpp_chunks(text)))


def remove_stale_modules(root: Path, lite: dict[str, str]) -> None:
    for folder in ("src", "dist"):
        for file in (root / folder / "locales").glob("*.*"):
            if file.name.split(".")[0] not in lite and re.fullmatch(
                r"[A-Z]{2}(?:\.d)?\.(js|ts)", file.name
            ):
                file.unlink()


def compiler_command(compiler: str | None) -> list[str]:
    if compiler:
        return [str(Path(compiler).resolve())]
    for location in (PACKAGES / "js/node_modules/typescript/lib/tsc.js", RAW / "tools/ts/tsc.js"):
        if location.exists():
            return ["node", str(location)]
    executable = shutil.which("tsc")
    if executable:
        return [executable]
    raise SystemExit("Install TypeScript 5.9.3 in packages/js or supply --tsc")


def javascript(lite: dict[str, str], command: list[str]) -> None:
    root = PACKAGES / "js"
    remove_stale_modules(root, lite)
    imports = []
    for code, row in lite.items():
        write(
            root / f"src/locales/{code}.ts", f"const row: string = `{row}`;\nexport default row;\n"
        )
        imports.append(f'import data{code} from "./locales/{code}.js";')
    names = ", ".join(f"data{code}" for code in lite)
    entry = (TEMPLATES / "index.ts.tpl").read_text(encoding="utf-8")
    write(root / "src/index.ts", "\n".join(imports) + "\n" + entry.replace("@ROWS@", names))
    subprocess.run([*command, "-p", str(root)], cwd=root, check=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tsc", help="Path to the TypeScript compiler executable")
    args = parser.parse_args()
    command = compiler_command(args.tsc)
    lite = dataset()
    templates()
    constants(list(lite))
    embedded(lite)
    javascript(lite, command)
    print(f"Generated five packages for {len(lite)} locales")


if __name__ == "__main__":
    main()
