import asyncpg
import asyncio
from datetime import datetime

# Configurația bazei de date (aliniată cu docker-compose.yml)
DB_CONFIG = {
    "user": "seap_user",
    "password": "seap_password_strong123",
    "database": "seap_db",
    "host": "127.0.0.1",
    "port": 5432
}

async def get_db_pool():
    """Inițializează un connection pool asincron pentru performanță."""
    return await asyncpg.create_pool(**DB_CONFIG)

async def insert_tender_if_new(pool, tender_data: dict) -> bool:
    """
    Inserează achiziția în DB, fiind rezilient la formatul JSON schimbător al SEAP.
    """
    notice_id = tender_data.get("uniqueIdentificationCode")
    if not notice_id:
        return False

    # Fallback multi-cheie pentru titlu ca să evităm NOT NULL constraint
    title = (
        tender_data.get("directAcquisitionName") or 
        tender_data.get("sysDirectAcquisitionName") or 
        tender_data.get("noticeTitle") or 
        "Fără Titlu"
    )
    
    # Tratare CPV
    raw_cpv = tender_data.get("cpvCode")
    cpv_code = None
    if isinstance(raw_cpv, dict):
        cpv_code = raw_cpv.get("text")
    elif isinstance(raw_cpv, str):
        cpv_code = raw_cpv

    estimated_value = tender_data.get("estimatedValueRon")
    
    # Tratare Autoritate Contractantă
    raw_auth = tender_data.get("contractingAuthority")
    # Tratare Autoritate Contractantă
    authority = tender_data.get("contractingAuthority", "Nespecificat")
    if isinstance(raw_auth, dict):
        authority = raw_auth.get("text")
    elif isinstance(tender_data.get("contractingAuthorityName"), str):
        authority = tender_data.get("contractingAuthorityName")
    
    # Parsare Date cu timezone fix
    pub_date_str = tender_data.get("publicationDate")
    pub_date = None
    if pub_date_str:
        try:
            parsed_date = datetime.fromisoformat(pub_date_str.replace('Z', '+00:00'))
            pub_date = parsed_date.replace(tzinfo=None)
        except ValueError:
            pass

    query = """
        INSERT INTO direct_acquisitions 
            (notice_id, title, cpv_code, estimated_value, publication_date, contracting_authority)
        VALUES 
            ($1, $2, $3, $4, $5, $6)
        ON CONFLICT (notice_id) DO NOTHING
        RETURNING id;
    """
    
    async with pool.acquire() as conn:
        result = await conn.fetchval(
            query, 
            notice_id, title, cpv_code, estimated_value, pub_date, authority
        )
        return result is not None

async def insert_adv_notice_if_new(pool, notice_data: dict, matched_profile: str) -> bool:
    notice_id = notice_data.get("advNoticeId") or notice_data.get("noticeNo")
    if not notice_id:
        return False

    notice_id_str = f"ADV-{notice_id}"
    title = notice_data.get("contractTitle") or notice_data.get("advNoticeName") or "Fără Titlu"
    cpv_code = notice_data.get("cpvCodeName") or notice_data.get("cpvCode") or "N/A"
    estimated_value = notice_data.get("estimatedValueRon") or notice_data.get("estimatedValue")
    authority = notice_data.get("contractingAuthorityName") or notice_data.get("contractingAuthority") or "Nespecificat"

    def parse_dt(dt_str):
        if not dt_str:
            return None
        try:
            return datetime.fromisoformat(dt_str.replace("Z", "+00:00")).replace(tzinfo=None)
        except ValueError:
            return None

    pub_date = parse_dt(notice_data.get("publicationDate"))
    deadline = parse_dt(notice_data.get("submissionDeadline") or notice_data.get("tenderReceiptDeadline"))

    query = """
        INSERT INTO direct_acquisitions 
            (notice_id, title, cpv_code, estimated_value, publication_date, contracting_authority, notice_type, deadline, matched_profile)
        VALUES 
            ($1, $2, $3, $4, $5, $6, 'ADV_NOTICE', $7, $8)
        ON CONFLICT (notice_id) DO NOTHING
        RETURNING id;
    """

    async with pool.acquire() as conn:
        result = await conn.fetchval(
            query,
            notice_id_str, title, cpv_code, estimated_value, pub_date, authority, deadline, matched_profile
        )
        return result is not None