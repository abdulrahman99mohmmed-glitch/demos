#!/usr/bin/env python3
"""
ResilientPixel Machine (100% free)   -   run:  python machine.py

1. FIND    OpenStreetMap (free, no key): businesses with a phone and NO website
2. BUILD   a custom Arabic one-page site per business (local template, no AI cost)
3. DEPLOY  git push to your free GitHub Pages repo
4. OUTBOX  outbox.html: a phone-friendly list, one tap per WhatsApp message
Replies arrive in your own WhatsApp. No servers, no pip installs.
"""
import os, re, sys, json, html, time, random, subprocess
import urllib.request, urllib.parse, urllib.error
from string import Template

# Windows console: never crash on non-ASCII output
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# ================= EDIT THESE =================
REPO_DIR = "demos"                                  # your cloned GitHub Pages repo folder
BASE_URL = BASE_URL = "https://abdulrahman99mohmmed-glitch.github.io/demos"  # YOURNAME = your GitHub username
STUDIO = "ResilientPixel"
MY_NAME = "بيدو"
OFFER = "الموقع جاهز ومجاني للمعاينة"
CITIES = {  # south, west, north, east
    "Cairo": (29.90, 31.15, 30.17, 31.58),
    "Alexandria": (31.10, 29.80, 31.32, 30.10),
    "Tanta": (30.76, 30.95, 30.83, 31.03),
}
WANT = ["auto", "salon", "clinic", "print"]
MAX_NEW = 40                                       # new leads per run
# ==============================================

# --- Overpass reliability settings ---
MAX_TRIES = 6       # attempts per query (rotates through MIRRORS)
MAX_SPLIT_DEPTH = 2    # if a query keeps failing, split the area into 4 and retry (up to 4^2 = 16 tiles)
QUERY_TIMEOUT = 60     # server-side query timeout (seconds)
PAUSE = 4           # polite pause between queries (seconds)

CATS = {
    "auto": ['"shop"="car_repair"', '"amenity"="car_repair"'],
    "salon": ['"shop"="hairdresser"', '"shop"="beauty"'],
    "clinic": ['"amenity"="clinic"', '"amenity"="doctors"', '"amenity"="dentist"'],
    "print": ['"shop"="copyshop"', '"craft"="printer"'],
}
INFO = {  # color, tagline, services
    "auto": ("#dc2626", "صيانة وإصلاح سيارتك في مكان واحد",
             ["فحص كمبيوتر", "صيانة دورية", "فرامل وعفشة", "كهرباء السيارة"]),
    "salon": ("#db2777", "جمالك يبدأ من هنا",
              ["قص وتصفيف", "صبغة وعناية بالشعر", "مكياج", "عناية بالبشرة"]),
    "clinic": ("#0d9488", "رعايتك الصحية قريبة منك",
               ["كشف واستشارة", "متابعة الحالات", "حجز موعد بالتليفون", "حجز موعد بالواتساب"]),
    "print": ("#2563eb", "طباعة بجودة وسرعة",
              ["طباعة ونسخ", "تصوير مستندات", "تصميم وبانرات", "كروت وفلايرات"]),
}
MIRRORS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]
LEADS_FILE = "leads.json"

SITE = Template("""<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>$name</title>
<link href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;700;900&display=swap" rel="stylesheet">
<style>
:root{--c:$color;--bg:#0f1115;--t:#f4f4f5;--m:#a1a1aa;--card:#181b21}
@media (prefers-color-scheme:light){:root{--bg:#fafafa;--t:#18181b;--m:#52525b;--card:#fff}}
*{box-sizing:border-box;margin:0}
body{font-family:Cairo,system-ui,sans-serif;background:var(--bg);color:var(--t);line-height:1.7;padding-bottom:84px}
.hero{padding:72px 20px 56px;text-align:center;background:linear-gradient(160deg,var(--c),#000 140%);color:#fff}
.hero small{opacity:.85;letter-spacing:.08em}
.hero h1{font-size:clamp(30px,8vw,56px);font-weight:900;line-height:1.2;margin:10px 0}
.hero p{max-width:520px;margin:0 auto 24px;opacity:.92}
.btn{display:inline-block;padding:13px 26px;border-radius:999px;font-weight:700;text-decoration:none;background:#fff;color:#111}
section{max-width:860px;margin:auto;padding:44px 20px}
h2{font-size:26px;margin-bottom:18px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:14px}
.card{background:var(--card);border-radius:16px;padding:20px;border:1px solid #8883;font-weight:700}
.card span{display:block;color:var(--c);font-size:22px}
.bar{position:fixed;inset:auto 0 0 0;display:flex;gap:10px;padding:12px;background:var(--bg);border-top:1px solid #8883}
.bar a{flex:1;text-align:center;padding:14px;border-radius:12px;font-weight:700;text-decoration:none;color:#fff}
footer{text-align:center;color:var(--m);font-size:13px;padding:20px}
</style></head><body>
<div class="hero"><small>$city</small><h1>$name</h1><p>$tagline</p><a class="btn" href="tel:$phone">اتصل بنا</a></div>
<section><h2>خدماتنا</h2><div class="grid">$services</div></section>
<section><h2>ليه تختارنا</h2><div class="grid">
<div class="card"><span>01</span>تواصل مباشر وسريع</div>
<div class="card"><span>02</span>سهولة الحجز والاستفسار</div>
<div class="card"><span>03</span>موقع قريب منك</div></div></section>
<section><h2>موقعنا</h2><p style="color:var(--m);margin-bottom:14px">$addr</p>
<a class="btn" style="background:var(--c);color:#fff" href="$map">افتح على الخريطة</a></section>
<footer>نسخة تجريبية من $studio</footer>
<div class="bar"><a style="background:var(--c)" href="tel:$phone">اتصال</a>
<a style="background:#25D366" href="$wa">واتساب</a></div></body></html>""")


def norm(raw):
    for part in re.split(r"[;,/]", raw):
        d = re.sub(r"\D", "", part)
        if d.startswith("0020"):
            d = d[2:]
        if d.startswith("20") and len(d) == 12 and d[2] == "1":
            return "+" + d
        if d.startswith("01") and len(d) == 11:
            return "+20" + d[1:]
    return None


def overpass(q):
    """POST a query. Retries on 429/5xx/timeouts/bad JSON/server-side runtime errors,
    rotating mirrors with exponential backoff. Returns dict, or None if all attempts failed."""
    body = urllib.parse.urlencode({"data": q}).encode()
    for attempt in range(MAX_TRIES):
        url = MIRRORS[attempt % len(MIRRORS)]
        host = urllib.parse.urlparse(url).netloc
        wait = min(60, 5 * 2 ** attempt) + random.uniform(0, 3)
        try:
            req = urllib.request.Request(url, data=body, headers={
                "User-Agent": "ResilientPixelMachine/1.1 (contact: github.com)",
                "Accept": "application/json",
                "Content-Type": "application/x-www-form-urlencoded; charset=utf-8"})
            with urllib.request.urlopen(req, timeout=QUERY_TIMEOUT + 60) as r:
                raw = r.read().decode("utf-8", "replace")
            data = json.loads(raw)          # HTML error pages with HTTP 200 land in the except below
            remark = str(data.get("remark", ""))
            if not data.get("elements") and "error" in remark.lower():
                raise RuntimeError("server remark: " + remark[:120])
            return data
        except urllib.error.HTTPError as e:
            if e.code == 400:               # bad query: retrying is pointless
                print(f"  {host}: HTTP 400 (bad query), skipping")
                return None
            try:
                ra = int(e.headers.get("Retry-After", ""))
                wait = max(wait, min(ra, 90))
            except Exception:
                pass
            err = f"HTTP {e.code} {e.reason}"
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
            err = f"network: {e}"
        except (json.JSONDecodeError, RuntimeError, ValueError) as e:
            err = f"bad response: {e}"
        if attempt < MAX_TRIES - 1:
            print(f"  {host}: {err} -> retry {attempt + 1}/{MAX_TRIES - 1} in {wait:.0f}s")
            time.sleep(wait)
        else:
            print(f"  {host}: {err} -> giving up on this query")
    return None


def fetch(bb, cat, depth=0):
    """Query one bbox+category. On total failure, split bbox into 4 smaller tiles and retry."""
    b = ",".join(f"{x:.5f}" for x in bb)
    parts = "".join(f'nwr[{t}][{k}][!"website"][!"contact:website"]({b});'
                    for t in CATS[cat] for k in ('"phone"', '"contact:phone"'))
    data = overpass(f'[out:json][timeout:{QUERY_TIMEOUT}];({parts});out center tags;')
    if data is not None:
        return data.get("elements", [])
    if depth >= MAX_SPLIT_DEPTH:
        print(f"  skipped a tile ({cat}) after repeated failures")
        return []
    s, w, n, e = bb
    ms, mw = (s + n) / 2, (w + e) / 2
    print(f"  splitting area into 4 smaller tiles (level {depth + 1})...")
    out = []
    for tile in ((s, w, ms, mw), (s, mw, ms, e), (ms, w, n, mw), (ms, mw, n, e)):
        time.sleep(PAUSE)
        out += fetch(tile, cat, depth + 1)
    return out


def find(leads):
    print("[1/4] finding leads on OpenStreetMap...")
    phones = {l["phone"] for l in leads.values()}
    new = 0
    for city, bb in CITIES.items():
        for cat in WANT:
            if new >= MAX_NEW:
                return new
            print(f" - {city} / {cat}")
            try:
                elements = fetch(bb, cat)
            except Exception as e:          # never let one query kill the run
                print("  unexpected error, skipping:", e)
                elements = []
            for el in elements:
                if new >= MAX_NEW:
                    return new
                try:
                    t = el.get("tags", {})
                    phone = norm(";".join([t.get("phone", ""), t.get("contact:phone", "")]))
                    name = t.get("name:ar") or t.get("name")
                    lid = f'{el["type"][0]}{el["id"]}'
                    if not phone or not name or lid in leads or phone in phones:
                        continue
                    c = el.get("center") or el
                    if c.get("lat") is None or c.get("lon") is None:
                        continue
                    addr = " ".join(x for x in [t.get("addr:street", ""), t.get("addr:suburb", ""), city] if x)
                    leads[lid] = dict(id=lid, name=name, phone=phone, cat=cat, city=city,
                                      lat=c.get("lat"), lon=c.get("lon"), addr=addr, built=False)
                    phones.add(phone)
                    new += 1
                except Exception as e:
                    print("  bad element skipped:", e)
            time.sleep(PAUSE)
    return new


def build(leads):
    print("[2/4] building sites...")
    os.makedirs(REPO_DIR, exist_ok=True)
    n = 0
    for l in leads.values():
        if l["built"]:
            continue
        color, tagline, services = INFO[l["cat"]]
        page = SITE.safe_substitute(
            name=html.escape(l["name"]), city=html.escape(l["city"]), color=color, tagline=tagline,
            services="".join(f'<div class="card">{s}</div>' for s in services),
            phone=l["phone"], wa="https://wa.me/" + l["phone"].lstrip("+"),
            addr=html.escape(l["addr"]), studio=STUDIO,
            map=f'https://www.google.com/maps/search/?api=1&query={l["lat"]},{l["lon"]}')
        os.makedirs(os.path.join(REPO_DIR, l["id"]), exist_ok=True)
        with open(os.path.join(REPO_DIR, l["id"], "index.html"), "w", encoding="utf-8") as f:
            f.write(page)
        l["built"] = True
        n += 1
    return n


def deploy():
    print("[3/4] pushing to GitHub Pages...")
    if not os.path.isdir(os.path.join(REPO_DIR, ".git")):
        print(f"   '{REPO_DIR}' is not a git repo (no .git folder). Clone your GitHub Pages repo there. Skipping push.")
        return

    def g(*a):
        try:
            return subprocess.run(["git", "-C", REPO_DIR, *a], capture_output=True, text=True,
                                  encoding="utf-8", errors="replace")
        except FileNotFoundError:
            print("   git is not installed or not in PATH. Skipping push.")
            return None

    if g("add", ".") is None:
        return
    g("commit", "-m", "new demo sites")
    r = g("push")
    if r is not None:
        print("  ", (r.stdout + r.stderr).strip()[:300] or "pushed")
        if r.returncode != 0:
            print("   push failed; fix the git error above and re-run (nothing is lost, leads are saved).")


def outbox(leads):
    print("[4/4] writing outbox.html...")
    items = []
    for l in leads.values():
        url = f'{BASE_URL}/{l["id"]}/'
        msg = (f'السلام عليكم، معاك {MY_NAME} من {STUDIO} 👋\n'
               f'لقيت {l["name"]} على الخريطة ومفيش ليكم موقع، فعملتلكم نسخة تجريبية:\n{url}\n'
               f'{OFFER}. لو عجبك رد عليا وهظبطه باسمكم ودومين خاص.')
        wa = "https://wa.me/" + l["phone"].lstrip("+") + "?text=" + urllib.parse.quote(msg)
        items.append(f'<div class="c" data-id="{l["id"]}"><b>{html.escape(l["name"])}</b>'
                     f'<small>{l["city"]} · {l["cat"]}</small>'
                     f'<a href="{url}" target="_blank">1. Preview site</a>'
                     f'<a class="send" href="{wa}" target="_blank">2. Send on WhatsApp</a></div>')
    page = ("<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
            "<style>body{font:17px system-ui;max-width:560px;margin:auto;padding:14px;background:#f4f4f5}"
            ".c{background:#fff;border-radius:14px;padding:14px;margin:10px 0;display:grid;gap:8px}"
            "small{color:#666}a{padding:11px;border-radius:10px;background:#e4e4e7;text-align:center;"
            "text-decoration:none;color:#111;font-weight:600}.send{background:#25D366;color:#fff}</style>"
            "<h2>Outbox</h2><p>Wait 1-2 minutes after deploy before sending. Sent ones hide automatically.</p>"
            + "".join(items) +
            "<script>document.querySelectorAll('[data-id]').forEach(function(el){var id=el.dataset.id;"
            "if(localStorage['s'+id])el.style.display='none';"
            "el.querySelector('.send').addEventListener('click',function(){localStorage['s'+id]=1;"
            "setTimeout(function(){el.style.display='none'},400)})})</script>")
    with open("outbox.html", "w", encoding="utf-8") as f:
        f.write(page)


def load_leads():
    if not os.path.exists(LEADS_FILE):
        return {}
    try:
        with open(LEADS_FILE, encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        os.replace(LEADS_FILE, LEADS_FILE + ".broken")
        print(f"leads.json was unreadable ({e}); moved to leads.json.broken, starting fresh")
        return {}


def save_leads(leads):
    tmp = LEADS_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(leads, f, ensure_ascii=False, indent=1)
    os.replace(tmp, LEADS_FILE)             # atomic: no half-written file if interrupted


if __name__ == "__main__":
    leads = load_leads()
    try:
        try:
            print(f"found {find(leads)} new leads")
        except Exception as e:              # still build/deploy what we already have
            print("find stage failed:", e)
        try:
            print(f"built {build(leads)} sites")
        except Exception as e:
            print("build stage failed:", e)
    finally:
        save_leads(leads)                   # runs even on Ctrl+C
    try:
        deploy()
    except Exception as e:
        print("deploy stage failed:", e)
    outbox(leads)
    print("DONE. Open outbox.html on your phone or PC, wait ~2 min for the sites to go live, then tap through.")
