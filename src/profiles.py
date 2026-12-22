CLIENT_PROFILES = {
    "INFRASTRUCTURA_CIVILA": {
        "county_only": False,  # Pune False dacă vrei și la nivel național
        "cpv_prefixes": ["452", "451", "7132"],
        "keywords": [
            "INFRASTRUCTURA RUTIERA", "INFRASTRUCTURA CIVILA",
            "DRUM", "POD", "CANALIZARE", "ASFALT",
            "TERASAMENTE", "CONSTRUCTII CIVILE", "REABILITARE"
        ],
        "exclude_keywords": [
            "DRUM UNIT", "TONER", "IMPRIMANTA", "IT&C",
            "CYBER", "SECURIZAREA ACCESULUI", "AUTOUTILITARA",
            "VAGON", "BOGHIU"
        ]
    },
    "PANOURI_ELECTRICE": {
        "county_only": False,
        "cpv_prefixes": ["312", "4531", "0933"],
        "keywords": [
            "PANOU ELECTRIC", "TABLOU ELECTRIC", "FOTOVOLTAIC",
            "INSTALATII ELECTRICE", "POST TRANSFORMARE", "BRANSAMENT ELECTRIC"
        ],
        "exclude_keywords": [
            "CONDUCTA", "CAMIN DE BRANSAMENT", "APA POTABILA"
        ]
    },
    "IT_SOFTWARE_AUTOMATIZARI": {
        "county_only": False,
        "cpv_prefixes": ["722", "724", "725", "726", "480", "481", "482"],
        "keywords": [
            "DEZVOLTARE SOFTWARE", "APLICATIE WEB", "BAZA DE DATE",
            "AUTOMATIZARE", "DIGITALIZARE", "INTEGRARE SISTEME",
            "CYBERSECURITY", "SECURITATE CIBERNETICA"
        ],
        "exclude_keywords": [
            "TONER", "CARTUS", "IMPRIMANTA", "HARTIE", "MOBILIER"
        ]
    },
    "HVAC_TERMICE_CLADIRI": {
        "county_only": False,
        "cpv_prefixes": ["45331", "425", "39715"],
        "keywords": [
            "POMPA DE CALDURA", "CENTRALA TERMICA", "CLIMATIZARE",
            "VENTILATIE", "INSTALATII TERMICE", "HVAC", "AER CONDITIONAT"
        ],
        "exclude_keywords": [
            "AUTO", "AUTOTURISM", "REVIZIE AUTO", "CURATARE"
        ]
    },
    "CONSTRUCTII_MENTENANTA": {
        "county_only": True,
        "cpv_prefixes": ["454", "4526", "507"],
        "keywords": [
            "REPARATII CURENTE", "INTRETINERE CLADIRI", "HIDROIZOLATIE",
            "TAMPLARIE", "ZUGRAVELI", "EFICIENTIZARE ENERGETICA"
        ],
        "exclude_keywords": [
            "AUTO", "ECHIPAMENT MEDICAL", "APARATURA"
        ]
    }
}