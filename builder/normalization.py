import re
import unicodedata
from collections import Counter
from collections.abc import Iterable
from functools import lru_cache

from quality import (
    GENDERS,
    ROMAN,
    ROMAN_NAMES,
    canonical_text,
    clean_name,
    identity,
    valid_length,
)

POLICY = {
    "scope": "Per ISO locale, one shared given-name index and a separate surname index.",
    "display": (
        "NFKC, collapsed whitespace, 2-36 code points or one Han ideograph, Hangul syllable, "
        "Hiragana or Katakana letter. Letters and attached marks only, "
        "separated by single spaces. Internal hyphens become spaces; apostrophes are removed."
    ),
    "filter": (
        "Reject initials and uppercase canonical Roman numerals before title casing. "
        "Keep non-uppercase two-letter names. Reject longer Roman numerals except "
        f"{', '.join(sorted(ROMAN_NAMES))} in name casing. Reject titles, placeholders, "
        "invalid separators, digits, symbols and known noise."
    ),
    "comparison": (
        "Casefold; remove spaces, decompose with NFD and strip nonspacing accents on Latin, "
        "Greek, Cyrillic, Arabic and Hebrew letters. Fold ł/ø/đ/ð/ı/ħ/þ and æ/œ to Latin "
        "equivalents, then ae/oe/ue to a/o/u. Keep different scripts and romanizations separate."
    ),
    "representative": (
        "Prefer plain two-letter Roman-pattern names such as Li and Xi when observed. "
        "Otherwise prefer more accented or special Latin letters, then the first "
        "observed in male, female, unisex order or surname source order. Preserve cluster order."
    ),
    "gender": "Any cluster spanning multiple gender groups is listed once in unisex.",
    "global_counts": (
        "total counts sum country entries. unique counts use NFKC, whitespace collapse and "
        "casefold across countries; distinct spellings count exact display strings."
    ),
}
NOISE_WORDS = """
doctor professor mister missus reverend rev pastor hon honorable esq esquire junior senior
capt captain major general colonel lieutenant sgt senator president judge chairman
name names nameless testname testing username userid sample dummy firstname lastname
anonymous noone nothing nobody notset unspecified unregistered unassigned unconfirmed
unknownname unkn unk deleteduser adminuser temp temporary account owner guest default
asdfghjkl qwertyui azerty zxcv asd qwe qwer asdfasdf testtest demo nullnull invalidname
vip hubby wifey girlfriend boyfriend single freefire superstar sexyboy badgirl playboy
cutegirl loveyou lovelyboy lovegirl lonelyboy handsomeboy smartboy facebookuser
kingdom princeboy swag itz mhiz mizz bossman gamer gaming games gamerz fanclub
hotmail outlook emailaddress password anonymoususer sales support contact whatsapp
online seller marketplace shopping business incognito manager director staff employee
نامعلوم مجهول مجهولة فيس بوك صفحة اعلانات للإيجار مطاعم خدمات للتجارة
"""
NOISE = frozenset(NOISE_WORDS.split())
BAD_PHRASE = re.compile(
    r"(?:.* )?(?:boy|girl|lover|boyfriend|girlfriend|princessgirl|sexy|official|forever)"
    r"|(?:my|your|lovely|cool|hot|cute|sexy|crazy|lonely|sweet|smart|bad|big|super|best) "
    r"(?:love|life|king|queen|prince|princess|friend|boss|angel|heart|world|baby|star)"
    r"|(?:no|first|last|given|middle|full|not|sin) (?:name|surname|known|applicable|provided|nombre)"
)
SPECIAL = {
    "ł": "l",
    "ø": "o",
    "đ": "d",
    "ð": "d",
    "ı": "i",
    "ħ": "h",
    "þ": "th",
    "æ": "ae",
    "œ": "oe",
}
TRANSLATION = str.maketrans(SPECIAL)
DIGRAPH = re.compile("([aou])e")
ACCENT_SCRIPTS = ("LATIN ", "GREEK ", "CYRILLIC ", "ARABIC ", "HEBREW ")


def strip_accents(value: str) -> str:
    result: list[str] = []
    removable = False
    for char in unicodedata.normalize("NFD", value):
        if unicodedata.category(char) == "Mn" and removable:
            continue
        if char.isalpha():
            removable = unicodedata.name(char, "").startswith(ACCENT_SCRIPTS)
        result.append(char)
    return "".join(result)


@lru_cache(maxsize=131072)
def comparison_key(name: str) -> str:
    value = identity(name).replace(" ", "").replace("-", "").replace("'", "")
    if not value.isascii():
        value = strip_accents(value).translate(TRANSLATION)
    return DIGRAPH.sub(lambda match: match[1], value)


def valid_word(word: str) -> bool:
    if word in NOISE or not valid_length(word):
        return False
    if len(word) == 1:
        return True
    if word.isascii():
        return len(word) >= 2 and word.isalpha()
    letters = 0
    for char in word:
        category = unicodedata.category(char)
        if category in {"Lu", "Ll", "Lt", "Lo"}:
            letters += 1
        elif (
            not letters
            or category not in {"Mn", "Mc"}
            or "VARIATION SELECTOR" in unicodedata.name(char, "")
        ):
            return False
    return letters >= 2


@lru_cache(maxsize=131072)
def display_name(raw: str) -> str | None:
    value = canonical_text(raw)
    if not value or len(value) > 72 or re.search(r"^[-']|[-']$|[ '-]{2}", value):
        return None
    value = value.replace("-", " ").replace("'", "")
    if not valid_length(value):
        return None
    normalized = clean_name(value)
    if not normalized or not valid_length(normalized):
        return None
    folded = normalized.casefold()
    if BAD_PHRASE.fullmatch(folded):
        return None
    if not all(valid_word(word) for word in folded.split()):
        return None
    return normalized


def score(name: str) -> tuple[bool, int]:
    short_name = len(name) == 2 and ROMAN.fullmatch(name.lower()) is not None
    accents = sum(
        char in SPECIAL or char == "ß" or unicodedata.category(char) == "Mn"
        for char in unicodedata.normalize("NFD", name.lower())
    )
    return short_name, accents


def consolidate(rows: Iterable[tuple[str, str]], counts: Counter[str]) -> Iterable[tuple[str, str]]:
    chosen: dict[str, tuple[str, str]] = {}
    for label, raw in rows:
        name = display_name(raw)
        if name is None:
            counts["rejected"] += 1
            continue
        key = comparison_key(name)
        if key in chosen:
            previous_label, previous = chosen[key]
            counts["merged"] += 1
            if previous_label != label:
                label = "unisex"
            if score(previous) >= score(name):
                name = previous
        chosen[key] = label, name
    return chosen.values()


def normalize_groups(
    groups: dict[str, list[str]], surnames: list[str], counts: Counter[str]
) -> tuple[dict[str, list[str]], list[str]]:
    first: dict[str, list[str]] = {label: [] for label in GENDERS}
    rows = ((label, name) for label in GENDERS for name in groups[label])
    for label, name in consolidate(rows, counts):
        first[label].append(name)
    last = consolidate((("last", name) for name in surnames), counts)
    return first, [name for _, name in last]
