import json, os, re, time, datetime as dt, urllib.request
from html import escape

# ====== GANTI BAGIAN INI ======
USER = "MuhammadAlfaizan"
BIRTHDAY = dt.date(2000, 1, 1)
PHOTO = "foto.jpg"
INFO = [
    ("OS", "Windows 11, Linux"),
    ("Uptime", None),  # otomatis dari BIRTHDAY
    ("Host", "Palu, Indonesia"),
    ("System Engineer", "Software Developer"),
    ("IDE", "VS Code"),
    ("Languages.Code", "Python, JavaScript, SQL"),
    ("Languages.Real", "Indonesia, English"),
    ("Hobbies", "Ngoding, Belajar"),
    ("- Contact", ""),
    ("Email", "mohalfaizan12@gmail.com"),
    ("LinkedIn", ""),
    ("Discord", "Molszer"),
]
# ==============================

W = 58  # lebar kolom info (karakter)
TOKEN = os.getenv("GH_TOKEN")

def api(url, body=None):
    req = urllib.request.Request(url, json.dumps(body).encode() if body else None,
                                 {"Authorization": f"bearer {TOKEN}"})
    for _ in range(6):
        with urllib.request.urlopen(req) as r:
            if r.status != 202:  # 202 = GitHub masih menghitung
                text = r.read()
                return json.loads(text) if text else []
        time.sleep(5)
    return None

def gql(query, **v):
    res = api("https://api.github.com/graphql", {"query": query, "variables": v})
    if "errors" in res:
        raise RuntimeError(res["errors"])
    return res["data"]["user"]

def stats():
    if not TOKEN:
        return [("Repos", "-"), ("Stars", "-"), ("Commits", "-"), ("Followers", "-"), ("Lines of Code", "-")]
    u = gql("""query($l:String!){user(login:$l){followers{totalCount}
      contributionsCollection{contributionYears}}}""", l=USER)
    repos, cursor = [], None
    while True:
        page = gql("""query($l:String!,$c:String){user(login:$l){
          repositories(first:100,after:$c,ownerAffiliations:OWNER){
          pageInfo{hasNextPage endCursor}
          nodes{nameWithOwner stargazerCount isFork}}}}""", l=USER, c=cursor)["repositories"]
        repos += page["nodes"]
        if not page["pageInfo"]["hasNextPage"]:
            break
        cursor = page["pageInfo"]["endCursor"]
    commits = 0
    for y in u["contributionsCollection"]["contributionYears"]:
        commits += gql("""query($l:String!,$f:DateTime!,$t:DateTime!){user(login:$l){
          contributionsCollection(from:$f,to:$t){totalCommitContributions}}}""",
          l=USER, f=f"{y}-01-01T00:00:00Z", t=f"{y}-12-31T23:59:59Z"
          )["contributionsCollection"]["totalCommitContributions"]
    add = rem = 0
    for r in repos:
        if r["isFork"]:
            continue
        for c in api(f"https://api.github.com/repos/{r['nameWithOwner']}/stats/contributors") or []:
            if c["author"] and c["author"]["login"].lower() == USER.lower():
                add += sum(w["a"] for w in c["weeks"])
                rem += sum(w["d"] for w in c["weeks"])
    return [("Repos", f"{len(repos):,}"),
            ("Stars", f"{sum(r['stargazerCount'] for r in repos):,}"),
            ("Commits", f"{commits:,}"),
            ("Followers", f"{u['followers']['totalCount']:,}"),
            ("Lines of Code", f"{add-rem:,} ({add:,}++, {rem:,}--)")]

def uptime():
    today = dt.date.today()
    months = (today.year - BIRTHDAY.year) * 12 + today.month - BIRTHDAY.month - (today.day < BIRTHDAY.day)
    y, m = divmod(BIRTHDAY.month - 1 + months, 12)
    anchor = dt.date(BIRTHDAY.year + y, m + 1, min(BIRTHDAY.day, 28))
    return f"{months//12} years, {months%12} months, {(today-anchor).days} days"

def ascii_art(dark, box_w, box_h, cw=5.0, lh=9.5):
    from PIL import Image, ImageOps
    img = ImageOps.exif_transpose(Image.open(PHOTO)).convert("L")
    scale = min(box_w / img.width, box_h / img.height)  # proporsi asli, tanpa gepeng
    cols, rows = max(1, int(img.width * scale / cw)), max(1, int(img.height * scale / lh))
    img = ImageOps.autocontrast(img).resize((cols, rows))
    ramp = " .:-=+*#%@"
    if not dark:
        ramp = ramp[::-1]
    px = img.load()
    return ["".join(ramp[px[x, y] * (len(ramp)-1) // 255] for x in range(cols)) for y in range(rows)]

def render(dark, data):
    bg, fg, key, val, dim = (("#161b22", "#c9d1d9", "#d2a8ff", "#a5d6ff", "#6e7681") if dark
                             else ("#f6f8fa", "#24292f", "#8250df", "#0a3069", "#6e7781"))
    def title(t):
        return f'<tspan fill="{fg}">{escape(t)} {"─" * (W - len(t) - 1)}</tspan>'
    def row(k, v):
        dots = "." * max(2, W - len(k) - len(v) - 5)
        return (f'<tspan fill="{dim}">. </tspan><tspan fill="{key}">{escape(k)}</tspan>'
                f'<tspan fill="{dim}">: {dots} </tspan><tspan fill="{val}">{escape(v)}</tspan>')
    lines = [title(f"{USER}@github")]
    for k, v in INFO:
        if k.startswith("- "):
            lines.append(title(k))
        elif v != "":  # baris kosong disembunyikan
            lines.append(row(k, uptime() if v is None else v))
    lines.append(title("- GitHub Stats"))
    lines += [row(k, v) for k, v in data]

    pad, step = 24, 19
    box_w, box_h = 370, (len(lines) - 1) * step + 14  # setinggi blok teks
    h = box_h + pad * 2
    out = [f'<text x="420" y="{pad+12+i*step}" textLength="{len(re.sub("<[^>]+>", "", l))*7.7:.0f}" '
           f'fill="{fg}" xml:space="preserve">{l}</text>' for i, l in enumerate(lines)]
    art = ascii_art(dark, box_w, box_h)
    x = pad + (box_w - len(art[0]) * 5) / 2
    top = pad + (box_h - len(art) * 9.5) / 2
    out += [f'<text x="{x:.0f}" y="{top+8+i*9.5:.1f}" font-size="9" textLength="{len(l)*5}" '
            f'lengthAdjust="spacingAndGlyphs" fill="{fg}" xml:space="preserve">{escape(l)}</text>'
            for i, l in enumerate(art)]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="920" height="{h}" '
            f'viewBox="0 0 920 {h}" font-family="Consolas,Menlo,monospace" font-size="14">'
            f'<rect width="100%" height="100%" rx="10" fill="{bg}"/>{"".join(out)}</svg>')

data = stats()
for name, dark in (("dark", True), ("light", False)):
    with open(f"{name}.svg", "w", encoding="utf-8") as f:
        f.write(render(dark, data))
