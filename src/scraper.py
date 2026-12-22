import httpx
import uuid
from datetime import datetime, timedelta

DIRECT_ACQ_URL = "https://e-licitatie.ro/api-pub/DirectAcquisitionCommon/GetDirectAcquisitionList/"
ADV_NOTICE_URL = "https://e-licitatie.ro/api-pub/AdvNoticeCommon/GetAdvNoticeList/"

def _build_headers(referer: str) -> dict:
    return {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:159.0) Gecko/20100101 Firefox/159.0",
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "ro-RO,ro;q=0.9,en-US;q=0.8,en;q=0.7",
        "Culture": "ro-RO",
        "Authorization": "Bearer null",
        "RefreshToken": "null",
        "HttpSessionID": str(uuid.uuid4()).upper(),
        "Content-Type": "application/json;charset=utf-8",
        "Origin": "https://e-licitatie.ro",
        "Referer": referer,
        "Sec-Fetch-Dest": "empty",
        "Sec-Fetch-Mode": "cors",
        "Sec-Fetch-Site": "same-origin"
    }

async def fetch_seap_adv_notices(page_index=0, page_size=100, county_id=None):
    """
    Extrage Anunțurile de Publicitate (oportunități deschise unde firmele depun oferte).
    """
    now = datetime.utcnow()
    start_date = now - timedelta(days=3)

    payload = {
        "pageSize": page_size,
        "pageIndex": page_index,
        "sysAdvNoticeStateId": 2,  # 2 = Publicat (activ pentru ofertare)
        "publicationDateStart": start_date.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
        "publicationDateEnd": None,
        "finalizationDateStart": None,
        "finalizationDateEnd": None,
        "countyId": county_id,
        "cpvCodeId": None,
        "contractingAuthorityId": None
    }

    headers = _build_headers("https://e-licitatie.ro/pub/adv-notices/list/1")

    async with httpx.AsyncClient(verify=False) as client:
        try:
            response = await client.post(ADV_NOTICE_URL, json=payload, headers=headers, timeout=20.0)
            response.raise_for_status()
            data = response.json()
            items = data.get("items", [])
            print(f"[AdvNotice] Extrase {len(items)} anunțuri de publicitate active.")
            return items
        except Exception as e:
            print(f"[AdvNotice] Eroare la request (posibil mentenanță SEAP): {e}")
            return []