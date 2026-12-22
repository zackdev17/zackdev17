"""Generates the profile SVGs (dark and light) from GitHub data. Standard library only."""
import base64
import datetime as dt
import json
import math
import os
import re
import urllib.request
from html import escape
from pathlib import Path

USER = os.environ.get("GH_USER", "zackdev17")
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"

# One dark theme (after zackuplay.web.id) so it looks the same on every device
T = dict(bg="#0b0c11", card="#15161f", line="#2b2c3a", text="#f4f4f8", muted="#a7a8c0", accent="#5b86ff",
         chart=["#ef4444", "#facc15", "#22c55e", "#f97316", "#a855f7", "#ec4899"])
C = T["chart"]

PROJECTS = [
    ("zackira-bot", "Zackira Bot", "Multi-device WhatsApp bot", "built with Node.js and Baileys.", ["Node.js", "Baileys"]),
    ("zackira-ai", "Zackira AI", "Your personal", "smart assistant.", ["AI", "Web"]),
    ("zackuplay", "Zackuplay", "Anime streaming platform", "with Indonesian subtitles.", ["Streaming", "Web"]),
    ("zack-debeat", "Zack Debeat", "Audio streaming platform", "using Google's official API.", ["Audio", "API"]),
    ("cashier-app", "Cashier App", "Orders, product editing,", "and daily sales reports.", ["Point of sale"]),
    ("yoru-no-shinobi", "Yoru no Shinobi", "Japanese-themed 2D", "endless runner game.", ["Godot", "GDScript"]),
    ("rainbow-indent", "Rainbow Indent", "Acode plugin that colors", "each indentation level.", ["Acode", "Plugin"]),
]

# Where each hand-written card links. A public repo matched here gets no second, automatic card.
LINKS = {
    "zackira-bot": "https://github.com/zackdev17/Zackira-AI",
    "zackira-ai": "https://zackiraai.web.id",
    "zackuplay": "https://zackuplay.web.id",
    "zack-debeat": "https://zackdebeat.web.id",
    "cashier-app": "https://zackofficialdev.my.id",
    "yoru-no-shinobi": "https://github.com/zackdev17/Yoru-no-Shinobi",
    "rainbow-indent": f"https://github.com/{USER}?tab=repositories",  # replaced by the repo once found
}
# Repositories to keep off the profile, by exact name
HIDDEN = set()

STACK = ["HTML & CSS", "React", "Tailwind CSS", "JavaScript", "TypeScript",
         "Node.js", "Python", "REST API", "Arduino / IoT", "GDScript"]


def fonts():
    css = ""
    for family, weight, name in (("T", 700, "title"), ("B", 400, "body"), ("B", 600, "bold")):
        data = base64.b64encode((OUT / "fonts" / f"{name}.woff2").read_bytes()).decode()
        css += (f"@font-face{{font-family:{family};font-weight:{weight};"
                f"src:url(data:font/woff2;base64,{data}) format('woff2')}}")
    return css


def api(url, body=None):
    req = urllib.request.Request(url, data=body, headers={
        "Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
        "Accept": "application/vnd.github+json",
    })
    with urllib.request.urlopen(req, timeout=30) as res:
        return json.load(res)


def months(days):
    out = {}
    for d in days:
        out[d["date"][:7]] = out.get(d["date"][:7], 0) + d["contributionCount"]
    return sorted(out.items())


def fetch():
    repos = api(f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner")
    repos = [r for r in repos if not r["fork"] and r["name"].lower() != USER.lower()]
    langs, projects = {}, {}
    for r in repos:
        data = api(r["languages_url"])
        for name, size in data.items():
            langs[name] = langs.get(name, 0) + size
        if data:
            projects[r["name"]] = sum(data.values())
    query = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
        totalContributions weeks{contributionDays{contributionCount date contributionLevel}}}
        totalCommitContributions totalIssueContributions totalPullRequestContributions
        totalPullRequestReviewContributions
        commitContributionsByRepository(maxRepositories:100){repository{nameWithOwner isPrivate}}}}}"""
    res = api("https://api.github.com/graphql",
              json.dumps({"query": query, "variables": {"u": USER}}).encode())
    col = res["data"]["user"]["contributionsCollection"]
    cal = col["contributionCalendar"]
    weeks = [(w["contributionDays"][0]["date"],
              sum(d["contributionCount"] for d in w["contributionDays"]))
             for w in cal["weeks"]]
    return {"repos": len(repos), "stars": sum(r["stargazers_count"] for r in repos),
            "langs": langs, "projects": projects,
            "total": cal["totalContributions"], "weeks": weeks,
            "months": months(d for w in cal["weeks"] for d in w["contributionDays"]),
            "calendar": [[[x["date"], x["contributionLevel"]] for x in w["contributionDays"]]
                         for w in cal["weeks"]],
            "kinds": {"Commits": col["totalCommitContributions"],
                      "Issues": col["totalIssueContributions"],
                      "Pull requests": col["totalPullRequestContributions"],
                      "Code review": col["totalPullRequestReviewContributions"]},
            # private repository names are never written to the public profile
            "contributed": [c["repository"]["nameWithOwner"] for c in col["commitContributionsByRepository"]
                            if not c["repository"]["isPrivate"]],
            "repo_list": [{k: r.get(k) for k in ("name", "description", "html_url", "homepage",
                                                  "language", "topics", "archived", "created_at")}
                          for r in repos]}


def text(x, y, s, size, fill=T["text"], weight=400, font="B", anchor="start"):
    return (f'<text x="{x}" y="{y}" font-family="{font},Arial,sans-serif" font-size="{size}" '
            f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{escape(str(s))}</text>')


def rect(x, y, w, h, fill, r=16, stroke="none", extra=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" {extra}/>'


def card(w, h):
    return rect(1, 1, w - 2, h - 2, T["card"], 20, T["line"], 'stroke-width="2"')


def delay(seconds):
    return f'style="animation-delay:{seconds:.2f}s"'


# Every animation loops, and nothing is hidden when animation is off
ANIM = (
    "@keyframes type{0%{transform:scaleX(.08)}35%,85%{transform:scaleX(1)}100%{transform:scaleX(.08)}}"
    "@keyframes float{50%{transform:translateY(-4px)}}"
    "@keyframes pulse{50%{opacity:.35}}"
    "@keyframes slide{50%{transform:translateX(250px)}}"
    "@keyframes sweep{from{transform:translateX(-90px)}to{transform:translateX(460px)}}"
    "@keyframes fill{from{transform:scaleX(0)}to{transform:scaleX(1)}}"
    "@keyframes wave{50%{transform:scaleY(.7)}}"
    ".type{animation:type 5s ease-in-out infinite;transform-box:fill-box;transform-origin:left}"
    ".float{animation:float 2.6s ease-in-out infinite}"
    ".pulse{animation:pulse 2s ease-in-out infinite}"
    ".slide{animation:slide 5s ease-in-out infinite}"
    ".sweep{animation:sweep 3.5s linear infinite}"
    ".fill{animation:fill 4s linear infinite;transform-box:fill-box;transform-origin:left}"
    ".wave{animation:wave 2.4s ease-in-out infinite;transform-box:fill-box;transform-origin:bottom}"
    "@media(prefers-reduced-motion:reduce){*{animation:none!important}}")


def save(name, w, h, body, label, font_css):
    (OUT / f"{name}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'role="img" aria-label="{escape(label)}"><style>{font_css}{ANIM}</style>{body}</svg>',
        encoding="utf-8")


def code_window(x, y, w, h):
    body = rect(x, y, w, h, T["bg"], 14, T["line"])
    for i, color in enumerate((C[0], C[1], C[2])):
        body += f'<circle cx="{x + 20 + i * 18}" cy="{y + 20}" r="5" fill="{color}"/>'
    for i, (indent, share) in enumerate(((0, .42), (18, .68), (18, .5), (36, .56), (18, .62))):
        body += rect(x + 18 + indent, y + 42 + i * 20, int((w - 36) * share), 8, C[i], 4,
                     extra=f'class="type" {delay(i * .35)}')
    return body


def progress(x, y, width):
    body, part = "", (width - 4 * 8) / 5
    for i in range(5):
        left = x + i * (part + 8)
        body += rect(left, y, part, 5, T["line"], 2)
        body += rect(left, y, part, 5, C[i], 2, extra=f'class="fill" {delay(i * -.8)}')
    return body


def pills(x, y):
    body = ""
    for i, (label, width) in enumerate((("Web apps", 108), ("Bots", 70), ("Automation", 122), ("Games", 82))):
        body += rect(x, y, width, 34, T["bg"], 17, C[i])
        body += f'<circle class="pulse" {delay(i * .4)} cx="{x + 17}" cy="{y + 17}" r="4" fill="{C[i]}"/>'
        body += text(x + 28, y + 22, label, 14, weight=600)
        x += width + 8
    return body


def intro(x, y, size):
    return (f'<circle class="pulse" cx="{x + 6}" cy="{y - 5}" r="6" fill="{C[2]}"/>'
            + text(x + 20, y, "Junior Developer", 17, weight=600)
            + f'<text x="{x}" y="{y + size + 14}" font-family="T,Arial,sans-serif" font-size="{size}" '
              f'font-weight="700" fill="{T["text"]}">Hi, I\'m <tspan fill="{T["accent"]}">Zack</tspan></text>')


def hero_narrow():
    body = card(420, 450) + intro(24, 44, 48)
    body += text(24, 140, "I turn ideas into useful digital", 18, T["muted"])
    body += text(24, 166, "products for the web and beyond.", 18, T["muted"])
    for i, (label, x, y, w) in enumerate((("Web apps", 24, 190, 120), ("Bots", 154, 190, 84),
                                          ("Automation", 248, 190, 138), ("Games", 24, 234, 96))):
        body += rect(x, y, w, 34, T["bg"], 17, C[i])
        body += f'<circle class="pulse" {delay(i * .4)} cx="{x + 18}" cy="{y + 17}" r="4" fill="{C[i]}"/>'
        body += text(x + 30, y + 23, label, 15, weight=600)
    body += code_window(24, 284, 372, 138) + progress(24, 434, 372)
    return 420, 450, body, "Hi, I'm Zack, Junior Developer"


def hero_wide():
    body = card(850, 280) + intro(36, 56, 52)
    body += text(36, 160, "I turn ideas into useful digital products:", 18, T["muted"])
    body += text(36, 186, "web apps, WhatsApp bots, and 2D games.", 18, T["muted"])
    body += pills(36, 208) + code_window(520, 42, 294, 190) + progress(36, 258, 778)
    return 850, 280, body, "Hi, I'm Zack, Junior Developer"


ICONS = {
    "projects": "M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h6v6h-6z",
    "stack": "M12 3l9 5-9 5-9-5zM3 13l9 5 9-5",
    "stats": "M5 20v-7M12 20V4M19 20v-11",
    "portfolio": "M3 8h18v12H3zM9 8V5h6v3M3 13h18",
    "contact": "M3 6h18v12H3zM3 7l9 7 9-7",
    "dashboard": "M4 4v16h16M8 15l4-5 3 3 5-7",
}
BUTTONS = [("projects", "Projects", 0), ("stack", "Stack", 3), ("stats", "Stats", 2),
           ("portfolio", "Portfolio", 4), ("contact", "Contact", 5), ("dashboard", "Dashboard", 1)]


def button(i, key, label, color):
    c = C[color]
    body = rect(2, 2, 116, 100, T["card"], 20, c, 'stroke-width="3"')
    body += f'<g class="float" {delay(i * .25)}>' + rect(38, 16, 44, 44, c, 13)
    body += (f'<path transform="translate(48 26)" d="{ICONS[key]}" fill="none" stroke="#0b0c11" '
             'stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></g>')
    body += text(60, 87, label, 18, weight=600, anchor="middle")
    return 120, 104, body, label


def heading(plain, colored, color):
    body = rect(2, 12, 7, 38, C[color], 3, extra='class="pulse"')
    body += (f'<text x="22" y="42" font-family="T,Arial,sans-serif" font-size="32" font-weight="700" '
             f'fill="{T["text"]}">{plain} <tspan fill="{T["accent"]}">{colored}</tspan></text>')
    body += rect(22, 54, 60, 4, C[color], 2, extra='class="slide"')
    return 420, 64, body, f"{plain} {colored}"


def project(item, i):
    _, name, line1, line2, tags = item
    c = C[i % 6]
    body = card(420, 224) + rect(26, 1, 80, 6, c, 3, extra=f'class="slide" {delay(i * -.7)}')
    body += text(26, 52, name, 27, font="T", weight=700)
    body += text(26, 90, line1, 18, T["muted"]) + text(26, 116, line2, 18, T["muted"])
    x = 26
    for tag in tags:
        width = len(tag) * 8.6 + 28
        body += rect(x, 134, width, 32, T["bg"], 16, c) + text(x + width / 2, 155, tag, 15, anchor="middle")
        x += width + 10
    body += text(26, 200, "View details", 17, c, 600)
    body += f'<g class="pulse" {delay(i * .3)}>' + text(130, 200, "→", 19, c, 600) + "</g>"
    return 420, 238, body, f"{name}: {line1} {line2}"


ICON_FILE = Path(__file__).resolve().parent / "icons.json"
COVERED = {"HTML": "HTML & CSS", "CSS": "HTML & CSS"}
API_PATH = "M8 5 1 12l7 7 2-2-5-5 5-5zm8 0-2 2 5 5-5 5 2 2 7-7z"


def stack_items(d):
    """Fixed skills first, then any new language found in the public repositories."""
    items = list(STACK)
    for name, _ in sorted(d["langs"].items(), key=lambda kv: -kv[1]):
        if COVERED.get(name, name) not in items:
            items.append(name)
    return items


def readable(color):
    lum = sum(w * int(color[i:i + 2], 16) for w, i in ((.299, 1), (.587, 3), (.114, 5)))
    return color if lum > 75 else T["text"]


def share_label(name, d):
    """Share of code bytes in public repos. Tools and frameworks have no measured share."""
    total = sum(d["langs"].values())
    keys = ["HTML", "CSS"] if name == "HTML & CSS" else [name]
    size = sum(d["langs"].get(k, 0) for k in keys)
    if not total or not size:
        return ""
    share = size / total * 100
    return "<0.1%" if share < .1 else f"{share:.1f}%"


def stack(d):
    icons = json.loads(ICON_FILE.read_text(encoding="utf-8"))
    items = stack_items(d)
    body = ""
    rows = math.ceil(len(items) / 3)
    for i, name in enumerate(items):
        row = i // 3
        in_row = len(items) - row * 3 if row == rows - 1 else 3
        x = i % 3 * 142 + (3 - in_row) * 71  # centre the last row
        y = row * 132
        body += rect(x + 2, y + 2, 132, 122, T["card"], 18, T["line"], 'stroke-width="2"')
        body += f'<g class="float" {delay((i % 3) * .3 + row * .2)}>'
        keys = ["HTML", "CSS"] if name == "HTML & CSS" else [name]
        if name == "REST API":
            body += f'<path transform="translate({x + 47} {y + 16}) scale(1.75)" d="{API_PATH}" fill="{C[2]}"/>'
        elif keys[0] in icons:
            size = 36 if len(keys) > 1 else 46
            for n, key in enumerate(keys):
                left = x + 68 - (size * len(keys) + 4 * (len(keys) - 1)) / 2 + n * (size + 4)
                body += (f'<path transform="translate({left} {y + 36 - size / 2}) scale({size / 24})" '
                         f'd="{icons[key]["path"]}" fill="{readable(icons[key]["hex"])}"/>')
        else:
            body += text(x + 68, y + 48, name[:2], 34, C[i % 6], 700, "T", "middle")
        label = name if len(name) <= 13 else name[:12] + "…"
        share = share_label(name, d)
        body += "</g>" + text(x + 68, y + (86 if share else 96), label, 16, weight=600, anchor="middle")
        if share:
            body += text(x + 68, y + 110, share, 17, C[i % 6], 700, "T", "middle")
    height = rows * 132 - 6
    return 420, height, body, "Tech stack: " + ", ".join(items)


def overview(d):
    items = [("Public repos", d["repos"]), ("Stars", d["stars"]), ("Languages", len(d["langs"])),
             ("Contributions", "-" if d["total"] is None else d["total"])]
    body = ""
    for i, (label, value) in enumerate(items):
        x, y = i % 2 * 214, i // 2 * 138
        body += rect(x + 2, y + 2, 202, 124, T["card"], 18, T["line"], 'stroke-width="2"')
        body += rect(x + 22, y + 18, 40, 6, C[i], 3, extra=f'class="pulse" {delay(i * .4)}')
        body += text(x + 22, y + 76, value, 46, C[i], 700, "T") + text(x + 22, y + 106, label, 17, T["muted"])
    return 420, 278, body, "Overview: " + ", ".join(f"{a} {b}" for a, b in items)


def languages(d):
    total = sum(d["langs"].values()) or 1
    top = sorted(d["langs"].items(), key=lambda kv: -kv[1])
    if len(top) > 6:
        top = top[:5] + [("Other", sum(v for _, v in top[5:]))]
    height = 100 + 36 * len(top)
    body = card(420, height) + text(24, 40, "Language distribution", 21, font="T", weight=700)
    body += '<clipPath id="c"><rect x="24" y="58" width="372" height="18" rx="9"/></clipPath><g clip-path="url(#c)">'
    x = 24.0
    for i, (_, size) in enumerate(top):
        width = 372 * size / total
        body += f'<rect x="{x:.2f}" y="58" width="{width:.2f}" height="18" fill="{C[i]}"/>'
        x += width
    body += '<rect class="sweep" x="0" y="58" width="60" height="18" fill="#fff" opacity=".35"/></g>'
    for i, (name, size) in enumerate(top):
        y = 112 + i * 36
        share = size / total * 100
        body += f'<circle cx="31" cy="{y - 6}" r="7" fill="{C[i]}"/>' + text(50, y, name, 18, weight=600)
        body += text(396, y, "<0.1%" if share < .1 else f"{share:.1f}%", 17, T["muted"], anchor="end")
    return 420, height + 14, body, "Language distribution"


def activity(d):
    body = card(420, 270) + text(24, 40, "Monthly contributions", 21, font="T", weight=700)
    data = d.get("months") or []
    if not data:
        body += text(210, 150, "Run the workflow to load data", 16, T["muted"], anchor="middle")
    else:
        peak = max(1, max(v for _, v in data))
        step = 384 / len(data)
        names = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
        for i, (month, value) in enumerate(data):
            x = 18 + i * step
            height = max(4, 140 * value / peak)
            number = int(month[5:7])
            mid = f"{x + step / 2:.1f}"
            body += rect(f"{x + 4:.1f}", f"{230 - height:.1f}", f"{step - 8:.1f}", f"{height:.1f}",
                         C[number % 6] if value else T["line"], 3, extra=f'class="wave" {delay(i * .1)}')
            body += text(mid, f"{222 - height:.1f}", value, 15, T["text"] if value else T["muted"],
                         600, anchor="middle")
            body += text(mid, 252, names[number - 1], 13, T["muted"], anchor="middle")
    label = ", ".join(f"{m}: {v}" for m, v in data)
    return 420, 270, body, "Monthly contributions. " + label


LEVELS = {"NONE": "#22232f", "FIRST_QUARTILE": "#0e4429", "SECOND_QUARTILE": "#006d32",
          "THIRD_QUARTILE": "#26a641", "FOURTH_QUARTILE": "#39d353"}


def heatmap(d):
    """The contribution calendar in two half-year rows, so the squares stay readable on phones."""
    weeks = d.get("calendar") or []
    body = card(420, 344)
    title = f'{d["total"]} contributions in the last year' if weeks else "Contribution calendar"
    body += text(24, 40, title, 20, font="T", weight=700)
    if not weeks:
        body += text(210, 180, "Run the workflow to load data", 16, T["muted"], anchor="middle")
    names = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
    half = (len(weeks) + 1) // 2
    last, last_at = None, (-1, -99)
    if len(weeks) > 2 and weeks[0][-1][0][5:7] != weeks[2][-1][0][5:7]:
        last = int(weeks[0][-1][0][5:7])  # skip a partial first month so the next one gets its label
    for i, week in enumerate(weeks):
        row, col = divmod(i, half)
        x, top = 24 + col * 13.8, 80 + row * 124
        month = int(week[-1][0][5:7])
        if month != last and (row != last_at[0] or x - last_at[1] > 30) and x < 372:
            body += text(f"{x:.1f}", top - 8, names[month - 1], 13, T["muted"])
            last_at = (row, x)
        last = month
        for date, level in week:
            weekday = (dt.date.fromisoformat(date).weekday() + 1) % 7  # Sunday first
            body += rect(f"{x:.1f}", f"{top + weekday * 13.8:.1f}", 11, 11, LEVELS[level], 3)
    body += text(264, 327, "Less", 13, T["muted"], anchor="end")
    for i, color in enumerate(LEVELS.values()):
        body += rect(272 + i * 18, 316, 13, 13, color, 3)
    body += text(366, 327, "More", 13, T["muted"])
    return 420, 344, body, title


def activity_overview(d):
    body = card(420, 420) + text(24, 40, "Activity overview", 21, font="T", weight=700)
    kinds, repos = d.get("kinds"), d.get("contributed") or []
    if not kinds:
        body += text(210, 220, "Run the workflow to load data", 16, T["muted"], anchor="middle")
        return 420, 420, body, "Activity overview"
    body += text(24, 72, "Contributed to", 16, T["muted"])
    for i, name in enumerate(repos[:3]):
        short = name if len(name) <= 40 else name[:39] + "…"
        body += text(24, 98 + i * 25, short, 17, T["accent"], 600)
    rest = len(repos) - 3
    if rest > 0:
        body += text(24, 173, f"and {rest} other public {'repository' if rest == 1 else 'repositories'}",
                     15, T["muted"])
    total = sum(kinds.values()) or 1
    cx, cy, r = 210, 300, 72
    green = LEVELS["FOURTH_QUARTILE"]
    body += (f'<path d="M{cx - r} {cy}H{cx + r}M{cx} {cy - r}V{cy + r}" stroke="{green}" '
             'stroke-width="3" stroke-linecap="round"/>')
    axes = (("Commits", -1, 0, cx - r - 12, cy - 4, "end"), ("Issues", 1, 0, cx + r + 12, cy - 4, "start"),
            ("Code review", 0, -1, cx, cy - r - 28, "middle"), ("Pull requests", 0, 1, cx, cy + r + 22, "middle"))
    points = []
    for name, dx, dy, tx, ty, anchor in axes:
        share = kinds[name] / total
        points.append((dx, dy, cx + dx * r * share, cy + dy * r * share))
        body += text(tx, ty, name, 14, T["muted"], anchor=anchor)
        body += text(tx, ty + 18, f"{share * 100:.0f}%", 15, weight=600, anchor=anchor)
    order = [points[i] for i in (0, 2, 1, 3)]  # left, top, right, bottom
    shape = " ".join(f"{x:.1f},{y:.1f}" for _, _, x, y in order)
    body += f'<polygon points="{shape}" fill="{green}" fill-opacity=".35" stroke="{green}" stroke-width="6" stroke-linejoin="round"/>'
    for _, _, x, y in order:
        body += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="#fff" stroke="{green}" stroke-width="2"/>'
    return 420, 420, body, "Activity overview: " + ", ".join(f"{k} {v}" for k, v in kinds.items())


def norm(name):
    return re.sub(r"[^a-z0-9]", "", name.lower())


def wrap(s, limit=36):
    lines = [""]
    for word in s.split():
        if len(lines[-1]) + len(word) + 1 > limit and lines[-1]:
            lines.append("")
        lines[-1] = f"{lines[-1]} {word}".strip()
    if len(lines) > 2:
        lines = [lines[0], lines[1][:limit - 1] + "…"]
    return [l if len(l) <= limit else l[:limit - 1] + "…" for l in (lines + [""])[:2]]


def all_projects(d):
    """Hand-written cards first, then one card for every other public repository."""
    links = dict(LINKS)
    claimed = set()
    for r in d.get("repo_list", []):
        n = norm(r["name"])
        if "rainbowindent" in n or ("rainbow" in n and "indent" in n):
            links["rainbow-indent"] = r["html_url"]
            claimed.add(r["name"])
        for slug, url in links.items():
            home = (r.get("homepage") or "").rstrip("/")
            if n == norm(slug) or url.lower() == r["html_url"].lower() or (home and home == url):
                claimed.add(r["name"])
    items = [(p, links[p[0]]) for p in PROJECTS]
    for r in sorted(d.get("repo_list", []), key=lambda r: r["created_at"]):
        if r["name"] in claimed or r["name"] in HIDDEN or r["archived"]:
            continue
        title = r["name"].replace("-", " ").replace("_", " ")
        title = title if len(title) <= 24 else title[:23] + "…"
        line1, line2 = wrap(r["description"] or "Public repository on GitHub.")
        tags = ([r["language"]] if r["language"] else []) + (r["topics"] or [])
        tags = [t[:14] for t in tags[:2]]
        items.append((("repo-" + r["name"].lower(), title, line1, line2, tags), r["html_url"]))
    return items


def update_readme(items):
    path = ROOT / "README.md"
    cards = "\n".join(f'  <a href="{escape(url)}"><img src="assets/card-{p[0]}.svg" width="420" '
                      f'alt="{escape(p[1])}"></a>' for p, url in items)
    block = f'<!-- projects:start -->\n<p align="center">\n{cards}\n</p>\n<!-- projects:end -->'
    readme, found = re.subn(r"<!-- projects:start -->.*?<!-- projects:end -->", lambda _: block,
                            path.read_text(encoding="utf-8"), flags=re.S)
    if not found:
        raise SystemExit("README.md has no projects markers")
    path.write_text(readme, encoding="utf-8")


def render(d):
    (OUT / "data.json").write_text(json.dumps(d), encoding="utf-8")
    images = {
        "hero": hero_narrow(), "hero-wide": hero_wide(),
        "title-projects": heading("My", "Projects", 0), "title-stack": heading("Tech", "Stack", 3),
        "title-stats": heading("GitHub", "Statistics", 2),
        "stack": stack(d), "overview": overview(d), "languages": languages(d), "activity": activity(d),
        "heatmap": heatmap(d), "activity-overview": activity_overview(d),
    }
    items = all_projects(d)
    for old in OUT.glob("card-repo-*.svg"):
        old.unlink()  # drops cards of deleted or now-private repos
    images.update({f"card-{p[0]}": project(p, i) for i, (p, _) in enumerate(items)})
    update_readme(items)
    images.update({f"btn-{b[0]}": button(i, *b) for i, b in enumerate(BUTTONS)})
    css = fonts()
    for name, (w, h, body, label) in images.items():
        save(name, w, h, body, label, css)


if __name__ == "__main__":
    render(fetch())
