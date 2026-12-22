CLIENT_PROFILES = {
    "INFRASTRUCTURA_CIVILA": {
        "county_only": True,  # True = doar Sibiu, False = toată țara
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
        "county_only": False,  # Poate fi util și național pentru fotovoltaice/tablouri
        "cpv_prefixes": ["312", "4531", "0933"],
        "keywords": [
            "PANOU ELECTRIC", "TABLOU ELECTRIC", "FOTOVOLTAIC",
            "INSTALATII ELECTRICE", "POST TRANSFORMARE", "BRANSAMENT ELECTRIC"
        ],
        "exclude_keywords": [
            "CONDUCTA", "CAMIN DE BRANSAMENT", "APA POTABILA"
        ]
    }
}