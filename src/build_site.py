import csv
import html
from datetime import datetime
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
CSV_FILE = ROOT_DIR / "oportunitati_deschise.csv"
OUTPUT_DIR = ROOT_DIR / "docs"
SITE_TITLE = "SEAP Radar — Oportunități Publice Active"


def is_active_deadline(raw: str | None) -> bool:
    if not raw or raw.strip() in ("", "N/A"):
        return True
    try:
        dt = datetime.fromisoformat(raw.strip().replace("Z", "+00:00"))
        now = datetime.now(dt.tzinfo) if dt.tzinfo else datetime.now()
        return dt >= now
    except ValueError:
        return True


def load_rows() -> list[dict]:
    if not CSV_FILE.is_file():
        return []
    with CSV_FILE.open(mode="r", newline="", encoding="utf-8-sig") as f:
        rows = [r for r in csv.DictReader(f) if is_active_deadline(r.get("Termen Limita"))]
    # Cele mai recent extrase apar primele
    rows.sort(key=lambda r: r.get("Data Extragerii") or "", reverse=True)
    return rows


def format_value(raw: str) -> str:
    try:
        val = float(raw)
        if val <= 0:
            return "Nespecificată"
        return f"{val:,.2f} RON".replace(",", " ").replace(".", ",")
    except (ValueError, TypeError):
        return "Nespecificată"


def format_deadline(raw: str) -> str:
    if not raw or raw == "N/A":
        return "N/A"
    return raw.replace("T", " ")[:16]


def render_html(rows: list[dict]) -> str:
    updated_at = datetime.now().strftime("%d.%m.%Y %H:%M")

    profiles = sorted({
        p.strip()
        for r in rows
        for p in (r.get("Profil Client") or "").split("+")
        if p.strip()
    })

    profile_options = "".join(
        f'<option value="{html.escape(p)}">{html.escape(p.replace("_", " ").title())}</option>'
        for p in profiles
    )

    cards = []
    for r in rows:
        notice_id = html.escape(r.get("ID Anunt") or "N/A")
        profile_raw = r.get("Profil Client") or "GENERAL"
        profile_badges = "".join(
            f'<span class="px-2 py-0.5 text-xs font-semibold rounded bg-blue-50 text-blue-700 border border-blue-200">'
            f'{html.escape(p.strip().replace("_", " "))}</span>'
            for p in profile_raw.split("+") if p.strip()
        )
        title = html.escape(r.get("Titlu") or "Fără titlu")
        authority = html.escape(r.get("Autoritate Contractanta") or "N/A")
        cpv = html.escape(r.get("CPV") or "N/A")
        val_str = format_value(r.get("Valoare (RON)"))
        deadline_str = html.escape(format_deadline(r.get("Termen Limita")))
        extracted_at = html.escape((r.get("Data Extragerii") or "")[:16])
        link = html.escape(r.get("Link") or "https://e-licitatie.ro")

        search_idx = html.escape(
            f"{notice_id} {title} {authority} {cpv} {profile_raw}".lower()
        )
        profile_attr = html.escape(profile_raw)

        cards.append(f"""
            <article class="notice-card bg-white rounded-xl shadow-sm border border-slate-200 p-5 hover:border-blue-300 transition"
                     data-search="{search_idx}" data-profiles="{profile_attr}">
                <div class="flex flex-wrap items-start justify-between gap-3 mb-2">
                    <div class="flex flex-wrap items-center gap-2">
                        <span class="text-xs font-bold tracking-wide text-slate-600 bg-slate-100 px-2 py-0.5 rounded">{notice_id}</span>
                        {profile_badges}
                    </div>
                    <div class="text-right">
                        <span class="text-xs text-slate-400 block">Valoare estimată</span>
                        <span class="text-base font-extrabold text-emerald-700">{val_str}</span>
                    </div>
                </div>

                <h2 class="text-base font-bold text-slate-900 leading-snug mb-2">{title}</h2>

                <div class="text-sm text-slate-600 space-y-1 mb-4">
                    <p><strong class="text-slate-700">Autoritate:</strong> {authority}</p>
                    <p><strong class="text-slate-700">CPV:</strong> {cpv}</p>
                </div>

                <div class="pt-3 border-t border-slate-100 flex flex-wrap items-center justify-between gap-3">
                    <div class="flex flex-wrap gap-4 text-xs text-slate-500">
                        <span><strong class="text-slate-700">Termen limită:</strong> {deadline_str}</span>
                        <span><strong class="text-slate-700">Identificat:</strong> {extracted_at}</span>
                    </div>
                    <a href="{link}" target="_blank" rel="noopener noreferrer"
                       class="inline-block px-3.5 py-1.5 text-sm font-medium text-white bg-blue-600 rounded-lg hover:bg-blue-700 transition">
                        Vezi în SEAP →
                    </a>
                </div>
            </article>
        """)

    content = (
        "\n".join(cards)
        if cards
        else '<div class="bg-white rounded-xl border border-slate-200 p-8 text-center text-slate-500">Nu există încă oportunități indexate.</div>'
    )

    return f"""<!DOCTYPE html>
<html lang="ro">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{html.escape(SITE_TITLE)}</title>
    <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-slate-50 text-slate-800 min-h-screen flex flex-col">
    <header class="bg-white border-b border-slate-200">
        <div class="max-w-5xl mx-auto px-4 py-6 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
            <div>
                <h1 class="text-2xl font-extrabold text-slate-900">{html.escape(SITE_TITLE)}</h1>
                <p class="text-sm text-slate-500">Monitorizare automată a anunțurilor de publicitate (AdvNotice) din platforma SEAP / e-licitatie.ro.</p>
            </div>
            <div class="text-left sm:text-right text-xs text-slate-500">
                <div><strong class="text-slate-800">{len(rows)}</strong> oportunități în listă</div>
                <div>Actualizat: {updated_at}</div>
            </div>
        </div>
    </header>

    <main class="max-w-5xl w-full mx-auto px-4 py-6 flex-1">
        <div class="bg-white p-4 rounded-xl shadow-sm border border-slate-200 mb-6 flex flex-col sm:flex-row gap-3">
            <input id="searchInput" type="text" placeholder="Caută după cuvânt cheie, autoritate, CPV sau ID anunț..."
                   class="flex-1 px-3.5 py-2 text-sm border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500">
            <select id="profileFilter" class="px-3.5 py-2 text-sm border border-slate-300 rounded-lg bg-white focus:outline-none focus:ring-2 focus:ring-blue-500">
                <option value="">Toate profilurile</option>
                {profile_options}
            </select>
        </div>

        <div id="cardsContainer" class="space-y-4">
            {content}
        </div>
        <p id="noResults" class="hidden text-center text-slate-500 py-8">Niciun anunț nu corespunde filtrelor selectate.</p>
    </main>

    <footer class="bg-white border-t border-slate-200 mt-10">
        <div class="max-w-5xl mx-auto px-4 py-5 text-xs text-slate-500">
            Date preluate automat din sursa publică oficială SEAP (e-licitatie.ro). Verificați întotdeauna documentația completă și termenele-limită direct pe portal înainte de ofertare.
        </div>
    </footer>

    <script>
        const searchInput = document.getElementById('searchInput');
        const profileFilter = document.getElementById('profileFilter');
        const cards = document.querySelectorAll('.notice-card');
        const noResults = document.getElementById('noResults');

        function applyFilters() {{
            const query = searchInput.value.toLowerCase().trim();
            const prof = profileFilter.value;
            let visible = 0;

            cards.forEach(card => {{
                const matchesText = !query || card.dataset.search.includes(query);
                const matchesProfile = !prof || card.dataset.profiles.split('+').includes(prof);
                const show = matchesText && matchesProfile;
                card.style.display = show ? '' : 'none';
                if (show) visible++;
            }});

            noResults.classList.toggle('hidden', visible > 0 || cards.length === 0);
        }}

        searchInput.addEventListener('input', applyFilters);
        profileFilter.addEventListener('change', applyFilters);
    </script>
</body>
</html>
"""


def build():
    rows = load_rows()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    out_file = OUTPUT_DIR / "index.html"
    out_file.write_text(render_html(rows), encoding="utf-8")
    print(f"Site generat cu succes în {out_file} ({len(rows)} oportunități).")


if __name__ == "__main__":
    build()
