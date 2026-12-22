import argparse
import csv
import sqlite3
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data" / "direct_acquisitions"


def load_into_sqlite() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.execute("""
        CREATE TABLE acquisitions (
            id TEXT PRIMARY KEY,
            pub_date TEXT,
            fin_date TEXT,
            month TEXT,
            state TEXT,
            profile TEXT,
            cpv TEXT,
            title TEXT,
            authority TEXT,
            supplier TEXT,
            est_val REAL,
            final_val REAL,
            link TEXT
        )
    """)

    if not DATA_DIR.is_dir():
        return conn

    rows = []
    for csv_file in sorted(DATA_DIR.glob("*.csv")):
        month_name = csv_file.stem
        with csv_file.open(mode="r", newline="", encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                rows.append((
                    r.get("ID Achizitie", ""),
                    r.get("Data Publicarii", ""),
                    r.get("Data Finalizarii", ""),
                    month_name,
                    r.get("Stare", ""),
                    r.get("Profil Client", ""),
                    r.get("CPV", ""),
                    r.get("Titlu", ""),
                    r.get("Autoritate Contractanta", ""),
                    r.get("Furnizor", ""),
                    float(r.get("Valoare Estimata (RON)") or 0),
                    float(r.get("Valoare Finala (RON)") or 0),
                    r.get("Link", ""),
                ))

    conn.executemany(
        "INSERT OR IGNORE INTO acquisitions VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
        rows,
    )
    return conn


def fmt_ron(val: float) -> str:
    return f"{(val or 0):,.2f} RON".replace(",", " ")


def main():
    parser = argparse.ArgumentParser(description="Raport piață SEAP (din CSV-urile lunare)")
    parser.add_argument("--profile", help="Filtrează după profil (ex: PANOURI_ELECTRICE)")
    parser.add_argument("--keyword", help="Filtrează după cuvânt cheie în titlu")
    parser.add_argument("--month", help="Filtrează după lună (ex: 2026-12)")
    args = parser.parse_args()

    conn = load_into_sqlite()
    where_clauses = []
    params = []

    if args.profile:
        where_clauses.append("profile LIKE ?")
        params.append(f"%{args.profile}%")
    if args.keyword:
        where_clauses.append("UPPER(title) LIKE ?")
        params.append(f"%{args.keyword.upper()}%")
    if args.month:
        where_clauses.append("month = ?")
        params.append(args.month)

    where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""

    total_cnt, total_val = conn.execute(
        f"SELECT COUNT(*), COALESCE(SUM(final_val), 0) FROM acquisitions {where_sql}",
        params,
    ).fetchone()

    print(f"\n=== RAPORT SEAP ACHIZIȚII DIRECTE ===")
    print(f"Total contracte: {total_cnt} | Valoare cumulată: {fmt_ron(total_val)}")

    print("\n--- TOP 10 AUTORITĂȚI CONTRACTANTE ---")
    for auth, cnt, val in conn.execute(
        f"""
        SELECT authority, COUNT(*), SUM(final_val)
        FROM acquisitions {where_sql}
        GROUP BY authority ORDER BY SUM(final_val) DESC LIMIT 10
        """,
        params,
    ):
        print(f"  {cnt:>3}x | {fmt_ron(val):>18} | {auth}")

    print("\n--- TOP 10 FURNIZORI ---")
    for sup, cnt, val in conn.execute(
        f"""
        SELECT supplier, COUNT(*), SUM(final_val)
        FROM acquisitions {where_sql}
        GROUP BY supplier ORDER BY SUM(final_val) DESC LIMIT 10
        """,
        params,
    ):
        print(f"  {cnt:>3}x | {fmt_ron(val):>18} | {sup}")

    print("\n--- TOP 10 CODURI CPV ---")
    for cpv, cnt, val in conn.execute(
        f"""
        SELECT cpv, COUNT(*), SUM(final_val)
        FROM acquisitions {where_sql}
        GROUP BY cpv ORDER BY SUM(final_val) DESC LIMIT 10
        """,
        params,
    ):
        print(f"  {cnt:>3}x | {fmt_ron(val):>18} | {cpv}")


if __name__ == "__main__":
    main()
