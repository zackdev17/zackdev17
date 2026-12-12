"""Generates the profile SVGs (dark and light) from GitHub data. Standard library only."""
import base64
import datetime as dt
import json
import math
import os
import urllib.request
from html import escape
from pathlib import Path

USER = os.environ.get("GH_USER", "zackdev17")
OUT = Path(__file__).resolve().parent.parent / "assets"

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
]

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
        totalContributions weeks{contributionDays{contributionCount date}}}}}}"""
    res = api("https://api.github.com/graphql",
              json.dumps({"query": query, "variables": {"u": USER}}).encode())
    cal = res["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = [(w["contributionDays"][0]["date"],
              sum(d["contributionCount"] for d in w["contributionDays"]))
             for w in cal["weeks"]]
    return {"repos": len(repos), "stars": sum(r["stargazers_count"] for r in repos),
            "langs": langs, "projects": projects,
            "total": cal["totalContributions"], "weeks": weeks}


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


def stack(d):
    icons = json.loads(ICON_FILE.read_text(encoding="utf-8"))
    items = stack_items(d)
    body = ""
    rows = math.ceil(len(items) / 3)
    for i, name in enumerate(items):
        row = i // 3
        in_row = len(items) - row * 3 if row == rows - 1 else 3
        x = i % 3 * 142 + (3 - in_row) * 71  # centre the last row
        y = row * 126
        body += rect(x + 2, y + 2, 132, 116, T["card"], 18, T["line"], 'stroke-width="2"')
        body += f'<g class="float" {delay((i % 3) * .3 + row * .2)}>'
        keys = ["HTML", "CSS"] if name == "HTML & CSS" else [name]
        if name == "REST API":
            body += f'<path transform="translate({x + 47} {y + 22}) scale(1.75)" d="{API_PATH}" fill="{C[2]}"/>'
        elif keys[0] in icons:
            size = 36 if len(keys) > 1 else 46
            for n, key in enumerate(keys):
                left = x + 68 - (size * len(keys) + 4 * (len(keys) - 1)) / 2 + n * (size + 4)
                body += (f'<path transform="translate({left} {y + 42 - size / 2}) scale({size / 24})" '
                         f'd="{icons[key]["path"]}" fill="{readable(icons[key]["hex"])}"/>')
        else:
            body += text(x + 68, y + 54, name[:2], 34, C[i % 6], 700, "T", "middle")
        label = name if len(name) <= 13 else name[:12] + "…"
        body += "</g>" + text(x + 68, y + 96, label, 16, weight=600, anchor="middle")
    height = rows * 126 - 6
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
    body = card(420, 250) + text(24, 40, "Weekly contributions", 21, font="T", weight=700)
    weeks = d["weeks"]
    if not weeks:
        for i in range(12):
            body += rect(32 + i * 30, 120, 22, 80, T["line"], 5, extra=f'class="wave" {delay(i * .15)}')
        body += text(210, 232, "Run the workflow to load data", 16, T["muted"], anchor="middle")
    else:
        peak = max(1, max(v for _, v in weeks))
        step = 372 / len(weeks)
        names = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
        last, last_x = None, -99
        for i, (date, value) in enumerate(weeks):
            x = 24 + i * step
            height = max(4, 140 * value / peak)
            month = dt.date.fromisoformat(date).month
            body += rect(f"{x:.1f}", f"{210 - height:.1f}", f"{step - 2:.1f}", f"{height:.1f}",
                         C[month % 6] if value else T["line"], 2, extra=f'class="wave" {delay(i * .05)}')
            if month != last and x - last_x > 55:
                body += text(f"{x:.1f}", 234, names[month - 1], 14, T["muted"])
                last_x = x
            last = month
    return 420, 250, body, "Weekly contributions"


def render(d):
    (OUT / "data.json").write_text(json.dumps(d), encoding="utf-8")
    images = {
        "hero": hero_narrow(), "hero-wide": hero_wide(),
        "title-projects": heading("My", "Projects", 0), "title-stack": heading("Tech", "Stack", 3),
        "title-stats": heading("GitHub", "Statistics", 2),
        "stack": stack(d), "overview": overview(d), "languages": languages(d), "activity": activity(d),
    }
    images.update({f"card-{p[0]}": project(p, i) for i, p in enumerate(PROJECTS)})
    images.update({f"btn-{b[0]}": button(i, *b) for i, b in enumerate(BUTTONS)})
    css = fonts()
    for name, (w, h, body, label) in images.items():
        save(name, w, h, body, label, css)


if __name__ == "__main__":
    render(fetch())
