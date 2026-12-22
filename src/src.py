import unicodedata

# Localități din județul Sibiu (fără diacritice, uppercase)
SIBIU_LOCATIONS = [
    "SIBIU", "MEDIAS", "CISNADIE", "AVRIG", "AGNITA", "DUMBRAVENI",
    "TALMACIU", "COPSA MICA", "SALISTE", "MIERCUREA SIBIULUI", "OCNA SIBIULUI",
    "SELIMBAR", "CRISTIAN", "RASINARI", "GURA RAULUI", "ORLAT", "POPLACA",
    "SADU", "TURNU ROSU", "BOITA", "RACOVITA", "PORUMBACU", "CARTA", "ARPASU",
    "NOCRICH", "MARPOD", "CHIRPAR", "ALTINA", "SLIMNIC", "LOAMNES", "PAUCA",
    "SEICA MARE", "SEICA MICA", "AXENTE SEVER", "VALEA VIILOR", "MOSNA",
    "BIRTAN", "ATEL", "ALMA", "BAZNA", "BLAJEL", "DARLOS", "HOGHILAG",
    "IACOBENI", "LASLEA", "BRADENI", "BRUIU", "MERGHINDEAL", "TILISCA",
    "JINA", "POIANA SIBIULUI", "APOLDU", "LUDOȘ", "LUDOS"
]

# CUI-uri ale instituțiilor mari din Sibiu care uneori nu au numele orașului în titlu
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

def normalize_text(text: str) -> str:
    """Elimină diacriticele și convertește la majuscule pentru matching sigur."""
    if not text:
        return ""
    nfkd = unicodedata.normalize('NFKD', text)
    ascii_text = "".join([c for c in nfkd if not unicodedata.combining(c)])
    return ascii_text.upper()

def is_sibiu_county(authority_raw: str) -> bool:
    """Verifică dacă autoritatea contractantă este din județul Sibiu."""
    if not authority_raw:
        return False
    
    # 1. Verificare după CUI (primul token din stringul "15684365 Muzeul...")
    parts = authority_raw.strip().split(" ", 1)
    if parts and parts[0] in SIBIU_CUIS:
        return True
    
    # 2. Verificare după localitate în denumire
    norm_auth = normalize_text(authority_raw)
    return any(loc in norm_auth for loc in SIBIU_LOCATIONS)

def matches_domain(tender: dict, cpv_prefixes: list[str] = None, title_keywords: list[str] = None) -> bool:
    """
    Filtrează după prefixe CPV (ex: ['45', '391']) SAU cuvinte cheie în titlu.
    Dacă ambele liste sunt None/goale, acceptă orice domeniu.
    """
    if not cpv_prefixes and not title_keywords:
        return True

    cpv = tender.get("cpvCode") or ""
    title_norm = normalize_text(
        tender.get("directAcquisitionName") or tender.get("sysDirectAcquisitionName") or ""
    )

    if cpv_prefixes:
        if any(cpv.startswith(prefix) for prefix in cpv_prefixes):
            return True

    if title_keywords:
        if any(normalize_text(kw) in title_norm for kw in title_keywords):
            return True

    return False