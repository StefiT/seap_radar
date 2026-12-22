import asyncio
import json
from scraper import fetch_seap_direct_acquisitions

async def run_debug():
    print("Tragem 1 singură achiziție din SEAP pentru autopsia JSON-ului...")
    tenders = await fetch_seap_direct_acquisitions(page_size=1)
    
    if tenders:
        print("\nStructura EXACTĂ a cheilor returnate de API:")
        # Dump frumos aranjat, cu suport pentru diacritice
        print(json.dumps(tenders[0], indent=4, ensure_ascii=False))
    else:
        print("Eroare: Nu s-a putut trage nicio achiziție.")

if __name__ == "__main__":
    asyncio.run(run_debug())