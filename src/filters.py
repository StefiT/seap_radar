import re
import unicodedata

SIBIU_LOCATIONS = [
    "SIBIU", "MEDIAS", "CISNADIE", "AVRIG", "AGNITA", "DUMBRAVENI",
    "TALMACIU", "COPSA MICA", "SALISTE", "MIERCUREA SIBIULUI", "OCNA SIBIULUI",
    "SELIMBAR", "CRISTIAN", "RASINARI", "GURA RAULUI", "ORLAT", "POPLACA",
    "SADU", "TURNU ROSU", "BOITA", "RACOVITA", "PORUMBACU", "CARTA", "ARPASU",
    "NOCRICH", "MARPOD", "CHIRPAR", "ALTINA", "SLIMNIC", "LOAMNES", "PAUCA",
    "SEICA MARE", "SEICA MICA", "AXENTE SEVER", "VALEA VIILOR", "MOSNA",
    "BIERTAN", "BIRTAN", "ATEL", "ALMA", "BAZNA", "BLAJEL", "DARLOS",
    "HOGHILAG", "IACOBENI", "LASLEA", "BRADENI", "BRUIU", "MERGHINDEAL",
    "TILISCA", "JINA", "POIANA SIBIULUI", "APOLDU", "LUDOS"
]

SIBIU_CUIS = {
    "4270740",  # Municipiul Sibiu
    "4406223",  # Judetul Sibiu (Consiliul Judetean)
    "4240898",  # Spitalul Clinic Judetean de Urgenta Sibiu
    "4480173",  # Universitatea Lucian Blaga din Sibiu
    "4240863",  # Spitalul Clinic de Pediatrie Sibiu
    "4240880",  # Spitalul de Pneumoftiziologie Sibiu
    "4240901",  # Spitalul Clinic de Psihiatrie Dr. Gheorghe Preda
    "4556220",  # Directia Generala de Asistenta Sociala si Protectia Copilului Sibiu
    "11480786", # Apa Canal Sibiu
    "2577677",  # Tursib
}

OTHER_COUNTIES = [
    "ALBA", "ARAD", "ARGES", "BACAU", "BIHOR", "BISTRITA", "BOTOSANI",
    "BRAILA", "BRASOV", "BUZAU", "CALARASI", "CARAS", "CLUJ", "CONSTANTA",
    "COVASNA", "DAMBOVITA", "DOLJ", "GALATI", "GIURGIU", "GORJ", "HARGHITA",
    "HUNEDOARA", "IALOMITA", "IASI", "ILFOV", "MARAMURES", "MEHEDINTI",
    "MURES", "NEAMT", "OLT", "PRAHOVA", "SALAJ", "SATU MARE", "SUCEAVA",
    "TELEORMAN", "TIMIS", "TULCEA", "VALCEA", "VASLUI", "VRANCEA", "BUCURESTI"
]

_LOC_PATTERN = re.compile(
    r"\b(?:" + "|".join(re.escape(loc) for loc in SIBIU_LOCATIONS) + r")\b"
)
_OTHER_COUNTY_PATTERN = re.compile(
    r"\b(?:" + "|".join(re.escape(c) for c in OTHER_COUNTIES) + r")\b"
)


def normalize_text(text: str) -> str:
    if not text:
        return ""
    nfkd = unicodedata.normalize("NFKD", text)
    ascii_text = "".join(c for c in nfkd if not unicodedata.combining(c))
    return ascii_text.upper()


def is_sibiu_county(authority_raw: str) -> bool:
    if not authority_raw:
        return False

    parts = authority_raw.strip().split(" ", 1)
    if parts:
        cui = parts[0].upper().removeprefix("RO")
        if cui in SIBIU_CUIS:
            return True

    norm_auth = normalize_text(authority_raw)

    if "SIBIU" not in norm_auth and _OTHER_COUNTY_PATTERN.search(norm_auth):
        return False

    if "ALMASU MARE" in norm_auth:
        return False

    return bool(_LOC_PATTERN.search(norm_auth))


def matches_domain(tender: dict, cpv_prefixes: list[str] = None, title_keywords: list[str] = None) -> bool:
    if not cpv_prefixes and not title_keywords:
        return True

    cpv = tender.get("cpvCode") or ""
    title_norm = normalize_text(
        tender.get("contractObject")
        or tender.get("directAcquisitionName")
        or tender.get("sysDirectAcquisitionName")
        or ""
    )

    if cpv_prefixes:
        if any(cpv.startswith(prefix) for prefix in cpv_prefixes):
            return True

    if title_keywords:
        if any(normalize_text(kw) in title_norm for kw in title_keywords):
            return True

    return False
