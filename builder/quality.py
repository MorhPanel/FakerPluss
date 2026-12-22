import re
import unicodedata
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "raw"
DATA = ROOT / "data"
GENDERS = ("male", "female", "unisex")
PUNCTUATION = str.maketrans("’‘ʼ‐‑", "'''--")
TOKEN = re.compile(r"[ '-]")
REPEAT = re.compile(r"(.)\1{3,}|^(.{1,3})\2{2,}$")
INITIAL = re.compile(r"(?:^|[ -])[a-z](?:$|[ -])")
ROMAN = re.compile(r"m{0,3}(?:cm|cd|d?c{0,3})(?:xc|xl|l?x{0,3})(?:ix|iv|v?i{0,3})")
ROMAN_NAMES = frozenset(("liv", "mix", "dix", "mii", "lii", "lix", "div"))
SINGLE_SCRIPTS = (
    "CJK UNIFIED IDEOGRAPH-",
    "CJK COMPATIBILITY IDEOGRAPH-",
    "HANGUL SYLLABLE ",
    "HIRAGANA LETTER ",
    "KATAKANA LETTER ",
    "HALFWIDTH KATAKANA LETTER ",
)
BLOCK_WORDS = """
unknown unnamed anonymous anonym anon noname none null nil undefined invalid missing
infant infantof infantfemale infantmale infantgirl infantboy notnamed childnotnamed
male female baby babyboy babygirl newborn gender nameless unlisted navngivet
brak danych nieznany nieznana nieustalone nieustalony asdasd asdfgh zxcvbn qwert
freefire pubg gaming gamer gamerboy playstation
instalaciones ventas servicios tienda tiendas electric electronics repairs garage motor
psicólogo hipnoterapeuta abogado abogada odontologia contabilidad psicologia psicóloga
abogados advogados advogada advogado inmobiliaria inmobiliarias consultoria
automotive transportes viajes gimnasio coiffure restaurante
saloon atelier agencia agência asesorias publicidad roupas eventos fotografía fotografia
clothing apparel realestate beautyshop lifestyle
follow followers subscribe channel entertainment vlogs digital networking network
family families dynasty clan surname surnames familyname forename firstname lastname
unavailable test testing example sample dummy placeholder deleted private admin administrator
username user account password facebook instagram twitter whatsapp snapchat youtube tiktok
gmail yahoo hotmail email www http https com online official profile page fans fanpage
fake spam bot lorem ipsum asdf asdfg qwerty qwertyuiop abcd abc xyz xxx xxxi
mr mrs ms miss dr prof sir jr sr phd md ltd llc inc plc gmbh sarl srl pvt co
shop store boutique hotel hotels design designs fashion beauty salon spa club group
agency services service business company enterprise enterprises studio production productions
photography photographer music media news team sports sport foundation association school
university transport travel tours tourism restaurant engineering construction trading mobile
phone telecom bank auto autos motors autoservis automotriz realty property properties
marketing collection collections furniture hospital clinic technologies technology international
solutions events management consulting logistics cafe catering rental rentals immobilier
facebookuser starboy loveyou iloveyou sexy princessgirl badboy coolboy kingkong
desconocido inconnu inconnuu unbekannt desconocida ignorado desconhecido semnome
مجهول فيسبوك للايجار للبيع محل شركة مطعم مكتب محلات
"""
BLOCK = frozenset(BLOCK_WORDS.split())
PHRASES = {
    "all other names",
    "autres noms",
    "no name",
    "not available",
    "sin nombre",
    "sem nome",
    "sans nom",
    "new born",
    "baby girl",
    "baby boy",
    "first name",
    "last name",
    "bez nazwiska",
    "not known",
    "not stated",
    "not named",
    "no surname",
    "no last name",
}


def canonical_text(value: str) -> str:
    value = value.strip()
    if len(value) == 1 and not valid_length(value):
        return ""
    return " ".join(unicodedata.normalize("NFKC", value).translate(PUNCTUATION).split())


def identity(value: str) -> str:
    return canonical_text(value).casefold()


def letters(value: str) -> bool:
    if value.isalpha():
        return True
    return (
        bool(value)
        and value[0].isalpha()
        and all(c.isalpha() or unicodedata.category(c) in {"Mn", "Mc"} for c in value)
    )


def valid_length(value: str, maximum: int = 36) -> bool:
    if len(value) == 1:
        return unicodedata.name(value, "").startswith(SINGLE_SCRIPTS)
    return 2 <= len(value) <= maximum


def roman_noise(token: str) -> bool:
    if not token.isascii() or token[:1] not in "IVXLCDMivxlcdm":
        return False
    folded = token.lower()
    if not ROMAN.fullmatch(folded):
        return False
    return token.isupper() or (len(token) >= 3 and folded not in ROMAN_NAMES)


def valid_parts(key: str) -> bool:
    if key in PHRASES or REPEAT.search(key) or "ـ" in key:
        return False
    parts = TOKEN.split(key)
    if len(parts) > 7 or BLOCK.intersection(parts) or INITIAL.search(key):
        return False
    if not all(map(letters, parts)) or len(parts) > 1 and parts[0] == parts[-1]:
        return False
    return not (
        key.isascii()
        and key.isalpha()
        and not re.search("[aeiouy]", key)
        and key not in {"ng", "lx"}
    )


def mixed_scripts(value: str) -> bool:
    if value.isascii():
        return False
    scripts = {unicodedata.name(c, "").split(" ", 1)[0] for c in value if c.isalpha()}
    return "LATIN" in scripts and not scripts.isdisjoint(
        {"CYRILLIC", "GREEK", "ARABIC", "CJK", "HEBREW"}
    )


@lru_cache(maxsize=131072)
def clean_name(raw: str) -> str | None:
    if not raw or len(raw) > 100 or any(c in raw for c in "\r\n\t"):
        return None
    value = canonical_text(raw)
    if not valid_length(value, 48) or not valid_parts(value.casefold()) or mixed_scripts(value):
        return None
    if any(roman_noise(token) for token in value.replace("-", " ").split()):
        return None
    if value.islower() or value.isupper():
        return re.sub(r"(^|[ '-])([^\W\d_])", lambda m: m[0].upper(), value.lower())
    return value


def gender(male: float, female: float) -> str:
    if male + female == 0:
        return "unisex"
    share = male / (male + female)
    if share >= 0.7:
        return "male"
    return "female" if share <= 0.3 else "unisex"
