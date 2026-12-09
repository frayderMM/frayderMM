"""Genera los gráficos de "Mis datos en GitHub" a partir de la API GraphQL de GitHub.

Uso:  GITHUB_TOKEN=... python scripts/github_stats.py <usuario> <carpeta_salida>
      python scripts/github_stats.py --demo <carpeta_salida>   (datos de prueba, sin token)

Crea: stats.svg, langs.svg, activity.svg
"""
import json
import math
import os
import random
import sys
import urllib.request
from collections import defaultdict
from datetime import date

BLUE, CYAN, ICE, SOFT, MUTED = "#3b82f6", "#38bdf8", "#e0f2fe", "#93c5fd", "#64748b"
PALETTE = ["#3b82f6", "#38bdf8", "#1d4ed8", "#93c5fd", "#0ea5e9", "#6366f1", "#64748b"]
EXCLUDE = {"HTML", "CSS", "TeX", "SCSS", "Less"}
MONO = "font-family=\"'JetBrains Mono','Fira Code',Consolas,'Courier New',monospace\""
SANS = "font-family=\"'Segoe UI','Helvetica Neue',Arial,sans-serif\""
DAYS = ["Dom", "Lun", "Mar", "Mié", "Jue", "Vie", "Sáb"]
MONTHS = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]

QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, first: 100) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name } } }
      }
    }
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { contributionCount date weekday } }
      }
    }
  }
}"""


def fetch(login, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "profile-stats-script"},
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        payload = json.load(r)
    if "errors" in payload:
        raise SystemExit(f"GraphQL error: {payload['errors']}")
    return payload["data"]["user"]


def demo():
    random.seed(4)
    weeks = []
    d0 = date.fromordinal(date.today().toordinal() - 364)
    for w in range(53):
        days = []
        for k in range(7):
            dd = date.fromordinal(d0.toordinal() + w * 7 + k)
            days.append({"contributionCount": max(0, int(random.gauss(2, 3))), "date": dd.isoformat(),
                         "weekday": (dd.weekday() + 1) % 7})
        weeks.append({"contributionDays": days})
    langs = [("Jupyter Notebook", 9e6), ("Python", 4e6), ("Kotlin", 2e6), ("C#", 1.5e6), ("TypeScript", 1e6), ("Vue", 6e5), ("Java", 3e5)]
    return {"followers": {"totalCount": 4},
            "repositories": {"totalCount": 80, "nodes": [{"stargazerCount": 1, "languages": {"edges": [{"size": s, "node": {"name": n}} for n, s in langs]}}]},
            "contributionsCollection": {"contributionCalendar": {"totalContributions": 556, "weeks": weeks}}}


def frame(w, h, title, body, extra_css=""):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{title}">
<defs>
  <linearGradient id="g" x1="0" x2="1"><stop offset="0" stop-color="{BLUE}"/><stop offset="1" stop-color="{CYAN}"/></linearGradient>
  <linearGradient id="area" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{BLUE}" stop-opacity=".45"/><stop offset="1" stop-color="{BLUE}" stop-opacity="0"/></linearGradient>
  <filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="3" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
  <style>
    .in {{ animation: in .8s ease-out backwards; }}
    @keyframes in {{ from {{ opacity: 0; transform: translateY(6px); }} to {{ opacity: 1; transform: translateY(0); }} }}
    {extra_css}
  </style>
</defs>
<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="16" fill="#020617" stroke="{BLUE}" stroke-opacity=".55"/>
<rect x="1" y="1" width="{w-2}" height="40" rx="16" fill="#0b1530"/><rect x="1" y="28" width="{w-2}" height="13" fill="#0b1530"/>
<circle cx="24" cy="21" r="5.5" fill="#ff5f57"/><circle cx="42" cy="21" r="5.5" fill="#febc2e"/><circle cx="60" cy="21" r="5.5" fill="#28c840"/>
<text x="{w-22}" y="26" text-anchor="end" {MONO} font-size="13" fill="{MUTED}">{title}</text>
{body}
</svg>
'''


def stats_svg(u):
    cal = u["contributionsCollection"]["contributionCalendar"]
    stars = sum(n["stargazerCount"] for n in u["repositories"]["nodes"])
    kpis = [("CONTRIBUCIONES", f'{cal["totalContributions"]:,}'.replace(",", " "), "último año"),
            ("REPOS PÚBLICOS", str(u["repositories"]["totalCount"]), "propios"),
            ("ESTRELLAS", str(stars), "recibidas"),
            ("SEGUIDORES", str(u["followers"]["totalCount"]), "en GitHub")]
    body = ""
    for i, (label, value, sub) in enumerate(kpis):
        x, y = 22 + (i % 2) * 288, 58 + (i // 2) * 116
        body += (f'<g class="in" style="animation-delay:{i*0.15:.2f}s"><rect x="{x}" y="{y}" width="270" height="102" rx="12" fill="#0b1530" stroke="{BLUE}" stroke-opacity=".35"/>'
                 f'<text x="{x+18}" y="{y+28}" {MONO} font-size="12" letter-spacing="1.5" fill="{MUTED}">{label}</text>'
                 f'<text x="{x+18}" y="{y+72}" {SANS} font-size="38" font-weight="800" fill="url(#g)">{value}</text>'
                 f'<text x="{x+252}" y="{y+72}" text-anchor="end" {MONO} font-size="12" fill="{SOFT}">{sub}</text></g>')
    return frame(600, 300, "github.describe()", body)


def langs_svg(u):
    tot = defaultdict(int)
    for n in u["repositories"]["nodes"]:
        for e in n["languages"]["edges"]:
            if e["node"]["name"] not in EXCLUDE:
                tot[e["node"]["name"]] += e["size"]
    items = sorted(tot.items(), key=lambda kv: -kv[1])
    top, rest = items[:6], sum(v for _, v in items[6:])
    if rest:
        top.append(("Otros", rest))
    total = sum(v for _, v in top) or 1
    cx, cy, r, sw = 150, 170, 82, 30
    circ = 2 * math.pi * r
    arcs, legend, off = "", "", 0.0
    for i, (name, v) in enumerate(top):
        frac = v / total
        seg = circ * frac
        color = PALETTE[i % len(PALETTE)]
        arcs += (f'<circle class="arc" style="animation-delay:{i*0.12:.2f}s" cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{color}" stroke-width="{sw}" '
                 f'stroke-dasharray="{max(seg-2,0.1):.2f} {circ:.2f}" stroke-dashoffset="{-off:.2f}" transform="rotate(-90 {cx} {cy})"/>')
        off += seg
        y = 76 + i * 31
        legend += (f'<g class="in" style="animation-delay:{0.3+i*0.1:.2f}s"><rect x="300" y="{y-11}" width="12" height="12" rx="3" fill="{color}"/>'
                   f'<text x="322" y="{y}" {MONO} font-size="14" fill="{ICE}">{name}</text>'
                   f'<text x="574" y="{y}" text-anchor="end" {MONO} font-size="14" fill="{SOFT}">{frac*100:.1f}%</text></g>')
    center = (f'<text x="{cx}" y="{cy-4}" text-anchor="middle" {SANS} font-size="26" font-weight="800" fill="#ffffff">{len(items)}</text>'
              f'<text x="{cx}" y="{cy+18}" text-anchor="middle" {MONO} font-size="12" fill="{SOFT}">lenguajes</text>')
    css = (".arc { animation: arc 1.6s ease-out backwards; } "
           "@keyframes arc { from { opacity: 0; transform-origin: 150px 170px; transform: rotate(-90deg) scale(.6); } to { opacity: 1; } }")
    return frame(600, 300, "languages.value_counts(normalize=True)", arcs + center + legend, css)


def activity_svg(u):
    weeks = u["contributionsCollection"]["contributionCalendar"]["weeks"]
    vals = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in weeks]
    first_days = [w["contributionDays"][0]["date"] for w in weeks]
    by_wd = [0] * 7
    for w in weeks:
        for d in w["contributionDays"]:
            by_wd[d["weekday"]] += d["contributionCount"]
    total = sum(vals)
    best = max(vals) if vals else 0
    x0, x1, y0, y1 = 60, 840, 96, 280
    mx = max(best, 1)
    n = len(vals)
    pts = [(x0 + (x1 - x0) * i / max(n - 1, 1), y1 - (y1 - y0) * v / mx) for i, v in enumerate(vals)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    area = f"M{x0},{y1} L" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + f" L{x1},{y1} Z"
    grid = ""
    for k in range(5):
        y = y1 - (y1 - y0) * k / 4
        grid += (f'<line x1="{x0}" y1="{y:.1f}" x2="{x1}" y2="{y:.1f}" stroke="{BLUE}" stroke-opacity="{.25 if k == 0 else .08}"/>'
                 f'<text x="{x0-10}" y="{y+4:.1f}" text-anchor="end" {MONO} font-size="11" fill="{MUTED}">{round(mx*k/4)}</text>')
    seen = set()
    for i, ds in enumerate(first_days):
        m = int(ds[5:7])
        if m not in seen and i % 1 == 0:
            seen.add(m)
            if i > 0 and int(first_days[i - 1][5:7]) != m:
                grid += f'<text x="{pts[i][0]:.1f}" y="{y1+20}" text-anchor="middle" {MONO} font-size="11" fill="{MUTED}">{MONTHS[m-1]}</text>'
    bi = vals.index(best) if vals else 0
    peak = (f'<circle class="in" style="animation-delay:2.2s" cx="{pts[bi][0]:.1f}" cy="{pts[bi][1]:.1f}" r="5" fill="{ICE}" filter="url(#glow)"/>'
            f'<text class="in" style="animation-delay:2.3s" x="{pts[bi][0]:.1f}" y="{pts[bi][1]-12:.1f}" text-anchor="middle" {MONO} font-size="11" fill="{ICE}">máx {best}</text>') if vals else ""
    # weekday bars
    order = [1, 2, 3, 4, 5, 6, 0]
    wmx = max(by_wd) or 1
    bars = f'<text x="880" y="74" {MONO} font-size="12" letter-spacing="1.5" fill="{MUTED}">POR DÍA</text>'
    for j, wd in enumerate(order):
        y = 92 + j * 26
        w = 200 * by_wd[wd] / wmx
        bars += (f'<text x="912" y="{y+13}" text-anchor="end" {MONO} font-size="12" fill="{ICE}">{DAYS[wd]}</text>'
                 f'<rect x="922" y="{y}" width="200" height="16" rx="5" fill="#0b1530"/>'
                 f'<rect class="bar" style="animation-delay:{0.4+j*0.08:.2f}s" x="922" y="{y}" width="{max(w,2):.1f}" height="16" rx="5" fill="url(#g)"/>'
                 f'<text x="1160" y="{y+13}" text-anchor="end" {MONO} font-size="12" fill="{SOFT}">{by_wd[wd]}</text>')
    top_day = DAYS[max(range(7), key=lambda k: by_wd[k])]
    summary = (f'<text x="880" y="300" {MONO} font-size="12" fill="{SOFT}">Total: <tspan fill="#ffffff" font-weight="700">{total}</tspan> · '
               f'Día top: <tspan fill="#ffffff" font-weight="700">{top_day}</tspan></text>')
    plen = sum(math.dist(pts[i], pts[i + 1]) for i in range(n - 1)) + 10
    css = (f".line {{ stroke-dasharray: {plen:.0f}; animation: draw 2.2s ease-out backwards; }} "
           f"@keyframes draw {{ from {{ stroke-dashoffset: {plen:.0f}; }} to {{ stroke-dashoffset: 0; }} }} "
           ".areaf { animation: in 1.2s ease-out 1s backwards; } "
           ".bar { transform-box: fill-box; transform-origin: 0 50%; animation: grow 1s cubic-bezier(.2,.8,.2,1) backwards; } "
           "@keyframes grow { from { transform: scaleX(0); } to { transform: scaleX(1); } }")
    body = (f'<text x="{x0}" y="64" {MONO} font-size="12" letter-spacing="1.5" fill="{MUTED}">CONTRIBUCIONES POR SEMANA · ÚLTIMOS 12 MESES</text>'
            f'{grid}<path class="areaf" d="{area}" fill="url(#area)"/>'
            f'<polyline class="line" points="{line}" fill="none" stroke="{CYAN}" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round" filter="url(#glow)"/>'
            f'{peak}{bars}{summary}')
    return frame(1200, 330, "contributions.resample('W').sum().plot()", body, css)


def main():
    if sys.argv[1] == "--demo":
        user, out = demo(), sys.argv[2]
    else:
        token = os.environ.get("GITHUB_TOKEN")
        if not token:
            raise SystemExit("Falta GITHUB_TOKEN")
        user, out = fetch(sys.argv[1], token), sys.argv[2]
    os.makedirs(out, exist_ok=True)
    for name, svg in (("stats.svg", stats_svg(user)), ("langs.svg", langs_svg(user)), ("activity.svg", activity_svg(user))):
        with open(os.path.join(out, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(svg)
        print("ok", name)


if __name__ == "__main__":
    main()
