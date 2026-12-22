import asyncio
import csv
import re
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx
from filters import is_sibiu_county, normalize_text
from profiles import CLIENT_PROFILES

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data" / "direct_acquisitions"

API_URL = "https://e-licitatie.ro/api-pub/DirectAcquisitionCommon/GetDirectAcquisitionList/"
HEADERS = {
    "Accept": "application/json, text/plain, */*",
    "Content-Type": "application/json;charset=UTF-8",
    "Origin": "https://e-licitatie.ro",
    "Referer": "https://e-licitatie.ro/pub/direct-acquisitions/list/1",
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
}

CSV_HEADERS = [
    "Data Extragerii",
    "ID Achizitie",
    "Data Publicarii",
    "Data Finalizarii",
    "Stare",
    "Profil Client",
    "CPV",
    "Titlu",
    "Autoritate Contractanta",
    "Furnizor",
    "Valoare Estimata (RON)",
    "Valoare Finala (RON)",
    "Link",
]

# True = salvează doar achizițiile din județul Sibiu (recomandat pentru Git)
COUNTY_ONLY = True
MAX_PAGES = 15
PAGE_SIZE = 100


def _extract_text(val, default: str = "") -> str:
    if isinstance(val, dict):
        return str(val.get("text") or val.get("name") or default).strip()
    if val is None:
        return default
    return str(val).strip()


def _parse_iso_date(dt_str: str | None) -> str:
    if not dt_str:
        return ""
    try:
        dt = datetime.fromisoformat(str(dt_str).replace("Z", "+00:00"))
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    except ValueError:
        return str(dt_str)[:19]


def _has_keyword(text_norm: str, keywords: list[str]) -> bool:
    for kw in keywords:
        kw_norm = normalize_text(kw)
        if re.search(rf"\b{re.escape(kw_norm)}\b", text_norm):
            return True
    return False


def detect_profiles(title: str, cpv: str) -> str:
    title_norm = normalize_text(title)
    matched = []
    for profile_name, rules in CLIENT_PROFILES.items():
        excludes = rules.get("exclude_keywords", [])
        if excludes and _has_keyword(title_norm, excludes):
            continue
        cpv_hit = any(cpv.startswith(prefix) for prefix in rules["cpv_prefixes"])
        kw_hit = _has_keyword(title_norm, rules["keywords"])
        if cpv_hit or kw_hit:
            matched.append(profile_name)
    return "+".join(matched) if matched else "GENERAL_SIBIU"


def load_seen_ids() -> set[str]:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    seen = set()
    for csv_file in sorted(DATA_DIR.glob("*.csv")):
        with csv_file.open(mode="r", newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for row in reader:
                uid = (row.get("ID Achizitie") or "").strip()
                if uid:
                    seen.add(uid)
    return seen


def append_monthly_rows(rows_by_month: dict[str, list[list]]) -> int:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    total_written = 0
    for month_key, rows in rows_by_month.items():
        target = DATA_DIR / f"{month_key}.csv"
        write_header = not target.is_file()
        with target.open(mode="a", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            if write_header:
                writer.writerow(CSV_HEADERS)
            writer.writerows(rows)
            total_written += len(rows)
    return total_written


async def fetch_direct_acquisitions(
    client: httpx.AsyncClient,
    date_start: str,
    date_end: str,
    page_index: int = 0,
    page_size: int = PAGE_SIZE,
    show_ongoing: bool = False,
) -> list[dict]:
    payload = {
        "pageSize": page_size,
        "showOngoingDa": show_ongoing,
        "cookieContext": None,
        "pageIndex": page_index,
        "sysDirectAcquisitionStateId": None,
        "finalizationDateStart": date_start,
        "finalizationDateEnd": date_end,
        "publicationDateStart": None,
        "publicationDateEnd": None,
    }
    try:
        resp = await client.post(API_URL, json=payload, headers=HEADERS, timeout=30.0)
        resp.raise_for_status()
        data = resp.json()
        items = data.get("items") or []
        print(f"[DirectAcq] Pagina {page_index}: extrase {len(items)} achiziții.")
        return items
    except Exception as e:
        print(f"[DirectAcq] Eroare la pagina {page_index}: {e}")
        return []


async def run():
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{now_str}] Pornire colectare Achiziții Directe Finalizate...")
    seen_ids = load_seen_ids()
    print(f"ID-uri deja indexate în {DATA_DIR}: {len(seen_ids)}")

    rows_by_month: dict[str, list[list]] = defaultdict(list)
    total_scanned = 0
    new_count = 0

    now_utc = datetime.now(timezone.utc)
    windows = []
    # Ultimele 24h împărțite în 4 ferestre de câte 6 ore (evită limita SEAP de 2000)
    for h_back in range(24, 0, -6):
        w_start = (now_utc - timedelta(hours=h_back)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
        w_end = (now_utc - timedelta(hours=h_back - 6)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
        windows.append((w_start, w_end))

    async with httpx.AsyncClient(verify=True) as client:
        for w_start, w_end in windows:
          print(f"[DirectAcq] Fereastră: {w_start} -> {w_end}")
          for page_idx in range(MAX_PAGES):
            items = await fetch_direct_acquisitions(
                client,
                date_start=w_start,
                date_end=w_end,
                page_index=page_idx,
                page_size=PAGE_SIZE,
                show_ongoing=False,
            )
            if not items:
                break

            total_scanned += len(items)
            new_on_page = 0

            for item in items:
                uid = str(
                    item.get("uniqueIdentificationCode")
                    or item.get("directAcquisitionId")
                    or ""
                ).strip()
                if not uid or uid in seen_ids:
                    continue

                authority = (
                    _extract_text(item.get("contractingAuthority"))
                    or _extract_text(item.get("contractingAuthorityName"))
                    or "Nespecificat"
                )
                if COUNTY_ONLY and not is_sibiu_county(authority):
                    continue

                seen_ids.add(uid)
                new_on_page += 1
                new_count += 1

                title = (
                    item.get("directAcquisitionName")
                    or item.get("sysDirectAcquisitionName")
                    or item.get("noticeTitle")
                    or "Fără Titlu"
                )
                cpv = _extract_text(item.get("cpvCode"), default="N/A")
                state = _extract_text(item.get("sysDirectAcquisitionState"), default="Finalizata")
                supplier = (
                    _extract_text(item.get("supplier"))
                    or _extract_text(item.get("supplierName"))
                    or _extract_text(item.get("winnerName"))
                    or "Nespecificat"
                )

                est_val = item.get("estimatedValueRon") or item.get("estimatedValue") or 0
                final_val = (
                    item.get("closingValue")
                    or item.get("finalValueRon")
                    or item.get("sysAcquisitionContractValue")
                    or est_val
                    or 0
                )

                pub_date = _parse_iso_date(item.get("publicationDate"))
                fin_date = _parse_iso_date(
                    item.get("finalizationDate") or item.get("closingDate")
                )
                month_key = (fin_date or pub_date or now_str)[:7]

                da_id = item.get("directAcquisitionId") or ""
                link = (
                    f"https://e-licitatie.ro/pub/direct-acquisition/view/{da_id}"
                    if da_id
                    else "https://e-licitatie.ro/pub/direct-acquisitions/list/1"
                )
                profile_label = detect_profiles(str(title), cpv)

                rows_by_month[month_key].append([
                    now_str,
                    uid,
                    pub_date,
                    fin_date,
                    state,
                    profile_label,
                    cpv,
                    str(title).strip(),
                    authority,
                    supplier,
                    float(est_val) if est_val else 0.0,
                    float(final_val) if final_val else 0.0,
                    link,
                ])

            # Dacă nu am văzut niciun ID nou (pe toată țara), ne oprim devreme
            all_seen_on_page = all(
                str(it.get("uniqueIdentificationCode") or it.get("directAcquisitionId") or "").strip() in seen_ids
                for it in items
            )
            if new_on_page == 0 and all_seen_on_page and page_idx > 0:
                print(f"[DirectAcq] Pagina {page_idx} conține doar înregistrări deja cunoscute. Oprire.")
                break

            await asyncio.sleep(0.5)

    written = append_monthly_rows(rows_by_month)
    print(f"Scanate: {total_scanned} | Salvate noi în CSV-uri lunare: {written}.")


if __name__ == "__main__":
    asyncio.run(run())
