import asyncio
import csv
import os
import re
from datetime import datetime
from pathlib import Path
from scraper import fetch_seap_adv_notices
from filters import is_sibiu_county, normalize_text
from profiles import CLIENT_PROFILES

ROOT_DIR = Path(__file__).resolve().parent.parent
CSV_FILENAME = ROOT_DIR / "oportunitati_deschise.csv"

CSV_HEADERS = [
    "Data Extragerii", "Profil Client", "ID Anunt", "Termen Limita",
    "CPV", "Titlu", "Autoritate Contractanta", "Valoare (RON)", "Link"
]


def load_seen_ids() -> set[str]:
    seen = set()
    if not CSV_FILENAME.is_file():
        with CSV_FILENAME.open(mode="w", newline="", encoding="utf-8-sig") as f:
            csv.writer(f).writerow(CSV_HEADERS)
        return seen

    with CSV_FILENAME.open(mode="r", newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            adv_id = (row.get("ID Anunt") or "").strip()
            if adv_id:
                seen.add(adv_id)
    return seen


def _has_keyword(text_norm: str, keywords: list[str]) -> bool:
    for kw in keywords:
        kw_norm = normalize_text(kw)
        if re.search(rf"\b{re.escape(kw_norm)}\b", text_norm):
            return True
    return False


def match_profiles(item: dict) -> list[str]:
    cpv = str(item.get("cpvCodeName") or item.get("cpvCode") or "")
    authority = item.get("contractingAuthorityName") or item.get("contractingAuthority") or ""
    title_norm = normalize_text(
        item.get("contractObject")
        or item.get("contractTitle")
        or item.get("advNoticeName")
        or ""
    )

    is_sb = is_sibiu_county(authority)
    matched = []
    for profile_name, rules in CLIENT_PROFILES.items():
        if rules.get("county_only") and not is_sb:
            continue

        excludes = rules.get("exclude_keywords", [])
        if excludes and _has_keyword(title_norm, excludes):
            continue

        cpv_hit = any(cpv.startswith(prefix) for prefix in rules["cpv_prefixes"])
        kw_hit = _has_keyword(title_norm, rules["keywords"])
        if cpv_hit or kw_hit:
            matched.append(profile_name)
    return matched


async def run():
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Verific Anunțurile de Publicitate...")
    seen_ids = load_seen_ids()

    notices = []
    for page_idx in range(10):
        batch = await fetch_seap_adv_notices(page_index=page_idx, page_size=100)
        if not batch:
            break
        notices.extend(batch)

    new_rows = []
    for item in notices:
        matched_profiles = match_profiles(item)
        if not matched_profiles:
            continue

        adv_id = item.get("advNoticeId")
        notice_no = (item.get("noticeNo") or f"ADV-{adv_id}").strip()
        if notice_no in seen_ids:
            continue

        seen_ids.add(notice_no)
        profile_label = "+".join(matched_profiles)
        title = (
            item.get("contractObject")
            or item.get("contractTitle")
            or item.get("advNoticeName")
            or "Fără Titlu"
        )
        cpv = item.get("cpvCodeName") or item.get("cpvCode") or "N/A"
        authority = item.get("contractingAuthorityName") or item.get("contractingAuthority") or ""
        val = item.get("estimatedValueRon") or item.get("estimatedValue") or 0
        deadline = item.get("submissionDeadline") or item.get("tenderReceiptDeadline") or "N/A"
        link = f"https://e-licitatie.ro/pub/notices/adv-notices/view/{adv_id}"
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        new_rows.append([
            now_str, profile_label, notice_no, deadline,
            cpv, title, authority, float(val) if val else 0.0, link
        ])

    if new_rows:
        with CSV_FILENAME.open(mode="a", newline="", encoding="utf-8-sig") as f:
            csv.writer(f).writerows(new_rows)

    print(f"Procesate: {len(notices)} | Salvate noi în CSV: {len(new_rows)}.")


if __name__ == "__main__":
    asyncio.run(run())
