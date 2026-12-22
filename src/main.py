import re
import asyncio
import csv
import os
from datetime import datetime
from db import get_db_pool, insert_adv_notice_if_new
from scraper import fetch_seap_adv_notices
from filters import is_sibiu_county, normalize_text
from profiles import CLIENT_PROFILES

CSV_FILENAME = "oportunitati_deschise.csv"

def init_csv():
    if not os.path.isfile(CSV_FILENAME):
        with open(CSV_FILENAME, mode="w", newline="", encoding="utf-8-sig") as file:
            writer = csv.writer(file)
            writer.writerow([
                "Data Extragerii", "Profil Client", "ID Anunt", "Termen Limita",
                "CPV", "Titlu", "Autoritate Contractanta", "Valoare (RON)", "Link"
            ])

def save_to_csv(row):
    with open(CSV_FILENAME, mode="a", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)
        writer.writerow(row)

def _has_keyword(text_norm: str, keywords: list[str]) -> bool:
    for kw in keywords:
        kw_norm = normalize_text(kw)
        if re.search(rf"\b{re.escape(kw_norm)}\b", text_norm):
            return True
    return False

def match_profiles(item: dict) -> list[str]:
    """Returnează lista profilurilor care se potrivesc pe anunț (cu filtrare county și exclude_keywords)."""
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

async def main():
    print("🚀 Inițializare Radar SEAP — Oportunități Deschise (AdvNotice)...")
    init_csv()
    pool = await get_db_pool()

    while True:
        try:
            print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Verific Anunțurile de Publicitate...")
            notices = []
            for page_idx in range(10):
                batch = await fetch_seap_adv_notices(page_index=page_idx, page_size=100)
                if not batch:
                    break
                notices.extend(batch)
                        
            new_count = 0
            for item in notices:
                authority = item.get("contractingAuthorityName") or item.get("contractingAuthority") or ""
                
                

                matched_profiles = match_profiles(item)
                if not matched_profiles:
                    continue

                profile_label = "+".join(matched_profiles)
                is_new = await insert_adv_notice_if_new(pool, item, profile_label)
                
                if is_new:
                    new_count += 1
                    adv_id = item.get("advNoticeId") or item.get("noticeNo") or "N/A"
                    title = (
                        item.get("contractObject")
                        or item.get("contractTitle")
                        or item.get("advNoticeName")
                        or "Fără Titlu"
                    )
                    cpv = item.get("cpvCodeName") or item.get("cpvCode") or "N/A"
                    val = item.get("estimatedValueRon") or item.get("estimatedValue") or 0
                    deadline = item.get("submissionDeadline") or item.get("tenderReceiptDeadline") or "N/A"
                    link = f"https://e-licitatie.ro/pub/notices/adv-notices/view/{adv_id}"
                    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                    save_to_csv([
                        now_str, profile_label, f"ADV-{adv_id}", deadline,
                        cpv, title, authority, float(val) if val else 0.0, link
                    ])

            print(f"✅ Procesate: {len(notices)} | Salvate noi în CSV: {new_count}.")
            await asyncio.sleep(300)

        except Exception as e:
            print(f"⚠️ Eroare în bucla principală: {e}")
            await asyncio.sleep(60)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n🛑 Oprit manual.")