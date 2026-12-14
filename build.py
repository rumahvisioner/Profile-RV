#!/usr/bin/env python3
"""Rumah Visioner static site builder.

Run:  python build.py         -> writes the full site into dist/
Content you edit:
  content/config.json         contact, donation account/QRIS, Google Sheets URL, analytics token, impact numbers
  content/posts/*.en.md       blog posts in English  (same file name with .id.md = Indonesian version)
GitHub Actions runs this automatically on every push (see .github/workflows/deploy.yml).
"""
import html, json, os, re, shutil
from datetime import date

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "dist")
CFG = json.load(open(os.path.join(ROOT, "content", "config.json"), encoding="utf-8"))
# Until launch, every copy of the new site (GitHub Pages, AI Studio) carries noindex so it does not compete
# with the official WordPress site on rumahvisioner.org. At launch set "launched": true in config.json.
LAUNCHED = bool(CFG.get("launched", False))
SITE = (CFG.get("launch_url") if LAUNCHED and CFG.get("launch_url") else CFG["site_url"]).rstrip("/")
NOINDEX = "" if LAUNCHED else '<meta name="robots" content="noindex, nofollow">\n'
LANGS = ["en", "id"]
E = lambda s: html.escape(str(s), quote=True)

# ------------------------------------------------------------------ paths
PAGES = {  # key: (file, EN nav label, ID nav label)
    "home": ("index.html", "Home", "Beranda"),
    "who": ("who-we-are.html", "Who We Are", "Tentang Kami"),
    "programs": ("our-programs.html", "Our Programs", "Program"),
    "impact": ("our-social-impact.html", "Our Social Impact", "Dampak"),
    "collab": ("collaborations.html", "Collaborations", "Kolaborasi"),
    "involved": ("get-involved.html", "Get Involved", "Ikut Terlibat"),
    "blog": ("blog.html", "Blog", "Blog"),
    "contact": ("contact-us.html", "Contact Us", "Kontak"),
    "kakak": ("kakak-visioner.html", "Kakak Visioner", "Kakak Visioner"),
    "protect": ("child-protection.html", "Child Protection", "Perlindungan Anak"),
    "campaign": ("our-campaign.html", "Our Campaign", "Campaign"),
    "transparency": ("transparency.html", "Transparency", "Transparansi"),
}
NAV = ["home", "who", "programs", "impact", "campaign", "collab", "involved", "blog", "contact"]  # footer order
NAV_GROUPS = [["who", "programs", "impact", "transparency"], ["campaign", "collab", "involved"]]


def out_path(lang, rel):
    return rel if lang == "en" else "id/" + rel


def rel(src, dst):
    """Relative URL from output file src to output file dst."""
    r = os.path.relpath(dst, os.path.dirname(src) or ".")
    return r.replace(os.sep, "/")


# ------------------------------------------------------------------ posts
CATS = {"story": ("Beneficiary Story", "Cerita Anak", "ca"), "news": ("News", "Kabar Kegiatan", ""), "insight": ("Insight", "Wawasan", "wa")}
MONTHS_ID = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober", "November", "Desember"]
MONTHS_EN = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]


def fmt_date(s, lang):
    try:
        y, m, d = map(int, s.split("-"))
        return f"{d} {(MONTHS_EN if lang == 'en' else MONTHS_ID)[m - 1]} {y}"
    except Exception:
        return E(s)


def inline(s):
    s = E(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2">\1</a>', s)
    return s


def md(body):
    out = []
    for block in re.split(r"\n\s*\n", body.strip()):
        b = block.strip()
        if b.startswith("## "):
            out.append(f"<h2>{inline(b[3:])}</h2>")
        elif b.startswith("> "):
            out.append(f"<blockquote>{inline(' '.join(l.lstrip('> ').strip() for l in b.splitlines()))}</blockquote>")
        else:
            out.append(f"<p>{inline(' '.join(l.strip() for l in b.splitlines()))}</p>")
    return "\n".join(out)


def load_posts():
    posts = {"en": [], "id": []}
    d = os.path.join(ROOT, "content", "posts")
    for f in sorted(os.listdir(d)):
        m = re.match(r"(.+)\.(en|id)\.md$", f)
        if not m:
            continue
        slug, lang = m.groups()
        raw = open(os.path.join(d, f), encoding="utf-8").read()
        fm, body = re.match(r"---\s*\n(.*?)\n---\s*\n(.*)", raw, re.S).groups()
        meta = {}
        for line in fm.splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip()
        meta.update(slug=slug, lang=lang, body=body, cat=meta.get("category", "news"))
        posts[lang].append(meta)
    for lang in posts:
        posts[lang].sort(key=lambda p: (p.get("date", ""), p["slug"]), reverse=True)
    return posts


POSTS = load_posts()


def post_out(lang, slug):
    return out_path(lang, f"blog/{slug}.html")


def card(p, lang, src):
    en, idn, cls = CATS.get(p["cat"], CATS["news"])
    img = f'<img src="{rel(src, "assets/img/" + p["image"])}" alt="" loading="lazy" style="object-position:{E(p.get("focus", "center 30%"))}">' if p.get("image") else ""
    text = (p["title"] + " " + p.get("excerpt", "") + " " + p["body"]).lower()
    return (f'<a class="post" href="{rel(src, post_out(lang, p["slug"]))}" data-cat="{E(p["cat"])}" data-text="{E(text)}">'
            f'<div class="th">{img}</div><div class="bd"><span class="kat {cls}">{E(en if lang == "en" else idn)}</span>'
            f'<h3>{E(p["title"])}</h3><p>{E(p.get("excerpt", ""))}</p><span class="date">{fmt_date(p.get("date", ""), lang)}</span></div></a>')


# ------------------------------------------------------------------ shared bits
WA_SVG = '<svg viewBox="0 0 24 24" fill="#fff" aria-hidden="true"><path d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2zm0 18.2c-1.5 0-3-.4-4.3-1.2l-.3-.2-3 .8.8-2.9-.2-.3A8.2 8.2 0 1 1 12 20.2zm4.5-6.1c-.2-.1-1.5-.7-1.7-.8-.2-.1-.4-.1-.6.1l-.8 1c-.1.2-.3.2-.5.1a6.7 6.7 0 0 1-3.3-2.9c-.3-.4.2-.4.7-1.4.1-.2 0-.3 0-.4l-.8-1.8c-.2-.5-.4-.4-.6-.4h-.5c-.2 0-.4.1-.6.3-.2.2-.8.8-.8 2s.8 2.3.9 2.5c.1.2 1.6 2.5 4 3.5 1.5.6 2.1.7 2.8.6.5-.1 1.5-.6 1.7-1.2.2-.6.2-1.1.1-1.2l-.5-.3z"/></svg>'


def wa(msg):
    from urllib.parse import quote
    return f"https://wa.me/{CFG['whatsapp']}?text={quote(msg)}"


def header(lang, key, src, alt_src):
    L = lambda en, idn: en if lang == "en" else idn
    cur_k = "blog" if key == "post" else ("involved" if key == "kakak" else key)
    lk = lambda k: f'<a href="{rel(src, out_path(lang, PAGES[k][0]))}"{" aria-current=page" if k == cur_k else ""}>{PAGES[k][1 if lang == "en" else 2]}</a>'
    car = '<svg class="car" viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.2" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>'
    def grp(i, label, keys):
        on = " on" if cur_k in keys else ""
        return (f'<div class="dd{on}"><button type="button" class="ddb" aria-expanded="false" aria-controls="dd{i}">{label}{car}</button>'
                f'<div class="ddm" id="dd{i}">{"".join(lk(k) for k in keys)}</div></div>')
    links = (grp(1, L("About", "Tentang"), NAV_GROUPS[0]) + grp(2, L("Get Involved", "Terlibat"), NAV_GROUPS[1])
             + lk("blog") + lk("contact"))
    other = "id" if lang == "en" else "en"
    # current language shown as plain text, the other one as a link
    cur = "EN" if lang == "en" else "ID"
    oth = "ID" if lang == "en" else "EN"
    globe = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/></svg>'
    here = rel(src, src)
    there = rel(src, alt_src)
    en_href, id_href = (here, there) if lang == "en" else (there, here)
    switch = (f'<div class="langmenu"><button type="button" class="langbtn" id="lang-btn" aria-haspopup="true" aria-expanded="false" aria-controls="lang-list" aria-label="{L("Language: English", "Bahasa: Indonesia")}">{globe}<span>{cur}</span><svg class="car" viewBox="0 0 12 12" aria-hidden="true"><path d="M2 4l4 4 4-4" fill="none" stroke="currentColor" stroke-width="1.8"/></svg></button>'
              f'<ul class="langlist" id="lang-list" hidden>'
              f'<li><a href="{en_href}" hreflang="en" lang="en" data-lang="en"{" aria-current=true" if lang == "en" else ""}>English</a></li>'
              f'<li><a href="{id_href}" hreflang="id" lang="id" data-lang="id"{" aria-current=true" if lang == "id" else ""}>Bahasa Indonesia</a></li></ul></div>')
    return f'''<header class="top"><a class="skip" href="#main">{L("Skip to content", "Langsung ke konten")}</a><div class="wrap">
<a class="brand" href="{rel(src, out_path(lang, "index.html"))}" aria-label="Rumah Visioner"><img src="{rel(src, "assets/img/logo.png")}" alt="Rumah Visioner" width="93" height="46"></a>
<nav class="nav" id="nav" aria-label="{L("Main", "Utama")}">{links}<a class="btn btn-pink btn-sm" href="{rel(src, out_path(lang, "kakak-visioner.html"))}">{L("Be a Kakak Visioner", "Jadi Kakak Visioner")}</a></nav>
{switch}<button class="menu" id="menu-btn" aria-expanded="false" aria-controls="nav">Menu</button></div></header>
<div class="langhint" id="lang-hint" hidden><div class="wrap"><span>{L("Halaman ini juga tersedia dalam Bahasa Indonesia.", "This page is also available in English.")}</span><a href="{there}" data-lang="{other}">{L("Lihat versi Indonesia", "View in English")}</a><button type="button" id="lang-hint-x" aria-label="{L("Close", "Tutup")}">×</button></div></div>'''


def footer(lang, src):
    L = lambda en, idn: en if lang == "en" else idn
    ig = '<svg viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2"><rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r="1" fill="#fff"/></svg>'
    fb = '<svg viewBox="0 0 24 24" fill="#fff"><path d="M14 8h3V4h-3c-2.8 0-4 1.8-4 4.3V10H7v4h3v8h4v-8h3l1-4h-4V8.6c0-.4.3-.6.6-.6z"/></svg>'
    links = "".join(f'<li><a href="{rel(src, out_path(lang, PAGES[k][0]))}">{PAGES[k][1 if lang == "en" else 2]}</a></li>' for k in NAV[1:] + ["kakak", "transparency", "protect"])
    hello = L("Hello Rumah Visioner, I would like to ask about your programs.", "Halo Rumah Visioner, saya ingin bertanya tentang program Rumah Visioner.")
    return f'''<footer class="foot"><div class="wrap">
<div><h3>Rumah Visioner</h3><p>{L("Bogor, West Java, Indonesia", "Bogor, Jawa Barat, Indonesia")}</p></div>
<div><ul style="margin-top:44px">{links}</ul></div>
<div class="ct"><h3>{L("Contact", "Kontak")}</h3>
<p>Email: <a href="mailto:{E(CFG["email"])}">{E(CFG["email"])}</a></p>
<p>WhatsApp: <a href="{E(wa(hello))}">{E(CFG["whatsapp_display"])}</a></p>
<p>Website: <a href="{rel(src, out_path(lang, "index.html"))}">rumahvisioner.org</a></p>
<div class="soc"><a href="{E(CFG["instagram"])}" aria-label="Instagram" style="background:linear-gradient(45deg,#f9a03f,#e1306c,#833ab4)">{ig}</a><a href="{E(CFG["facebook"])}" aria-label="Facebook" style="background:#1877f2">{fb}</a><a href="{E(wa(hello))}" aria-label="WhatsApp" style="background:#25d366">{WA_SVG}</a></div></div>
<p class="copy">© {date.today().year} Rumah Visioner Indonesia. {L("All rights reserved.", "Hak cipta dilindungi.")}</p></div></footer>
<a class="wa-float" href="{E(wa(hello))}" aria-label="{L("Chat on WhatsApp", "Chat lewat WhatsApp")}">{WA_SVG}</a>'''


def page(lang, key, src, alt_src, title, desc, body, og="rv-full-team.jpg", schema=None, lastmod=None):
    L = lambda en, idn: en if lang == "en" else idn
    en_url = SITE + "/" + (src if lang == "en" else alt_src)
    id_url = SITE + "/" + (src if lang == "id" else alt_src)
    clean = lambda u: re.sub(r"index\.html$", "", u)
    cfg = {"lang": lang, "wa": CFG["whatsapp"], "sheets": CFG.get("google_sheets_webapp_url", "")}
    analytics = (f'<script defer src="https://static.cloudflareinsights.com/beacon.min.js" data-cf-beacon=\'{{"token": "{E(CFG["cloudflare_analytics_token"])}"}}\'></script>'
                 if CFG.get("cloudflare_analytics_token") else "")
    html_doc = f'''<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
{NOINDEX}<link rel="canonical" href="{E(clean(SITE + "/" + src))}">
<link rel="alternate" hreflang="en" href="{E(clean(en_url))}">
<link rel="alternate" hreflang="id" href="{E(clean(id_url))}">
<link rel="alternate" hreflang="x-default" href="{E(clean(en_url))}">
<meta property="og:type" content="{"article" if key == "post" else "website"}">
<meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(desc)}">
<meta property="og:image" content="{E(SITE + "/assets/img/" + og)}">
<meta property="og:url" content="{E(clean(SITE + "/" + src))}">
<meta property="og:locale" content="{"en_US" if lang == "en" else "id_ID"}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" type="image/png" sizes="32x32" href="{rel(src, "assets/img/favicon-32.png")}"><link rel="icon" type="image/png" sizes="48x48" href="{rel(src, "assets/img/favicon-48.png")}"><link rel="apple-touch-icon" href="{rel(src, "assets/img/apple-touch-icon.png")}">
<link rel="preload" href="{rel(src, "assets/fonts/inter-latin.woff2")}" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{rel(src, "assets/css/style.css")}">
{analytics}
{('<script type="application/ld+json">' + json.dumps(schema, ensure_ascii=False).replace("</", "<\\/") + '</script>') if schema else ""}
</head>
<body data-page="{key}">
{header(lang, key, src, alt_src)}
<main id="main">
{body}
</main>
{footer(lang, src)}
<script>window.RV_CFG={json.dumps(cfg)}</script>
<script src="{rel(src, "assets/js/main.js")}"></script>
</body>
</html>
'''
    html_doc = nobreak_hyphens(img_srcset(img_dims(webp_srcs(html_doc, src), src), src))
    p = os.path.join(OUT, src)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w", encoding="utf-8").write(html_doc)
    SITEMAP.append((clean(SITE + "/" + src), lastmod))


SITEMAP = []
WEBP = set()  # output-relative paths of images that have a .webp twin
VARIANT_WIDTHS = (480, 800, 1200)
VARIANTS = {}  # original output-relative path -> [(width, webp path), ...] smallest first, full size last


def make_webp():
    """Create a .webp copy of every JPG/PNG photo in dist/assets/img (needs Pillow; skipped if missing)."""
    try:
        from PIL import Image
    except ImportError:
        print("Pillow not installed: skipping WebP conversion (pip install pillow)")
        return
    base = os.path.join(OUT, "assets", "img")
    before = after = 0
    for root, _, files in os.walk(base):
        for f in files:
            if not re.search(r"\.(jpe?g|png)$", f, re.I) or f in ("simbol.png", "logo.png"):
                continue
            src = os.path.join(root, f)
            dst = re.sub(r"\.(jpe?g|png)$", ".webp", src, flags=re.I)
            im = Image.open(src)
            im = im.convert("RGBA") if im.mode in ("RGBA", "LA", "P") else im.convert("RGB")
            im.save(dst, "WEBP", quality=80, method=6)
            if os.path.getsize(dst) >= os.path.getsize(src):  # keep original when WebP is not smaller
                os.remove(dst)
                continue
            before += os.path.getsize(src); after += os.path.getsize(dst)
            key = os.path.relpath(src, OUT).replace(os.sep, "/")
            WEBP.add(key)
            # Smaller copies for phones: the browser picks the one that fits the screen (srcset)
            w, h = im.size
            sizes = []
            for tw in VARIANT_WIDTHS:
                if w > tw * 1.15:
                    v = dst[:-5] + f"-{tw}.webp"
                    im.resize((tw, round(h * tw / w)), Image.LANCZOS).save(v, "WEBP", quality=78, method=6)
                    sizes.append((tw, os.path.relpath(v, OUT).replace(os.sep, "/")))
            if sizes:
                VARIANTS[key] = sizes + [(w, os.path.relpath(dst, OUT).replace(os.sep, "/"))]
    if before:
        print(f"WebP: {len(WEBP)} images, {before // 1024} KB -> {after // 1024} KB ({100 - after * 100 // before}% smaller)")


def webp_srcs(doc, page_src):
    """Point <img src> at the .webp twin when one exists (og:image keeps the JPG for social sites)."""
    def sub(m):
        url = m.group(1)
        target = os.path.normpath(os.path.join(os.path.dirname(page_src), url)).replace(os.sep, "/")
        return f'src="{re.sub(r"[.](jpe?g|png)$", ".webp", url)}"' if target in WEBP else m.group(0)
    return re.sub(r'src="([^"]+[.](?:jpe?g|png))"', sub, doc)

def img_srcset(doc, page_src):
    """Add srcset/sizes to photos that have smaller copies, so phones download a smaller file.
    Full-width photos (banners, slider, article header) carry sizes="100vw" from where they are built;
    everything else is at most half the screen wide on desktop."""
    def sub(m):
        tag = m.group(0)
        url = re.search(r'\ssrc="([^"]+)[.]webp"', tag)
        if not url or "srcset=" in tag:
            return tag
        base = url.group(1)
        target = os.path.normpath(os.path.join(os.path.dirname(page_src), base)).replace(os.sep, "/")
        orig = next((target + ext for ext in (".jpg", ".jpeg", ".png", ".JPG", ".PNG") if target + ext in VARIANTS), None)
        if not orig:
            return tag
        prefix = base[: len(base) - len(os.path.basename(base))]
        srcset = ", ".join(f"{prefix}{os.path.basename(v)} {w}w" for w, v in VARIANTS[orig])
        extra = f' srcset="{srcset}"' + ("" if " sizes=" in tag else ' sizes="(max-width:760px) 100vw, 50vw"')
        return tag[:-1] + extra + ">"
    return re.sub(r"<img\b[^>]*>", sub, doc)


IMG_SIZE = {}  # output-relative image path -> (width, height)


HEAD_RE = re.compile(r'(<(h[1-4])\b[^>]*>)(.*?)(</\2>)|(<p class=h>)(.*?)(</p>)', re.S)


def nobreak_hyphens(doc):
    """Keep hyphenated words in headings on one line (long-term, out-of-school):
    wrap such words in a no-wrap span, in text only, never inside tags."""
    def fix_text(t):
        return re.sub(r"\w+(?:-\w+)+", lambda w: '<span class="nw">' + w.group(0) + "</span>", t)

    def fix_inner(inner):
        return "".join(part if part.startswith("<") else fix_text(part) for part in re.split(r"(<[^>]+>)", inner))

    def rep(m):
        if m.group(1):
            return m.group(1) + fix_inner(m.group(3)) + m.group(4)
        return m.group(5) + fix_inner(m.group(6)) + m.group(7)
    return HEAD_RE.sub(rep, doc)


def img_dims(doc, page_src):
    """Give every <img> its real width/height so the browser reserves space before the photo loads (no layout jump)."""
    try:
        from PIL import Image
    except ImportError:
        return doc
    def sub(m):
        tag = m.group(0)
        if re.search(r"\swidth=", tag):
            return tag
        url = re.search(r'\ssrc="([^"]+)"', tag)
        if not url or re.match(r"(https?:|data:|//)", url.group(1)):
            return tag
        target = os.path.normpath(os.path.join(os.path.dirname(page_src), url.group(1))).replace(os.sep, "/")
        if target not in IMG_SIZE:
            try:
                with Image.open(os.path.join(OUT, target)) as im:
                    IMG_SIZE[target] = im.size
            except Exception:
                IMG_SIZE[target] = None
        if not IMG_SIZE[target]:
            return tag
        w, h = IMG_SIZE[target]
        return tag[:-1] + f' width="{w}" height="{h}">'
    return re.sub(r"<img\b[^>]*>", sub, doc)

# ------------------------------------------------------------------ building blocks
FOC = {"kegiatan-board-games.jpg": "center 45%", "salman-itb.jpg": "center 68%", "lets-collaborate.jpg": "center 35%", "slide-tarisa.jpg": "center 30%", "aidah.jpg": "center 30%",
       "slide-deri.jpg": "center 25%", "rv-full-team.jpg": "center 72%", "slide-renovasi.jpg": "center 12%", "slide-kejar-paket.jpg": "center 22%"}
SIDE = {"slide-tarisa.jpg", "aidah.jpg", "slide-deri.jpg"}


def banner(src, img, alt, h, p, tag="h2", extra="", cls="c"):
    if img in SIDE:
        cls = "side"
    return f'<section class="banner {cls}"><img src="{rel(src, "assets/img/" + img)}" alt="{E(alt)}" sizes="100vw" style="object-position:{FOC.get(img, "center 40%")}"><div class="in"><{tag}>{h}</{tag}><p>{p}</p>{extra}</div></section>'


def ptitle(t):
    return f'<div class="wrap ptitle"><h1>{t}</h1></div>'


def gallery(src, imgs, label, lang):
    items = "".join(f'<img src="{rel(src, "assets/img/" + s)}" alt="{E(a)}" loading="lazy">' for s, a in imgs)
    prev, nxt = ("Previous photos", "Next photos") if lang == "en" else ("Foto sebelumnya", "Foto berikutnya")
    return f'<div data-gal><div class="galctl"><button type="button" data-dir="-1" aria-label="{prev}">‹</button><button type="button" data-dir="1" aria-label="{nxt}">›</button></div><div class="gal" aria-label="{E(label)}">{items}</div></div>'


# (logo file, name, official website or "" when none could be verified)
PARTNERS = [("komdigi", "Komdigi", "https://www.komdigi.go.id"), ("inspiring-asia", "Inspiring Asia", "https://inspiringasia.org"),
            ("gnfi", "Good News From Indonesia", "https://www.goodnewsfromindonesia.id"), ("fisib-unpak", "FISIB Universitas Pakuan", "https://fisib.unpak.ac.id"),
            ("dinsos-bogor", "Dinas Sosial Kota Bogor", ""), ("rri", "Radio Republik Indonesia", "https://www.rri.co.id"), ("mafindo", "MAFINDO", "https://mafindo.or.id"),
            ("pondok-inspirasi", "Pondok Inspirasi Foundation", ""), ("bakrie-center", "Bakrie Center Foundation", "https://bcf.or.id"),
            ("dunia-lebih-baik", "Yayasan Dunia Lebih Baik (Campaign.com)", "https://www.campaign.com"), ("laz-ummul-quro", "LAZ Ummul Quro", ""), ("bogor-ngariung", "Bogor Ngariung", "")]


def partners(src):
    def one(f, n, u):
        img = f'<img src="{rel(src, "assets/img/partners/" + f + ".jpg")}" alt="{E(n)}" title="{E(n)}" loading="lazy">'
        return f'<a href="{E(u)}" target="_blank" rel="noopener" aria-label="{E(n)}">{img}</a>' if u else f'<div>{img}</div>'
    return '<div class="partners">' + "".join(one(*x) for x in PARTNERS) + "</div>"


# Child identity outside the blog: initials only
PROOF = [("aidah-2020", "A.", "2020/2021", "Rp2.002.000"), ("anggi-2020", "A.", "2020/2021", "Rp3.509.000"), ("ari-2019", "A.", "2019/2020", "Rp8.181.500"),
         ("ari-2020", "A.", "2020/2021", "Rp1.833.500"), ("rafli-2020", "R.", "2020/2021", "Rp2.795.000"), ("raka-2019", "Raka", "2019/2020", "Rp4.120.500"),
         ("raka-2020", "Raka", "2020/2021", "Rp3.241.500")]


def proofgal(src, lang):
    if lang == "en":
        imgs = [(f"proof/{f}.jpg", f"Beneficiary {n} holding a sign: total scholarship disbursed in school year {y}, {a}") for f, n, y, a in PROOF]
        return gallery(src, imgs, "Scholarship disbursement records", lang)
    imgs = [(f"proof/{f}.jpg", f"Penerima {n} memegang papan: total penyaluran beasiswa tahun ajaran {y}, {a}") for f, n, y, a in PROOF]
    return gallery(src, imgs, "Bukti penyaluran beasiswa", lang)


# Education disbursement per calendar year, from the foundation journal + monthly recaps.
# Source: /mnt/project-files/keuangan/penyaluran-per-tahun.json (financial report thread, 7 Dec 2026).
# Education only: school fees, registration, exams, equivalency, supplies, uniforms, books, data, transport.
DISB = [('2019', 11, 12041400), ('2020', 12, 9108200), ('2021', 12, 15172800), ('2022', 16, 40593801), ('2023', 19, 48359578), ('2024', 13, 44031822), ('2025', 8, 22553000), ('2026', 5, 12368499)]


def jt(v, lang):
    s = f"{v / 1e6:.1f}"
    return f"Rp{s.replace('.', ',')} jt" if lang == "id" else f"IDR {s} million"


def disb_chart(lang):
    L = lambda en, idn: en if lang == "en" else idn
    total = sum(a for y, n, a in DISB)
    mx = max(a for y, n, a in DISB)
    num = lambda v: f"{v / 1e6:.1f}".replace(".", "," if lang == "id" else ".")
    cols = "".join(
        f'<div class="dc-col"><div class="dc-track"><span class="dc-v">{num(a)}</span><div class="dc-bar{" dc-part" if y == DISB[-1][0] else ""}" style="height:{max(4, round(a / mx * 88))}%"></div></div>'
        f'<span class="dc-y">{y}{"*" if y == DISB[-1][0] else ""}</span></div>' for y, n, a in DISB)
    kpis = [(jt(total, lang), L("for children’s education, 2019–2026", "untuk pendidikan anak, 2019–2026")),
            (L("IDR 2.8 m", "Rp2,8 jt"), L("average education cost per child per year (2025)", "rata-rata biaya pendidikan per anak per tahun (2025)")),
            (str(len(DISB)), L("years of continuous support", "tahun penyaluran tanpa jeda"))]
    return f'''<div class="dc-wrap">
<div class="dc-kpis">{"".join(f'<div class="dc-kpi"><b>{v}</b><span>{t}</span></div>' for v, t in kpis)}</div>
<figure class="card dc"><figcaption><b>{L("Education support per year", "Penyaluran biaya pendidikan per tahun")}</b><span class="muted">{L("IDR million", "juta rupiah")}</span></figcaption>
<div class="dc-cols" role="img" aria-label="{L("Bar chart of education support per year", "Grafik batang penyaluran biaya pendidikan per tahun")}: {"; ".join(f"{y}: {jt(a, lang)}" for y, n, a in DISB)}">{cols}</div></figure>
</div>
<p class="note" style="margin-top:12px">{L("School fees, exams, school supplies, uniforms, books, internet data and transport, from the foundation’s cash records. *2026 to 30 November. Living and health support are not included. Children’s names are not shown to protect their privacy.", "SPP, ujian, perlengkapan sekolah, seragam, buku, kuota, dan transportasi, dari catatan kas yayasan. *2026 sampai 30 November. Bantuan biaya hidup dan kesehatan tidak dihitung. Nama anak tidak ditampilkan untuk melindungi privasi.")}</p>'''


def proof_table(lang):
    L = lambda en, idn: en if lang == "en" else idn
    td = 'style="padding:10px;border-bottom:1px solid var(--line)"'
    tr = lambda td_: td_[:-1] + ';text-align:right;white-space:nowrap"'
    rows = "".join(f'<tr><td {td}>{y}{"*" if y == DISB[-1][0] else ""}</td><td {tr(td)}>{n}</td><td {tr(td)}>{jt(a, lang)}</td></tr>' for y, n, a in DISB)
    total = sum(a for y, n, a in DISB)
    return f'''<h3 style="margin-top:32px">{L("Education support per year", "Penyaluran biaya pendidikan per tahun")}</h3>
<div style="overflow-x:auto;margin-top:8px"><table style="border-collapse:collapse;width:100%;font-size:15px">
<thead><tr style="text-align:left;color:var(--muted)"><th {td}>{L("Year", "Tahun")}</th><th {tr(td)}>{L("Children", "Anak")}</th><th {tr(td)}>{L("Total", "Total")}</th></tr></thead>
<tbody>{rows}<tr><td style="padding:10px;font-weight:600" colspan="2">{L("Total 2019–2026", "Total 2019–2026")}</td><td style="padding:10px;text-align:right;font-weight:600;white-space:nowrap">{jt(total, lang)}</td></tr></tbody></table></div>
<p class="muted" style="font-size:14px;margin-top:8px">{L("School fees, registration, exams, equivalency programmes, school supplies, uniforms, books, internet data and transport, from the foundation’s cash records. *2026 to 30 November. Living, health and other personal support are not included, so the amounts on the signs in the photos above, which include them, can be higher.", "SPP, daftar ulang, ujian, Kejar Paket, perlengkapan sekolah, seragam, buku, kuota, dan transportasi, dari catatan kas yayasan. *2026 sampai 30 November. Bantuan biaya hidup, kesehatan, dan kebutuhan pribadi lain tidak dihitung, sehingga nominal di papan foto di atas (yang mencakupnya) bisa lebih besar.")} {L("Children’s names are not shown to protect their privacy.", "Nama anak tidak ditampilkan untuk melindungi privasi mereka.")}</p>'''


def impact_cards(lang):
    return "".join(f'<div class="card stat"><b>{E(d.get("n_id", d["n"]) if lang == "id" else d["n"])}</b><span>{E(d[lang])}</span></div>' for d in CFG["impact"])


def quote(text, who, role, style=""):
    return f'<div class="quote"{(" style=" + chr(34) + style + chr(34)) if style else ""}>“{text}”<footer>{who}<span>{role}</span></footer></div>'


def wa_btn(msg, label, cls="btn btn-wa"):
    return f'<a class="{cls}" href="{E(wa(msg))}">{WA_SVG}{label}</a>'


# ------------------------------------------------------------------ pages
def p_home(lang, src, alt):
    L = lambda en, idn: en if lang == "en" else idn
    A = lambda k: rel(src, out_path(lang, PAGES[k][0]))
    slides = [("slide-renovasi.jpg", L("A beneficiary family receiving home repair aid of Rp4.860.000", "Keluarga penerima menerima bantuan perbaikan rumah Rp4.860.000")),
              ("slide-deri.jpg", L("Beneficiary D. holding his certificate in front of the Rumah Visioner backdrop", "Penerima D. memegang ijazah di depan latar Rumah Visioner")),
              ("slide-tarisa.jpg", L("Beneficiary T. holding her certificate in front of the Rumah Visioner backdrop", "Penerima T. memegang ijazah di depan latar Rumah Visioner")),
              ("slide-kejar-paket.jpg", L("Four students showing their Kejar Paket certificates", "Empat pelajar menunjukkan ijazah Kejar Paket"))]
    h = L("Addressing Indonesia’s Education Challenge", "Menjawab Tantangan Pendidikan Indonesia")
    ptxt = L("Educational inequality remains a pressing issue in Indonesia. One in five adolescents aged 16–18 is currently out of school (BPS, 2025), with financial hardship identified as the leading cause of school dropouts (UNICEF, 2020).",
             "Ketimpangan pendidikan masih menjadi persoalan mendesak di Indonesia. Satu dari lima remaja usia 16–18 tahun saat ini tidak bersekolah (BPS, 2025), dan kesulitan ekonomi menjadi penyebab utama anak putus sekolah (UNICEF, 2020).")
    btns = f'<div class="row"><a class="btn btn-pink" href="{A("impact")}">{L("Explore Our Impact", "Lihat Dampak Kami")}</a><a class="btn btn-white" href="{A("involved")}">{L("Join the Movement", "Ikut Bergerak")}</a></div>'
    sl = "".join(
        f'<div class="slide{" left" if s in SIDE else ""}"><img src="{rel(src, "assets/img/" + s)}" alt="{E(a)}" sizes="100vw" style="object-position:{FOC[s]}"{" fetchpriority=high" if i == 0 else " loading=lazy"}>'
        f'<div class="cap"><div>{"<h2>" + h + "</h2>" if i == 0 else "<p class=h>" + h + "</p>"}<p>{ptxt}</p>{btns}</div></div></div>' for i, (s, a) in enumerate(slides))
    latest = "".join(card(p, lang, src) for p in POSTS[lang][:3])
    return dict(
        title="Rumah Visioner – Supporting Out-of-School Children in Indonesia" if lang == "en" else "Rumah Visioner – Pendampingan Anak Putus Sekolah",
        desc=L("Rumah Visioner provides long-term, holistic support so out-of-school children in Indonesia can return to education, build resilience, and rebuild their future.",
               "Rumah Visioner memberi pendampingan jangka panjang dan menyeluruh agar anak putus sekolah di Indonesia bisa kembali belajar, tumbuh tangguh, dan menata masa depannya."),
        og="slide-deri.jpg",
        body=f'''
<section class="slider" aria-roledescription="carousel" aria-label="{L("Rumah Visioner highlights", "Highlight Rumah Visioner")}" tabindex="0">
<div class="slides">{sl}</div>
<button class="sbtn prev" type="button" aria-label="{L("Previous slide", "Slide sebelumnya")}">‹</button><button class="sbtn next" type="button" aria-label="{L("Next slide", "Slide berikutnya")}">›</button>
<div class="dots"></div></section>

<section class="sec" style="padding-bottom:0"><div class="wrap">
<div class="banner" style="border-radius:20px;min-height:460px"><img src="{rel(src, "assets/img/rv-full-team.jpg")}" sizes="(max-width:1140px) 100vw, 1140px" alt="{L("Rumah Visioner team and beneficiaries posing together outdoors", "Tim dan anak dampingan Rumah Visioner berfoto bersama")}" style="object-position:center 72%"><div class="in">
<h1>{L("Empowering Out-of-School Youth to Reclaim Their Future", "Mendampingi Anak Putus Sekolah Meraih Kembali Masa Depannya")}</h1>
<p style="margin:0">{L("Rumah Visioner is a social-educational organization committed to addressing educational inequality challenges faced by out-of-school youth in Indonesia. Through long-term, holistic support, we help drop out children return to education, rebuild their confidence, and pursue a dignified future.",
      "Rumah Visioner adalah organisasi sosial-pendidikan yang berkomitmen menjawab ketimpangan pendidikan yang dihadapi anak putus sekolah di Indonesia. Lewat pendampingan jangka panjang dan menyeluruh, kami membantu anak putus sekolah kembali belajar, membangun lagi rasa percaya dirinya, dan meraih masa depan yang bermartabat.")}</p>
</div></div></div></section>

<section class="sec"><div class="wrap">
<h2>{L("Impact at a Glance", "Dampak dalam Angka")}</h2><p class="eyebrow">2017–2025</p>
<div class="grid g3 m-two">{impact_cards(lang)}</div>
<p style="margin-top:22px"><a href="{A("impact")}">{L("See our full impact and accountability report →", "Lihat dampak dan laporan akuntabilitas lengkap →")}</a></p>
</div></section>

<section class="sec soft"><div class="wrap split">
<div class="ph" style="aspect-ratio:4/3"><img src="{rel(src, "assets/img/aidah.jpg")}" alt="{L("Beneficiary A. holding her certificate in front of the Rumah Visioner backdrop", "Penerima A. memegang ijazah di depan latar Rumah Visioner")}" loading="lazy" style="object-position:center 30%"></div>
<div><h2>{L("Become a Kakak Visioner", "Jadi Kakak Visioner")}</h2>
<p class="lead">{L("Sponsor one child through school with one-on-one support, and receive monthly updates from their mentor.", "Dampingi satu anak sampai lulus lewat program sponsor one-on-one, dan terima kabar perkembangannya setiap bulan dari mentornya.")}</p>
{quote(L("Seeing his growth and eventually celebrating his high school graduation was incredibly fulfilling.", "Melihat perkembangannya hingga akhirnya merayakan kelulusan SMA-nya adalah pengalaman yang sangat membahagiakan."), "Khalid", L("Kakak Visioner Sponsorship Program 2022–2025", "Program Sponsor Kakak Visioner 2022–2025"), "margin:18px 0 24px")}
<div class="row"><a class="btn btn-pink" href="{A("kakak")}">{L("Be a Kakak Visioner", "Jadi Kakak Visioner")}</a></div></div>
</div></section>

<section class="sec"><div class="wrap">
<h2>{L("Our Journey - Milestones", "Perjalanan Kami")}</h2>
<div class="grid g3 m-tl" style="margin-top:28px">
<div class="card"><span class="yr">2017</span><p>{L("Rumah Visioner began with activities as a learning initiative for drop out school children, initiated by a student association in Bogor.", "Rumah Visioner berawal dari kegiatan belajar untuk anak putus sekolah yang digagas sebuah organisasi mahasiswa di Bogor.")}</p></div>
<div class="card"><span class="yr">2018</span><p>{L("The learning program expanded and led to the establishment of the Free Equivalency Program (Kejar Paket Gratis).", "Program belajar berkembang dan melahirkan Program Kesetaraan Gratis (Kejar Paket Gratis).")}</p></div>
<div class="card"><span class="yr">2019</span><p>{L("The launch of the Visi Anak Indonesia Scholarship (BVAI) for formal education.", "Peluncuran Beasiswa Visi Anak Indonesia (BVAI) untuk pendidikan formal.")}</p></div>
<div class="card"><span class="yr">2022</span><p>{L("Officially registered as a Foundation under the Decree of the Ministry of Law and Human Rights of the Republic of Indonesia.", "Resmi terdaftar sebagai yayasan melalui Surat Keputusan Kementerian Hukum dan HAM Republik Indonesia.")}</p></div>
<div class="card"><span class="yr">{L("Now", "Kini")}</span><p>{L("Continue our journey to gain more impact with continuous development and collaboration.", "Melanjutkan perjalanan untuk memperluas dampak lewat pengembangan dan kolaborasi berkelanjutan.")}</p></div>
<div class="card lb lb-pink" style="display:flex;flex-direction:column;justify-content:center"><h3 style="margin-bottom:6px">{L("Write the next chapter with us", "Tulis bab berikutnya bersama kami")}</h3><p class="muted">{L("Sponsor a child as a Kakak Visioner.", "Dampingi satu anak sebagai Kakak Visioner.")}</p><p><a href="{A("kakak")}">{L("Learn more →", "Selengkapnya →")}</a></p></div>
</div></div></section>

<section class="sec teal"><div class="wrap center">
<h2>{L("When Hope Has A Home - Video Profile", "When Hope Has A Home - Video Profil")}</h2>
<div class="video" data-yt="{E(CFG["youtube_id"])}"><a class="yt-cover" href="https://www.youtube.com/watch?v={E(CFG["youtube_id"])}" aria-label="{L("Play video", "Putar video")}: When Hope Has A Home"><img src="{rel(src, "assets/img/video-cover.jpg")}" alt="{L("Video cover: When Hope has a Home", "Sampul video: When Hope has a Home")}"><span class="play" aria-hidden="true"><svg viewBox="0 0 68 48"><path d="M66.5 7.7a8.5 8.5 0 0 0-6-6C55.3.2 34 .2 34 .2s-21.3 0-26.5 1.5a8.5 8.5 0 0 0-6 6C0 13 0 24 0 24s0 11 1.5 16.3a8.5 8.5 0 0 0 6 6C12.7 47.8 34 47.8 34 47.8s21.3 0 26.5-1.5a8.5 8.5 0 0 0 6-6C68 35 68 24 68 24s0-11-1.5-16.3z" fill="#f00"/><path d="M45 24 27 14v20z" fill="#fff"/></svg></span></a></div>
<p style="margin-top:14px"><a href="https://www.youtube.com/watch?v={E(CFG["youtube_id"])}" style="color:#fff">{L("Watch on YouTube →", "Tonton di YouTube →")}</a></p>
</div></section>

<section class="sec"><div class="wrap">
<div class="row" style="justify-content:space-between;margin-bottom:24px"><h2 style="margin:0">{L("Stories &amp; Updates", "Cerita &amp; Kabar")}</h2><a class="btn btn-line btn-sm" href="{A("blog")}">{L("Visit the Blog", "Buka Blog")}</a></div>
<div class="grid g3 m-one">{latest}</div>
</div></section>

<section class="sec soft"><div class="wrap">
<div class="row" style="justify-content:space-between;margin-bottom:24px"><div><h2 style="margin:0">{L("Our Campaigns", "Campaign Kami")}</h2><p class="muted" style="margin:6px 0 0">{L("Children’s stories we have raised funds for since 2017.", "Kisah anak-anak yang pernah kami galang dananya sejak 2017.")}</p></div><a class="btn btn-line btn-sm" href="{A("campaign")}">{L("See all campaigns", "Lihat semua campaign")}</a></div>
<div class="kgrid kgrid3 m-one">{"".join(campaign_card(c, lang, src) for c in sorted(CFG.get("campaigns", []), key=lambda c: c.get("start", ""), reverse=True)[:3])}</div>
</div></section>


<section class="sec"><div class="wrap">
<h2>{L("Trusted Partners", "Mitra Kami")}</h2><p class="muted" style="margin-bottom:28px">{L("Government institutions, foundations, companies, and community organizations working with us.", "Lembaga pemerintah, yayasan, perusahaan, dan komunitas yang bekerja bersama kami.")}</p>
{partners(src)}
</div></section>

<section class="sec soft center"><div class="wrap"><div class="row" style="justify-content:center"><a class="btn btn-pink" href="{A("impact")}">{L("Explore Our Impact", "Lihat Dampak Kami")}</a><a class="btn btn-line" href="{A("involved")}">{L("Join the Movement", "Ikut Bergerak")}</a></div></div></section>''')


TEAM = [
    ("team-arif.jpg", "Mohamad Arif Pramarta, S.Stat", ("President", "Ketua"), ("Leads organizational strategy, partnerships, and long-term vision.", "Memimpin strategi organisasi, kemitraan, dan visi jangka panjang."),
     [("Director of a Rumah Visioner initiative awarded the Best Project Award at the national level by Inspiring Asia in 2025.", "Direktur inisiatif Rumah Visioner yang meraih Best Project Award tingkat nasional dari Inspiring Asia pada 2025."),
      ("Recognized as the Best Participant of LEAD Indonesia 2022 at the national level and has served as a judge and speaker in national leadership and education programs.", "Best Participant LEAD Indonesia 2022 tingkat nasional; pernah menjadi juri dan pembicara di program kepemimpinan dan pendidikan nasional.")]),
    ("team-reza.jpg", "Muhammad Reza M., S.Mat", ("Foundation Treasurer", "Bendahara Yayasan"), ("Oversees financial governance, reporting, and accountability.", "Mengawasi tata kelola keuangan, pelaporan, dan akuntabilitas."),
     [("Holds a Bachelor’s degree in Mathematics and is currently pursuing a Master’s degree in Accounting with a strong analytical and financial background.", "Sarjana Matematika yang sedang menempuh S2 Akuntansi, dengan latar analitis dan keuangan yang kuat.")]),
    ("team-maitsaa.jpg", "Maitsaa Rifdah, S.Si., M.Si", ("Secretary", "Sekretaris"), None,
     [("Holds Bachelor’s and Master’s degrees in Family Science and Child Development.", "Sarjana dan Magister Ilmu Keluarga dan Perkembangan Anak."),
      ("Former Chief Executive of HIMAIKO IPB (Family Science Student Association), with leadership experience in family and education initiatives.", "Mantan Ketua HIMAIKO IPB (Himpunan Mahasiswa Ilmu Keluarga dan Konsumen), berpengalaman memimpin inisiatif keluarga dan pendidikan.")]),
    ("team-stefani.jpg", "Stefani Herlita Sarah, S.Tr.Ak.", ("General Treasurer", "Bendahara Umum"), None,
     [("Undergraduate background in Applied Accounting with experience in financial reporting, taxation, budgeting, and foundation financial management.", "Berlatar pendidikan Akuntansi Terapan, berpengalaman dalam pelaporan keuangan, perpajakan, penganggaran, dan pengelolaan keuangan yayasan.")]),
    ("team-abdullah.jpg", "Abdullah, S.Si", ("Head of Educational Equality Division", "Kepala Divisi Pemerataan Pendidikan"), None,
     [("Delegate of the International Youth Excursion Network (IYEN) #4 in Kuala Lumpur, Malaysia 2024, focusing on youth-led digital solutions in the Education sector for the Sustainable Development Goals, and was awarded as Best Division Leader.", "Delegasi International Youth Excursion Network (IYEN) #4 di Kuala Lumpur, Malaysia 2024, dengan fokus solusi digital berbasis pemuda di sektor pendidikan untuk SDGs, dan meraih penghargaan Best Division Leader.")]),
    ("team-laura.jpg", "Laura Virgita W., S.Si", ("Head of Quality Education Division", "Kepala Divisi Pendidikan Berkualitas"), None,
     [("Leads peer counseling under the Student Welfare Directorate (Ditmawa) at IPB University, providing academic, family, and personal support.", "Memimpin konseling sebaya di bawah Direktorat Kemahasiswaan (Ditmawa) IPB University, memberi dukungan akademik, keluarga, dan pribadi."),
      ("Holds a Bachelor’s degree in Family and Consumer Sciences and is currently pursuing a Master’s degree in Family and Child Development Sciences, with a focus on quality education and youth well-being.", "Sarjana Ilmu Keluarga dan Konsumen yang sedang menempuh S2 Ilmu Keluarga dan Perkembangan Anak, dengan fokus pendidikan berkualitas dan kesejahteraan remaja.")]),
]


def p_who(lang, src, alt):
    L = lambda en, idn: en if lang == "en" else idn
    i = 0 if lang == "en" else 1

    def tcard(t):
        img, n, r, d, ex = t
        return (f'<div class="card"><div class="av"><img src="{rel(src, "assets/img/" + img)}" alt="{L("Portrait of", "Foto")} {n}" loading="lazy"></div><div class="tx"><h3>{n}</h3><div class="role">{r[i]}</div>'
                f'{"<p>" + d[i] + "</p>" if d else ""}<p style="margin:0"><b>{L("Areas of expertise", "Keahlian")}</b></p><ul>{"".join("<li>" + e[i] + "</li>" for e in ex)}</ul></div></div>')
    values = [("L", "Lifelong Learning", ("Inspiring continuous growth", "Menginspirasi pertumbuhan tanpa henti")), ("I", "Integrity", ("Upholding honesty and accountability", "Menjunjung kejujuran dan akuntabilitas")),
              ("G", "Gratitude", ("Appreciating every opportunity and contribution", "Menghargai setiap kesempatan dan kontribusi")), ("H", "High Empathy", ("Prioritizing compassion for all stakeholders", "Mengutamakan kepedulian pada semua pihak")),
              ("T", "Transparency", ("Openness in fund management and reporting", "Terbuka dalam pengelolaan dan pelaporan dana")), ("S", "Spirituality", ("Religious character and ethical values", "Karakter religius dan nilai etis"))]
    achievements = [("Awarded 3rd Place (Best Project) at the Inspiring Asia Micro Film Festival for an impactful short film and social campaign with cross-Asia outreach (2025).", "Juara 3 (Best Project) Inspiring Asia Micro Film Festival untuk film pendek dan campaign sosial yang menjangkau lintas Asia (2025)."),
                    ("Selected as a project partner for “Innotalentxcel: AI-Enhanced Empowerment for School Dropout Talents” from Komunitas Uang Kita, Ministry of Finance of Indonesia (2023).", "Terpilih sebagai mitra proyek “Innotalentxcel: AI-Enhanced Empowerment for School Dropout Talents” dari Komunitas Uang Kita, Kementerian Keuangan RI (2023)."),
                    ("Best Participant in the social project LEAD Indonesia – Underprivileged Children Education Cluster by Bakrie Center Foundation (2022).", "Best Participant proyek sosial LEAD Indonesia – Underprivileged Children Education Cluster dari Bakrie Center Foundation (2022)."),
                    ("Top 3 Participants Across All Categories of LEAD Indonesia – Bakrie Center Foundation (2022).", "Top 3 Participants Across All Categories LEAD Indonesia – Bakrie Center Foundation (2022)."),
                    ("Most Favorite Community at IPB Appreciation Week (2022).", "Most Favorite Community di IPB Appreciation Week (2022)."),
                    ("Best New Organizer by Campaign.com (2022).", "Best New Organizer dari Campaign.com (2022).")]
    return dict(
        title=L("Who We Are · Rumah Visioner", "Tentang Kami · Rumah Visioner"),
        desc=L("Vision, mission, theory of change, core values and team of Rumah Visioner, under Lentera Visioner Indonesia Foundation.", "Visi, misi, theory of change, nilai, dan pengurus Rumah Visioner di bawah Yayasan Lentera Visioner Indonesia."),
        og="salman-itb.jpg",
        body=f'''{ptitle(L("Who We Are", "Tentang Kami"))}
{banner(src, "salman-itb.jpg", L("Rumah Visioner team and beneficiaries holding a banner at Rumah Amal Salman ITB", "Tim dan anak dampingan Rumah Visioner membentangkan spanduk di Rumah Amal Salman ITB"), L("Who We Are", "Tentang Kami"), L("Indonesia With No School Dropouts by 2045.", "Indonesia Tanpa Anak Putus Sekolah pada 2045."))}
<section class="sec"><div class="wrap">
<h2>{L("About Us", "Tentang Kami")}</h2>
<p class="lead">{L("Rumah Visioner Community is a social organization based in Bogor and founded in 2017. Under Lentera Visioner Indonesia Foundation, we work to address educational inequality by supporting children who dropped out of school, primarily due to financial hardship.", "Komunitas Rumah Visioner adalah organisasi sosial di Bogor yang berdiri pada 2017. Di bawah Yayasan Lentera Visioner Indonesia, kami bekerja menjawab ketimpangan pendidikan dengan mendampingi anak-anak yang putus sekolah, terutama karena kesulitan ekonomi.")}</p>
<p class="lead">{L("We believe that education is not merely about academic success, but about restoring self-worth, resilience, and hope for the future.", "Kami percaya pendidikan bukan sekadar soal prestasi akademik, tetapi juga memulihkan harga diri, ketangguhan, dan harapan akan masa depan.")}</p>
<div class="grid g2" style="margin-top:32px">
<div class="card lb"><h3>{L("Our Vision", "Visi")}</h3><p style="font-size:20px;color:var(--ink)">{L("Indonesia With No School Dropouts by 2045.", "Indonesia Tanpa Anak Putus Sekolah pada 2045.")}</p></div>
<div class="card lb"><h3>{L("Our Mission", "Misi")}</h3><ul class="muted" style="margin:0;padding-left:20px"><li>{L("Provide financial support for drop-out children to formal education.", "Memberikan dukungan biaya agar anak putus sekolah dapat kembali ke pendidikan formal.")}</li><li>{L("Mentorship program to instill educational character and religious values.", "Menjalankan program mentoring untuk menanamkan karakter belajar dan nilai-nilai keagamaan.")}</li><li>{L("Develop the academic and non-academic potential of beneficiaries.", "Mengembangkan potensi akademik dan nonakademik anak dampingan.")}</li></ul></div>
</div></div></section>
<section class="sec teal"><div class="wrap split" style="align-items:start">
<div><h2>{L("Our Theory of Change", "Theory of Change Kami")}</h2><p>{L("We believe that sustainable educational outcomes for dropout school children can only be achieved through long-term and holistic interventions.", "Kami percaya hasil pendidikan yang berkelanjutan bagi anak putus sekolah hanya bisa dicapai lewat intervensi jangka panjang dan menyeluruh.")}</p><p>{L("By integrating educational funding, mentorship, and family assistance, Rumah Visioner creates a safe and nurturing environment where children can rebuild their future with dignity.", "Dengan memadukan pembiayaan pendidikan, mentoring, dan pendampingan keluarga, Rumah Visioner menciptakan lingkungan yang aman dan suportif agar anak bisa menata masa depannya dengan bermartabat.")}</p></div>
<div><p style="font-weight:600;color:#fff">{L("Our approach is based on three key principles:", "Pendekatan kami bertumpu pada tiga prinsip:")}</p><ol style="padding-left:22px;margin:0">
<li style="margin-bottom:12px"><b style="color:#fff">{L("Emotional support:", "Dukungan emosional:")}</b> {L("children require consistent emotional support to remain engaged in education.", "anak membutuhkan dukungan emosional yang konsisten agar tetap terlibat dalam pendidikan.")}</li>
<li style="margin-bottom:12px"><b style="color:#fff">{L("Personalized mentorship:", "Mentoring personal:")}</b> {L("long-term guidance to build resilience, strengthen motivation, confidence, and life skills.", "bimbingan jangka panjang untuk membangun ketangguhan, motivasi, rasa percaya diri, dan kecakapan hidup.")}</li>
<li><b style="color:#fff">{L("Family stability:", "Stabilitas keluarga:")}</b> {L("supporting caregivers allows children to focus fully on their education.", "mendukung pengasuh agar anak bisa fokus penuh pada pendidikannya.")}</li></ol></div>
</div></section>
<section class="sec"><div class="wrap"><h2>{L("Our Core Values (L-I-G-H-T-S)", "Nilai Kami (L-I-G-H-T-S)")}</h2>
<div class="values" style="margin-top:24px">{"".join(f"<div><b>{l}</b><strong>{n}</strong><span>{d[i]}</span></div>" for l, n, d in values)}</div></div></section>
<section class="sec soft team"><div class="wrap">
<h2>{L("Meet Our Team", "Pengurus Kami")}</h2>
<p class="lead">{L("Lentera Visioner Indonesia Foundation is led by a dedicated team of professionals, volunteers, and youth leaders with diverse backgrounds in science, education, finance, family, and community development.", "Yayasan Lentera Visioner Indonesia dipimpin oleh tim profesional, relawan, dan pemimpin muda dengan latar beragam di bidang sains, pendidikan, keuangan, keluarga, dan pengembangan masyarakat.")}</p>
<h3 style="margin-top:32px">{L("Foundation Leadership", "Pengurus Yayasan")}</h3><div class="grid g2">{"".join(tcard(t) for t in TEAM[:2])}</div>
<h3 style="margin-top:40px">{L("Management Team", "Tim Manajemen")}</h3><div class="grid g4">{"".join(tcard(t) for t in TEAM[2:])}</div>
</div></section>
<section class="sec"><div class="wrap split" style="align-items:start">
<div class="card"><h2>{L("Our Achievements", "Penghargaan")}</h2><ul style="padding-left:20px">{"".join("<li>" + a[i] + "</li>" for a in achievements)}</ul></div>
<div><h3>{L("Recognitions That Reflect Our Impact", "Pengakuan atas Dampak Kami")}</h3>
<p class="muted">{L("Since its establishment in 2017, Rumah Visioner has remained committed to delivering long-term, measurable impact in addressing educational inequality in Indonesia. Our work has been recognized by national institutions, foundations, and multi-stakeholder platforms as a reflection of our integrity, innovation, and sustained commitment to supporting dropout school children.", "Sejak berdiri pada 2017, Rumah Visioner konsisten menghadirkan dampak jangka panjang yang terukur dalam menjawab ketimpangan pendidikan di Indonesia. Kerja kami diakui oleh lembaga nasional, yayasan, dan berbagai platform multipihak sebagai cerminan integritas, inovasi, dan komitmen berkelanjutan dalam mendampingi anak putus sekolah.")}</p>
<p class="muted">{L("These achievements are not merely awards, but milestones that affirm the effectiveness of our holistic approach, combining education access, mentorship, and family support, to create meaningful and lasting change for beneficiaries and communities we serve.", "Penghargaan ini bukan sekadar piala, melainkan tonggak yang menegaskan efektivitas pendekatan menyeluruh kami, yaitu akses pendidikan, mentoring, dan dukungan keluarga, dalam menciptakan perubahan bermakna dan bertahan lama bagi anak dampingan dan masyarakat.")}</p>
{gallery(src, [("award-lead-cert.jpg", "LEAD Indonesia 2022 certificate"), ("award-lead-zoom.jpg", "LEAD Indonesia 2022"), ("award-campaign.jpg", "Best New Organizer, Campaign.com 2022"), ("award-ipb.jpg", "The Most Favorite Ormawa, IPB"), ("award-lead-post.jpg", "Peserta Terbaik LEAD Indonesia 2022")], L("Award photos", "Foto penghargaan"), lang)}
</div></div></section>''')


def p_programs(lang, src, alt):
    L = lambda en, idn: en if lang == "en" else idn
    A = lambda k: rel(src, out_path(lang, PAGES[k][0]))
    return dict(
        title=L("Our Programs · Rumah Visioner", "Program · Rumah Visioner"),
        desc=L("Education financing, mentorship, free equivalency education (Kejar Paket) and RIASEC-based personal development for out-of-school children.", "Pembiayaan pendidikan, mentoring, pendidikan kesetaraan gratis (Kejar Paket), dan pengembangan diri berbasis RIASEC untuk anak putus sekolah."),
        og="slide-tarisa.jpg",
        body=f'''{ptitle(L("Our Programs", "Program"))}
{banner(src, "slide-tarisa.jpg", L("Beneficiary T. holding her certificate", "Penerima T. memegang ijazah"), L("Holistic Education Support Model", "Model Pendampingan Pendidikan Menyeluruh"), L("Rumah Visioner delivers integrated programs that address both academic and psychological needs of out-of-school children.", "Rumah Visioner menjalankan program terpadu yang menjawab kebutuhan akademik sekaligus psikologis anak putus sekolah."))}
<section class="sec"><div class="wrap">
<h2>{L("Our Integrated Support Programs", "Program Pendampingan Terpadu")}</h2>
<p class="lead">{L("Rumah Visioner delivers integrated programs that address both academic and psychological needs of out-of-school children.", "Empat program kami berjalan bersamaan untuk kebutuhan akademik dan psikologis anak putus sekolah.")}</p>
<div class="grid g4" style="margin-top:32px">
<div class="card lb lb-sun"><h3>{L("1. Comprehensive Education Financing", "1. Pembiayaan Pendidikan Menyeluruh")}</h3><p class="muted">{L("Tuition fees, examination costs, and internship expenses, including transportation, operational costs, etc.", "Biaya sekolah, ujian, dan magang, termasuk transportasi, biaya operasional, dan lainnya.")}</p></div>
<div class="card lb"><h3>{L("2. Mentorship &amp; Advisory Support", "2. Mentoring &amp; Pendampingan")}</h3><p class="muted">{L("Each child is paired with a dedicated mentor who provides academic guidance, life skills development, and emotional support.", "Setiap anak didampingi satu mentor yang memberi bimbingan akademik, melatih kecakapan hidup, dan memberi dukungan emosional.")}</p></div>
<div class="card lb lb-pink"><h3>{L("3. Equivalency Education Program", "3. Program Pendidikan Kesetaraan")}</h3><p class="muted">{L("Access to nationally recognized equivalency programs for children who exceed the age limit for formal schooling.", "Akses ke program kesetaraan yang diakui negara bagi anak yang sudah melewati batas usia sekolah formal.")}</p></div>
<div class="card lb lb-red"><h3>{L("4. Personalized Development Approach", "4. Pengembangan Diri Personal")}</h3><p class="muted">{L("Interest and talent mapping using the RIASEC psychological assessment.", "Pemetaan minat dan bakat dengan asesmen psikologi RIASEC.")}</p></div>
</div></div></section>
<section class="sec soft"><div class="wrap"><h2>{L("Our Programs in Action", "Kegiatan Kami")}</h2>
{gallery(src, [("kelas-mentoring.jpg", L("A mentoring class session", "Sesi kelas mentoring")), ("salman-itb.jpg", L("Comparative study visit to Rumah Amal Salman ITB", "Studi banding ke Rumah Amal Salman ITB")), ("kegiatan-board-games.jpg", L("Board games session with Pondok Inspirasi", "Kegiatan board games bersama Pondok Inspirasi")), ("kejar-paket-abc.jpg", L("Students showing their Kejar Paket certificates", "Pelajar menunjukkan ijazah Kejar Paket")), ("lets-collaborate.jpg", L("Beneficiaries and volunteers gathering", "Anak dampingan dan relawan berkumpul")), ("prog-kegiatan-1.jpg", L("Learning activity", "Kegiatan belajar")), ("prog-kegiatan-2.jpg", L("Learning activity", "Kegiatan belajar")), ("prog-kejar-paket-gratis.jpg", "Kejar Paket Gratis")], L("Program photos", "Foto kegiatan"), lang)}
</div></section>
<section class="sec"><div class="wrap split">
<div><h2>{L("Know a child who needs support?", "Mengenal anak yang butuh pendampingan?")}</h2><p class="lead">{L("We support out-of-school children and youth, including those past the age limit for formal schooling, and their families.", "Kami mendampingi anak dan remaja putus sekolah, termasuk yang sudah melewati usia sekolah formal, beserta keluarganya.")}</p>{wa_btn(L("Hello Rumah Visioner, I would like to refer an out-of-school child for support.", "Halo Rumah Visioner, saya ingin merekomendasikan anak putus sekolah untuk didampingi."), L("Refer a child via WhatsApp", "Rekomendasikan lewat WhatsApp"))}</div>
<div class="card lb lb-pink"><h3>{L("Our programs run on Kakak Visioner support", "Program ini berjalan berkat Kakak Visioner")}</h3><p class="muted">{L("Monthly sponsors let us commit to a child for years, not months.", "Donatur bulanan membuat kami berani berkomitmen pada anak selama bertahun-tahun.")}</p><a class="btn btn-pink btn-sm" href="{A("kakak")}">{L("Be a Kakak Visioner", "Jadi Kakak Visioner")}</a></div>
</div></section>''')


def p_impact(lang, src, alt):
    L = lambda en, idn: en if lang == "en" else idn
    story = post_out(lang, "raka-from-street-busker-to-student")
    return dict(
        title=L("Our Social Impact · Rumah Visioner", "Dampak · Rumah Visioner"),
        desc=L("80+ out-of-school children supported, 11 graduated from high school, IDR 200+ million distributed. Stories, accountability records and reports.", "80+ anak putus sekolah didampingi, 11 lulus SMA, Rp200 juta+ tersalurkan. Cerita, bukti akuntabilitas, dan laporan."),
        og="raka.jpg",
        body=f'''{ptitle(L("Our Social Impact", "Dampak"))}
{banner(src, "kegiatan-board-games.jpg", L("Children playing board games with Pondok Inspirasi", "Anak dampingan bermain board games bersama Pondok Inspirasi"), L("Our Social Impact", "Dampak Kami"), L("Since 2017, helping out-of-school children in Bogor return to learning.", "Sejak 2017, mendampingi anak putus sekolah di Bogor kembali belajar."))}
<section class="sec"><div class="wrap">
<h2 style="color:var(--ink)">{L("Impact at a glance", "Dampak dalam angka")}</h2><p class="muted" style="margin:-4px 0 0">2017–2025</p>
<div class="grid g3">{impact_cards(lang)}</div>
<div class="card fam"><img src="{rel(src, "assets/img/slide-renovasi.jpg")}" alt="{L("A beneficiary family receiving home repair aid of Rp4.860.000", "Keluarga penerima menerima bantuan perbaikan rumah Rp4.860.000")}" loading="lazy"><div><h3>{L("Support for families too", "Dukungan untuk keluarga juga")}</h3><p class="muted" style="margin:0">{L("Beyond education, we provide complementary family support, including food aid, medical assistance, and home renovation support, ensuring children can focus on learning without being burdened by urgent household challenges.", "Di luar pendidikan, kami juga memberi dukungan bagi keluarga, seperti bantuan pangan, kesehatan, dan renovasi rumah, agar anak bisa fokus belajar tanpa terbebani masalah rumah tangga yang mendesak.")}</p></div></div>
</div></section>
<section class="sec soft"><div class="wrap">
<h2 style="color:var(--ink)">{L("Beneficiary Success Stories", "Kisah Anak Dampingan")}</h2>
<article class="card story-x" style="margin-top:28px">
<div class="sx-ph"><img src="{rel(src, "assets/img/raka.jpg")}" alt="{L("Beneficiary Raka holding a sign showing Rp4.120.500 scholarship disbursed in 2019/2020", "Penerima Raka memegang papan penyaluran beasiswa Rp4.120.500 tahun ajaran 2019/2020")}" loading="lazy"></div>
<div class="sx-body">
<p class="eyebrow" style="margin:0 0 6px"><b>Raka</b> · {L("Beneficiary since 2017", "Anak dampingan sejak 2017")}</p>
<h3 class="sx-title">{L("From Street Busker to Student with a Future", "Dari Pengamen Jalanan menjadi Pelajar yang Punya Masa Depan")}</h3>
<ol class="sx-steps">
<li><b>2017</b><span>{L("Could not yet read, and lived as a street busker in Dramaga, Bogor, with no access to formal education.", "Belum bisa membaca dan hidup sebagai pengamen di jalanan Dramaga, Bogor, tanpa akses ke pendidikan formal.")}</span></li>
<li><b>{L("Joined Rumah Visioner", "Bergabung")}</b><span>{L("A personal mentor, education costs and ongoing psychological support helped him return to school step by step.", "Mentor pribadi, biaya pendidikan, dan dukungan psikologis berkelanjutan membuatnya perlahan bisa kembali bersekolah.")}</span></li>
<li><b>{L("Today", "Kini")}</b><span>{L("After more than eight years with us, he pursues his goals with new confidence and discipline.", "Lebih dari delapan tahun bersama kami, ia mengejar cita-citanya dengan rasa percaya diri dan disiplin yang baru.")}</span></li>
</ol>
{quote(L("Rumah Visioner didn’t just give me knowledge, they helped me build confidence and hope for my future.", "Rumah Visioner tidak hanya memberi saya ilmu, tapi membantu saya membangun rasa percaya diri dan harapan untuk masa depan."), "Raka", L("Beneficiary (2017–2025)", "Anak dampingan (2017–2025)"), "border-left-color:var(--sun);box-shadow:none;background:var(--bg-soft);margin:20px 0 0")}
<p style="margin:16px 0 0"><a href="{rel(src, story)}">{L("Read the full story on our blog →", "Baca kisah lengkapnya di blog →")}</a></p>
</div></article></div></section>
<section class="sec" id="accountability"><div class="wrap">
<div class="acct acct-s"><div><h2>{L("Accountability &amp; Reporting", "Akuntabilitas &amp; Pelaporan")}</h2><p style="margin:0">{L("Every rupiah for the children is recorded and reported. Here is where the education funds went, year by year.", "Setiap rupiah untuk anak kami catat dan laporkan. Berikut ke mana dana pendidikan tersalurkan, dari tahun ke tahun.")}</p></div><a class="btn btn-white" href="{rel(src, out_path(lang, PAGES["transparency"][0]))}">{L("Financial report", "Laporan keuangan")}</a></div>
{disb_chart(lang)}
<div class="proof-mini split" style="margin-top:40px"><div><h3 style="margin:0 0 8px">{L("Proof on the ground", "Bukti di lapangan")}</h3><p class="muted" style="margin:0">{L("Examples from 2019–2021: each child holds a sign showing the total support they received that school year, including living and health support.", "Contoh 2019–2021: setiap anak memegang papan berisi total bantuan yang diterima pada tahun ajaran itu, termasuk biaya hidup dan kesehatan.")}</p></div>
<div class="pm-grid">{"".join(f'<img src="{rel(src, "assets/img/proof/" + f + ".jpg")}" alt="{L("Scholarship disbursement record", "Bukti penyaluran beasiswa")} {n}, {a}" loading="lazy">' for f, n, y, a in PROOF[:4])}</div></div>
<p style="margin-top:8px"><a href="{rel(src, out_path(lang, "child-protection.html"))}">{L("How we protect children’s identity and safety →", "Cara kami melindungi identitas dan keamanan anak →")}</a></p>
</div></section>
<section class="sec soft"><div class="wrap">
<h2 style="color:var(--ink)">{L("Reports", "Laporan")}</h2>
<div class="grid g3 reps" style="margin-top:20px">
<a class="card rep" href="https://www.canva.com/design/DAF3nuHUElw/vzxeE_MS-rJBrw8uiyXrCg/view" target="_blank" rel="noopener"><img src="{rel(src, "assets/img/impact-report.jpg")}" alt="" loading="lazy"><b>Impact Report 2023</b><span class="muted">{L("Programme results and stories (Indonesian)", "Hasil program dan kisah anak")}</span></a>
<a class="card rep" href="{rel(src, FIN_PDF)}" download><span class="rep-ic">PDF</span><b>{L("2025 Financial Report", "Laporan Keuangan 2025")}</b><span class="muted">{L("Full annual report", "Laporan tahunan lengkap")}</span></a>
<a class="card rep" href="{rel(src, FIN_PDF26)}" download><span class="rep-ic">PDF</span><b>{L("2026 Financial Report – interim", "Laporan Keuangan 2026 – sementara")}</b><span class="muted">{L("January–November 2026", "Januari–November 2026")}</span></a>
</div></div></section>
<section class="sec"><div class="wrap"><div class="cta-band">
<div><h2>{L("Help more children go back to school", "Bantu lebih banyak anak kembali bersekolah")}</h2><p>{L("Three children are waiting for a Kakak Visioner right now.", "Saat ini ada tiga adik yang sedang menunggu Kakak Visioner.")}</p></div>
<div class="row" style="gap:12px"><a class="btn btn-pink" href="{rel(src, out_path(lang, PAGES["kakak"][0]))}#waiting">{L("Meet the children", "Kenali adik-adik")}</a><a class="btn btn-white" href="{rel(src, out_path(lang, PAGES["transparency"][0]))}">{L("Transparency", "Transparansi")}</a></div>
</div></div></section>''')


def p_collab(lang, src, alt):
    L = lambda en, idn: en if lang == "en" else idn
    A = lambda k: rel(src, out_path(lang, PAGES[k][0]))
    return dict(
        title=L("Collaborations · Rumah Visioner", "Kolaborasi · Rumah Visioner"),
        desc=L("Government institutions, foundations, companies and communities partnering with Rumah Visioner to end school dropouts.", "Lembaga pemerintah, yayasan, perusahaan, dan komunitas yang bermitra dengan Rumah Visioner untuk mengakhiri putus sekolah."),
        og="lets-collaborate.jpg",
        body=f'''{ptitle(L("Collaborations", "Kolaborasi"))}
{banner(src, "lets-collaborate.jpg", L("Beneficiaries and volunteers gathering around a table", "Anak dampingan dan relawan berkumpul"), L("Trusted Partners in Creating Educational Impact", "Mitra Tepercaya dalam Menciptakan Dampak Pendidikan"), L("Together with government institutions, foundations, companies, and community organizations.", "Bersama lembaga pemerintah, yayasan, perusahaan, dan komunitas."))}
<section class="sec"><div class="wrap">
<h2>{L("Trusted Partners in Creating Educational Impact", "Mitra Tepercaya dalam Menciptakan Dampak Pendidikan")}</h2>
<p class="lead">{L("Rumah Visioner collaborates with government institutions, foundations, companies, and community organizations to expand access to education and holistic support for drop out school children in Indonesia.", "Rumah Visioner berkolaborasi dengan lembaga pemerintah, yayasan, perusahaan, dan komunitas untuk memperluas akses pendidikan dan pendampingan menyeluruh bagi anak putus sekolah di Indonesia.")}</p>
<h3 style="margin:36px 0 20px">{L("Our Partners", "Mitra Kami")}</h3>{partners(src)}
</div></section>
<section class="sec soft"><div class="wrap split">
{quote(L("We are truly grateful to have collaborated with Rumah Visioner over the past three years. Sharing the same vision to advance education in Indonesia, Rumah Visioner has consistently demonstrated strong commitment and meaningful impact.", "Kami sungguh bersyukur dapat berkolaborasi dengan Rumah Visioner selama tiga tahun terakhir. Dengan visi yang sama untuk memajukan pendidikan Indonesia, Rumah Visioner konsisten menunjukkan komitmen yang kuat dan dampak yang bermakna."), "Ismail", L("Chairman of Permata Foundation · Partner 2019–2025", "Ketua Permata Foundation · Mitra 2019–2025"))}
<div><h2>{L("Let’s collaborate", "Mari berkolaborasi")}</h2><p class="lead">{L("CSR programs, collective scholarships, campaigns, research, or volunteering: tell us what you have in mind.", "Program CSR, beasiswa kolektif, campaign, riset, atau kerelawanan: ceritakan rencana Anda.")}</p>
<div class="row">{wa_btn(L("Hello Rumah Visioner, I would like to discuss a collaboration.", "Halo Rumah Visioner, saya ingin berdiskusi tentang kolaborasi."), L("Collaboration via WhatsApp", "Kolaborasi lewat WhatsApp"))}<a class="btn btn-line" href="{A("contact")}">{L("Contact form", "Formulir kontak")}</a></div></div>
</div></section>''')


def p_involved(lang, src, alt):
    L = lambda en, idn: en if lang == "en" else idn
    A = lambda k: rel(src, out_path(lang, PAGES[k][0]))
    return dict(
        title=L("Get Involved · Rumah Visioner", "Ikut Terlibat · Rumah Visioner"),
        desc=L("Collaborate with Rumah Visioner, sponsor a child as a Kakak Visioner, volunteer as a mentor, or refer an out-of-school child.", "Berkolaborasi dengan Rumah Visioner, jadi Kakak Visioner, menjadi mentor relawan, atau rekomendasikan anak putus sekolah."),
        og="aidah.jpg",
        body=f'''{ptitle(L("Get Involved", "Ikut Terlibat"))}
{banner(src, "aidah.jpg", L("Beneficiary A. holding her certificate", "Penerima A. memegang ijazah"), L("Get Involved", "Ikut Terlibat"), L("You can create lasting educational impact for children who need it most.", "Anda bisa menciptakan dampak pendidikan yang bertahan lama bagi anak-anak yang paling membutuhkan."))}
<section class="sec"><div class="wrap split" style="align-items:start">
<div><h2>{L("Collaboration with us", "Berkolaborasi dengan kami")}</h2>
{quote(L("We are truly grateful to have collaborated with Rumah Visioner over the past three years. Sharing the same vision to advance education in Indonesia, Rumah Visioner has consistently demonstrated strong commitment and meaningful impact. The team’s unity in driving the #IndonesiaTanpaPutusSekolah program is highly commendable. We hope Rumah Visioner continues to grow and create a broader positive impact in the future.", "Kami sungguh bersyukur dapat berkolaborasi dengan Rumah Visioner selama tiga tahun terakhir. Dengan visi yang sama untuk memajukan pendidikan Indonesia, Rumah Visioner konsisten menunjukkan komitmen yang kuat dan dampak yang bermakna. Kekompakan tim dalam menggerakkan program #IndonesiaTanpaPutusSekolah sangat patut diapresiasi. Semoga Rumah Visioner terus tumbuh dan menghadirkan dampak positif yang lebih luas."), "Ismail", L("Chairman of Permata Foundation · Partner 2019–2025", "Ketua Permata Foundation · Mitra 2019–2025"), "margin:20px 0 24px")}
{wa_btn(L("Hello Rumah Visioner, I would like to discuss a collaboration.", "Halo Rumah Visioner, saya ingin berdiskusi tentang kolaborasi."), L("Collaboration via WhatsApp", "Kolaborasi lewat WhatsApp"))}</div>
<div><h2>Kakak Visioner</h2>
<p>{L("The Kakak Visioner Program is a donor-based initiative by Rumah Visioner that supports dropout school children through comprehensive educational assistance and mentorship. Donors help fund education costs, learning materials, and examinations, while beneficiaries receive monthly mentoring and guidance both online and offline.", "Program Kakak Visioner adalah inisiatif berbasis donatur dari Rumah Visioner untuk mendampingi anak putus sekolah lewat bantuan pendidikan dan mentoring yang menyeluruh. Donatur membantu membiayai sekolah, perlengkapan belajar, dan ujian, sementara anak mendapat mentoring dan bimbingan bulanan secara daring maupun luring.")}</p>
<p>{L("For children who are no longer eligible for formal schooling, the program provides access to Package A, B, or C equivalency education, enabling them to earn high school certificates. Through this program, donors empower children to continue learning, develop essential skills, and build a better future.", "Bagi anak yang sudah tidak bisa kembali ke sekolah formal, program ini membuka akses ke pendidikan kesetaraan Paket A, B, atau C agar mereka bisa memperoleh ijazah. Lewat program ini, donatur membantu anak terus belajar, mengembangkan keterampilan penting, dan membangun masa depan yang lebih baik.")}</p>
<h3 style="color:var(--teal-d);margin-top:24px">{L("Donor (Kakak Visioner) Testimonial", "Testimoni Donatur (Kakak Visioner)")}</h3>
{quote(L("I initially joined the one-on-one sponsorship program because I wanted to support a child who was highly motivated to continue school but faced financial barriers. What truly impressed me was how transparent and communicative the process was. I was supported by a dedicated mentor who consistently shared monthly updates on K.’s progress.<br><br>Through this journey, I felt genuinely connected to his educational path. Seeing his growth and eventually celebrating his high school graduation was incredibly fulfilling. I am truly grateful to have been a small part of his journey.", "Awalnya saya ikut program sponsor one-on-one karena ingin membantu anak yang sangat ingin melanjutkan sekolah tetapi terkendala biaya. Yang paling berkesan adalah prosesnya yang transparan dan komunikatif. Saya didampingi mentor yang rutin mengabarkan perkembangan K. setiap bulan.<br><br>Lewat perjalanan ini, saya merasa benar-benar terhubung dengan pendidikannya. Melihat perkembangannya hingga akhirnya merayakan kelulusan SMA-nya adalah pengalaman yang sangat membahagiakan. Saya bersyukur bisa menjadi bagian kecil dari perjalanannya."), "Khalid", L("Kakak Visioner Sponsorship Program 2022–2025", "Program Sponsor Kakak Visioner 2022–2025"), "margin:16px 0 24px")}
<div class="row"><a class="btn btn-pink" href="{A("kakak")}">{L("I want to be a “Kakak Visioner”", "Saya ingin jadi “Kakak Visioner”")}</a></div></div>
</div></section>
<section class="sec soft"><div class="wrap grid g3">
<div class="card lb"><h3>{L("Volunteer as a mentor", "Jadi mentor relawan")}</h3><p class="muted">{L("Accompany a child’s learning journey, online or offline.", "Temani perjalanan belajar seorang anak, daring atau luring.")}</p><a href="{E(wa(L("Hello Rumah Visioner, I would like to volunteer as a mentor.", "Halo Rumah Visioner, saya ingin menjadi mentor relawan.")))}">{L("Ask via WhatsApp →", "Tanya lewat WhatsApp →")}</a></div>
<div class="card lb lb-sun"><h3>{L("Refer a child", "Rekomendasikan anak")}</h3><p class="muted">{L("Know an out-of-school child who wants to learn again? Let us know.", "Mengenal anak putus sekolah yang ingin belajar lagi? Kabari kami.")}</p><a href="{E(wa(L("Hello Rumah Visioner, I would like to refer an out-of-school child.", "Halo Rumah Visioner, saya ingin merekomendasikan anak putus sekolah.")))}">{L("Refer via WhatsApp →", "Rekomendasikan lewat WhatsApp →")}</a></div>
<div class="card lb lb-pink"><h3>{L("Spread the story", "Sebarkan ceritanya")}</h3><p class="muted">{L("Share our stories and follow", "Bagikan cerita kami dan ikuti")} <a href="{E(CFG["instagram"])}">@rumahvisioner</a>.</p><a href="{A("blog")}">{L("Read the blog →", "Baca blog →")}</a></div>
</div></section>''')


def donation_block(lang, src):
    L = lambda en, idn: en if lang == "en" else idn
    bank, num, name, qris = (CFG.get(k, "").strip() for k in ("donation_bank", "donation_account_number", "donation_account_name", "donation_qris_image"))
    if not (num or qris):
        return f'<div class="card lb" id="donate"><h3>{L("Payment details", "Rekening donasi")}</h3><p class="muted" style="margin:0">{L("After you register, our team will send the foundation’s official account details via WhatsApp.", "Setelah Anda mendaftar, tim kami akan mengirimkan rekening resmi yayasan lewat WhatsApp.")}</p></div>'
    acc = (f'<div class="acc"><span class="muted">{E(bank)}</span><b data-copy="{E(num)}">{E(num)}</b><span>a.n. {E(name)}</span>'
           f'<button class="btn btn-line btn-sm" type="button" data-copy-btn="{E(num)}">{L("Copy account number", "Salin nomor rekening")}</button></div>') if num else ""
    qr = f'<div class="qris"><a href="{rel(src, "assets/img/" + qris)}" target="_blank" rel="noopener"><img src="{rel(src, "assets/img/" + qris)}" alt="QRIS Rumah Visioner"></a><span class="muted">{L("Scan QRIS, or tap to enlarge", "Pindai QRIS, atau ketuk untuk memperbesar")}</span></div>' if qris else ""
    return f'<div class="card lb donate" id="donate"><h3>{L("Payment details", "Rekening donasi")}</h3><div class="donate-in">{acc}{qr}</div><p class="note" style="margin:14px 0 0">{L("Please send your transfer receipt via WhatsApp so we can confirm and record your support.", "Kirim bukti transfer lewat WhatsApp agar donasi Anda kami konfirmasi dan catat.")}</p></div>'


KIDS = [
    # key, name, age, grade (en, id), dream, quote, story, achievement, needs [(en, id, amount)], full, partial
    ("n", "Neisya", 16, ("Grade 10, vocational school", "Kelas 10 SMK"), ("Entrepreneur", "Pengusaha"),
     ("I want to make my parents happy and reach my dreams.", "Neisya ingin membahagiakan orang tua dan agar cita-cita tercapai."),
     ("Dropped out because her family could not afford school. Talented, polite and a critical thinker.", "Sempat putus sekolah karena keluarga tidak mampu membiayai. Berbakat, sopan, dan kritis dalam berpikir."),
     ("2nd place, Bogor City Pencak Silat Championship (2023)", "Juara 2 Kejuaraan Pencak Silat Tingkat Kota Bogor (2023)"),
     [("School fees (SPP)", "SPP", 220000), ("Enrolment fee instalment", "Cicilan uang pangkal", 355000), ("Routine mentoring", "Pembinaan rutin", 25000)], 600000, 200000),
    ("r", "Riani", 20, ("Grade 12, senior high school", "Kelas 12 SMA"), ("Prosecutor or lawyer", "Jaksa/pengacara"),
     ("Not everyone gets the chance to learn and chase their dreams, so I will make the most of it.", "Tak semua orang punya kesempatan belajar dan mengejar cita-cita, maka akan kujalani sebaik mungkin."),
     ("Left school to work and support her family during the pandemic, then joined the free equivalency programme (Kejar Paket) on her own initiative and is now back in formal school.", "Sempat berhenti sekolah untuk bekerja membantu keluarga saat pandemi. Atas inisiatif sendiri ia ikut Kejar Paket gratis, dan kini kembali ke sekolah formal."),
     ("Bogor City Youth Ambassador (2019)", "Duta Remaja Putri Kota Bogor (2019)"),
     [("School fees (SPP)", "SPP", 320000), ("Exams & other costs", "Ujian & biaya lain", 305000), ("Routine mentoring", "Pembinaan rutin", 25000)], 650000, 200000),
    ("a", "Arieal", 17, ("Grade 11, vocational school", "Kelas 11 SMK"), ("Soldier (TNI) and badminton athlete", "TNI & atlet badminton"),
     ("Determined to change my life and succeed.", "Tekad untuk merubah menjadi sukses."),
     ("Dropped out because his family could not afford the next level of school. Cheerful and easy to talk to; his father is his role model.", "Sempat putus sekolah karena keterbatasan biaya untuk lanjut ke jenjang berikutnya. Ceria dan mudah bergaul; ayahnya adalah idolanya."),
     ("2nd place, neighbourhood badminton tournament (2025)", "Juara 2 lomba badminton antar-RT (2025)"),
     [("School fees (SPP)", "SPP", 220000), ("Enrolment fee instalment", "Cicilan uang pangkal", 130000), ("Routine mentoring", "Pembinaan rutin", 50000)], 400000, 100000),
]


def rp(v, lang):
    s = f"{v:,}".replace(",", "." if lang == "id" else ",")
    return ("Rp" if lang == "id" else "IDR ") + s


def rpk(v, lang):
    return (f"Rp{v // 1000}rb" if lang == "id" else f"IDR {v // 1000}k")


def kid_cards(lang, src):
    L = lambda en, idn: en if lang == "en" else idn
    j = 0 if lang == "en" else 1
    out = []
    for k, name, age, grade, dream, q, story, ach, needs, full, part in KIDS:
        rows = "".join(f'<li><span>{n[j]}</span><b>{rp(n[2], lang)}</b></li>' for n in needs)
        out.append(
            f'<article class="card kid"><div class="kid-top"><img src="{rel(src, "assets/img/kv-" + k + ".jpg")}" alt="{L("Photo of", "Foto")} {name}" loading="lazy" width="480" height="480">'
            f'<div><h3>{name}</h3><p class="muted">{age} {L("years old", "tahun")} · {grade[j]}</p></div></div>'
            f'<p class="kid-dream">{L("Dream", "Cita-cita")}: <b>{dream[j]}</b></p><blockquote>“{q[j]}”</blockquote><p class="kid-story">{story[j]}</p><p class="kid-ach">🏅 {ach[j]}</p>'
            f'<div class="kid-need"><p>{L("Monthly need", "Kebutuhan per bulan")} <b>{rp(full, lang)}</b></p><ul>{rows}</ul></div>'
            f'<div class="kid-btns"><a class="btn btn-pink" href="#join" data-child="{name}" data-amt="{rp(full, "id")}">{L("Full support", "Dukung penuh")} · {rpk(full, lang)}{L("/mo", "/bln")}</a>'
            f'<a class="btn btn-line" href="#join" data-child="{name}" data-amt="{rp(part, "id")}">{L("Partial support", "Dukung sebagian")} · {rpk(part, lang)}{L("/mo", "/bln")}</a></div></article>')
    return "".join(out)


def p_kakak(lang, src, alt):
    L = lambda en, idn: en if lang == "en" else idn
    A = lambda k: rel(src, out_path(lang, PAGES[k][0]))
    opts = [("sponsor", L("Sponsor one child", "Sponsor satu anak"), L("One-on-one sponsorship with monthly mentor updates.", "Sponsor one-on-one dengan update bulanan dari mentor.")),
            ("monthly", L("Contribute monthly", "Donasi bulanan"), L("Any amount, pooled to support children in the program.", "Nominal bebas, dihimpun untuk anak-anak dalam program.")),
            ("group", L("Group or company", "Kelompok atau perusahaan"), L("Sponsor several children together.", "Sponsori beberapa anak sekaligus."))]
    radios = "".join(f'<label class="opt"><input type="radio" name="type" value="{E(t)}"{" checked" if i == 0 else ""}><span><b>{t}</b><span>{d}</span></span></label>' for i, (k, t, d) in enumerate(opts))
    return dict(
        title=L("Be a Kakak Visioner · Rumah Visioner", "Jadi Kakak Visioner · Rumah Visioner"),
        desc=L("Help an out-of-school child go back to school. 100% of your donation goes to the child you support, with no deductions, plus monthly updates from their mentor.", "Bantu anak putus sekolah kembali bersekolah. 100% donasi Anda untuk anak yang Anda dampingi, tanpa potongan, dengan update bulanan dari mentornya."),
        og="slide-deri.jpg",
        body=f'''{banner(src, "slide-deri.jpg", L("Beneficiary D. holding his certificate", "Penerima D. memegang ijazah"), L("Help an out-of-school child go back to school", "Bantu anak putus sekolah kembali bersekolah"), L("Become a Kakak Visioner. 100% of your donation goes to the education of the child you support, with no deductions, and their mentor updates you every month.", "Jadi Kakak Visioner. 100% donasi Anda untuk pendidikan anak yang Anda dampingi, tanpa potongan, dan mentornya mengabari perkembangannya setiap bulan."), tag="h1", extra=f'<div class="row" style="margin-top:22px"><a class="btn btn-pink" href="#join">{L("Join now", "Daftar sekarang")}</a><a class="btn btn-white" href="#how">{L("How it works", "Cara kerjanya")}</a></div>')}
<section class="sec" id="waiting"><div class="wrap">
<h2>{L("Children waiting for a Kakak Visioner", "Adik yang sedang menunggu Kakak Visioner")}</h2>
<p class="lead">{L("Neisya, Riani and Arieal currently need a regular donor to stay in school. Their photos are shared with the consent of the children and their parents or guardians.", "Neisya, Riani, dan Arieal sedang membutuhkan donatur rutin agar tetap bersekolah. Foto ditampilkan atas persetujuan adik dan orang tua/walinya.")}</p>
<div class="kids">{kid_cards(lang, src)}</div>
<p class="note" style="margin-top:14px">{L("Not ready to give monthly?", "Belum siap berdonasi rutin?")} <a href="#donate">{L("Give once via QRIS or bank transfer", "Donasi sekali lewat QRIS atau transfer")}</a>. {L("“Routine mentoring” covers the child’s regular mentoring activities.", "“Pembinaan rutin” adalah biaya kegiatan pendampingan rutin si adik.")}</p>
</div></section>
<section class="sec"><div class="wrap split" style="align-items:start">
<div><h2>{L("What is Kakak Visioner?", "Apa itu Kakak Visioner?")}</h2>
<p>{L("The Kakak Visioner Program is a donor-based initiative by Rumah Visioner that supports dropout school children through comprehensive educational assistance and mentorship.", "Program Kakak Visioner adalah inisiatif berbasis donatur dari Rumah Visioner untuk mendampingi anak putus sekolah lewat bantuan pendidikan dan mentoring yang menyeluruh.")}</p>
<p>{L("Donors help fund education costs, learning materials, and examinations, while beneficiaries receive monthly mentoring and guidance both online and offline. For children who are no longer eligible for formal schooling, the program provides access to Package A, B, or C equivalency education, enabling them to earn high school certificates.", "Donatur membantu membiayai sekolah, perlengkapan belajar, dan ujian, sementara anak mendapat mentoring dan bimbingan bulanan secara daring maupun luring. Bagi anak yang sudah tidak bisa kembali ke sekolah formal, program ini membuka akses ke pendidikan kesetaraan Paket A, B, atau C agar mereka bisa memperoleh ijazah.")}</p></div>
<div class="grid g2" style="gap:16px">
<div class="card lb lb-sun"><h3>{L("Education costs", "Biaya pendidikan")}</h3><p class="muted">{L("Tuition, exam fees, uniforms, books and transportation.", "SPP, ujian, seragam, buku, dan transportasi.")}</p></div>
<div class="card lb"><h3>{L("Monthly mentoring", "Mentoring bulanan")}</h3><p class="muted">{L("A dedicated mentor, online and offline.", "Mentor pribadi, daring dan luring.")}</p></div>
<div class="card lb lb-pink"><h3>{L("Package A, B, C", "Paket A, B, C")}</h3><p class="muted">{L("A path to a certificate for children past school age.", "Jalan menuju ijazah bagi anak yang melewati usia sekolah.")}</p></div>
<div class="card lb lb-red"><h3>{L("Monthly updates", "Update bulanan")}</h3><p class="muted">{L("Progress shared with you by the child’s mentor.", "Perkembangan anak dikabarkan langsung oleh mentornya.")}</p></div>
</div></div></section>
<section class="sec soft"><div class="wrap split proof-mini">
<div><h2>{L("Your donation reaches the child", "Donasi Anda sampai ke anak")}</h2>
<p class="lead">{L("Every scholarship payment is documented per child. Each child holds a sign showing the amount they received.", "Setiap penyaluran beasiswa kami dokumentasikan per anak, lengkap dengan papan nominal yang diterima.")}</p>
<p class="row" style="gap:10px 20px"><a href="{A("impact")}#accountability">{L("See all records →", "Lihat semua bukti →")}</a><a href="{A("transparency")}">{L("Financial report →", "Laporan keuangan →")}</a></p></div>
<div class="pm-grid">{"".join(f'<img src="{rel(src, "assets/img/proof/" + f + ".jpg")}" alt="{L("Scholarship disbursement record", "Bukti penyaluran beasiswa")} {n}, {a}" loading="lazy">' for f, n, y, a in PROOF[:4])}</div>
</div></section>
<section class="sec" id="how"><div class="wrap split" style="align-items:start">
<div><h2>{L("How it works", "Cara kerjanya")}</h2>
<ol class="steps">
<li><div><h3>{L("Register", "Daftar")}</h3><p class="muted">{L("Fill in the form. It opens a WhatsApp message to our team.", "Isi formulir. Formulir akan membuka pesan WhatsApp ke tim kami.")}</p></div></li>
<li><div><h3>{L("Meet your child’s story", "Kenali kisah anak yang Anda dampingi")}</h3><p class="muted">{L("Our team discusses the child you will support, the plan and your contribution.", "Tim kami menjelaskan anak yang akan Anda dampingi, rencananya, dan besaran kontribusi.")}</p></div></li>
<li><div><h3>{L("Give monthly", "Berdonasi rutin")}</h3><p class="muted">{L("Your full contribution goes to the child’s education, with no deductions.", "Seluruh kontribusi Anda dipakai untuk pendidikan anak, tanpa potongan.")}</p></div></li>
<li><div><h3>{L("Follow their progress", "Ikuti perkembangannya")}</h3><p class="muted">{L("Receive monthly updates from the child’s mentor, up to milestones like graduation.", "Terima update bulanan dari mentor, hingga momen penting seperti kelulusan.")}</p></div></li>
</ol>
{quote(L("What truly impressed me was how transparent and communicative the process was. I was supported by a dedicated mentor who consistently shared monthly updates on K.’s progress.", "Yang paling berkesan adalah prosesnya yang transparan dan komunikatif. Saya didampingi mentor yang rutin mengabarkan perkembangan K. setiap bulan."), "Khalid", L("Kakak Visioner Sponsorship Program 2022–2025", "Program Sponsor Kakak Visioner 2022–2025"), "margin-top:32px")}
</div>
<div>
<form class="card" id="join" data-form="kakak" novalidate style="scroll-margin-top:100px">
<div class="hp" aria-hidden="true"><label for="kv-web">Website</label><input id="kv-web" name="website" type="text" tabindex="-1" autocomplete="off"></div>
<h2 id="kv-title" style="font-size:26px">{L("Join as Kakak Visioner", "Daftar jadi Kakak Visioner")}</h2>
<p class="note" style="margin:-4px 0 14px">{L("Prefer a one-time gift?", "Ingin donasi sekali saja?")} <a href="#donate">{L("Use QRIS or bank transfer", "Pakai QRIS atau transfer")}</a></p><input type="hidden" name="child" value=""><p class="note picked" hidden style="margin:0 0 12px"></p><div class="opts" role="radiogroup" aria-labelledby="kv-title">{radios}</div>
<div class="field"><label for="kv-name">{L("Full name", "Nama lengkap")}</label><input id="kv-name" name="name" autocomplete="name" required></div>
<div class="field"><label for="kv-phone">{L("WhatsApp number", "Nomor WhatsApp")}</label><input id="kv-phone" name="phone" type="tel" inputmode="tel" autocomplete="tel" placeholder="08xx xxxx xxxx" required></div>
<div class="field"><label for="kv-city">{L("City (optional)", "Kota (opsional)")}</label><input id="kv-city" name="city" autocomplete="address-level2"></div>
<div class="field"><label for="kv-amount">{L("Planned monthly contribution (optional)", "Rencana donasi per bulan (opsional)")}</label><div class="chips" role="group" aria-label="{L("Suggested amounts", "Pilihan nominal")}">{"".join(f'<button type="button" class="chip" data-amt="{a}">{a}</button>' for a in ["Rp100.000", "Rp200.000", "Rp400.000", "Rp600.000"])}<button type="button" class="chip" data-amt="">{L("Other", "Lainnya")}</button></div><input id="kv-amount" name="amount" inputmode="numeric" placeholder="{L("e.g. Rp250,000", "mis. Rp250.000")}"><p class="note" style="margin:6px 0 0">{L("Each child’s full monthly need is listed on their card above. Partial support starts from IDR 100,000 a month.", "Kebutuhan penuh tiap adik tertera di kartunya di atas. Dukungan sebagian mulai Rp100.000 per bulan.")}</p></div>
<button class="btn btn-pink" type="submit" style="width:100%">{L("Send via WhatsApp", "Kirim lewat WhatsApp")}</button>
<p class="note" style="margin:12px 0 0">{L("Your details are sent to our team and recorded so we can follow up. They are never shared.", "Data Anda dikirim ke tim kami dan dicatat agar bisa kami tindak lanjuti. Data tidak akan dibagikan.")}</p>
<p class="note sent" hidden style="margin-top:8px">{L("WhatsApp did not open?", "WhatsApp tidak terbuka?")} <a href="#">{L("Click here to send the message", "Klik di sini untuk mengirim pesan")}</a>.</p>
</form>
<div style="margin-top:20px">{donation_block(lang, src)}</div>
</div>
</div></section>
<a class="kv-sticky btn btn-pink" href="#join">{L("Become a Kakak Visioner", "Jadi Kakak Visioner")}</a>
<section class="sec soft"><div class="wrap faq" style="max-width:820px">
<h2>{L("Frequently asked questions", "Pertanyaan umum")}</h2>
<details><summary>{L("Is any of my donation used for operating costs?", "Apakah donasi saya dipotong untuk biaya operasional?")}</summary><p>{L("No. 100% of your Kakak Visioner donation goes to the education of the child you support.", "Tidak. 100% donasi Kakak Visioner dipakai untuk pendidikan anak yang Anda dampingi.")} <a href="{A("transparency")}">{L("See our financial report", "Lihat laporan keuangan kami")}</a>.</p></details>
<details><summary>{L("How long does sponsorship last?", "Berapa lama saya mendampingi?")}</summary><p>{L("On average, we support each child for about 2.9 years. Our team will discuss the plan for your child when you register.", "Rata-rata kami mendampingi setiap anak sekitar 2,9 tahun. Rencana untuk anak yang Anda dampingi akan dibahas tim kami saat pendaftaran.")}</p></details>
<details><summary>{L("Can I give a one-time donation instead?", "Bisakah saya berdonasi sekali saja?")}</summary><p>{L("Yes.", "Bisa.")} <a href="{E(wa(L("Hello Rumah Visioner, I would like to make a one-time donation.", "Halo Rumah Visioner, saya ingin berdonasi satu kali.")))}">{L("Contact us via WhatsApp", "Hubungi kami lewat WhatsApp")}</a> {L("and our team will share the details.", "dan tim kami akan mengirimkan detailnya.")}</p></details>
<details><summary>{L("How do I know my support reaches the child?", "Bagaimana saya tahu donasi sampai ke anak?")}</summary><p>{L("Your child’s mentor shares monthly updates, and we document every scholarship disbursement per child per school year.", "Mentor anak mengirim kabar setiap bulan, dan setiap penyaluran beasiswa kami dokumentasikan per anak per tahun ajaran.")} <a href="{A("impact")}#accountability">{L("See our accountability records", "Lihat bukti akuntabilitas kami")}</a>.</p></details>
<details><summary>{L("Can I meet or contact the child directly?", "Bolehkah saya bertemu atau menghubungi anak secara langsung?")}</summary><p>{L("To protect the children, all contact goes through their mentor and our team. We can arrange meetings at Rumah Visioner activities.", "Demi perlindungan anak, semua komunikasi dilakukan melalui mentor dan tim kami. Pertemuan bisa kami atur dalam kegiatan Rumah Visioner.")} <a href="{A("protect")}">{L("Read our child protection commitment", "Baca komitmen perlindungan anak kami")}</a>.</p></details>
<details><summary>{L("Is Rumah Visioner a legal entity?", "Apakah Rumah Visioner berbadan hukum?")}</summary><p>{L("Yes. Rumah Visioner operates under Lentera Visioner Indonesia Foundation, registered under a decree of the Ministry of Law and Human Rights of the Republic of Indonesia in 2022.", "Ya. Rumah Visioner bernaung di bawah Yayasan Lentera Visioner Indonesia yang terdaftar melalui Surat Keputusan Kementerian Hukum dan HAM RI pada 2022.")} <a href="{A("transparency")}">{L("See our legal documents", "Lihat legalitas kami")}</a>.</p></details>
<details><summary>{L("Can my company sponsor several children?", "Bisakah perusahaan saya mensponsori beberapa anak?")}</summary><p>{L("Yes. Choose “Group or company” in the form, or see", "Bisa. Pilih “Kelompok atau perusahaan” di formulir, atau lihat halaman")} <a href="{A("collab")}">{L("Collaborations", "Kolaborasi")}</a>.</p></details>
</div></section>''')


def p_blog(lang, src, alt):
    L = lambda en, idn: en if lang == "en" else idn
    used = [c for c in CATS if any(p["cat"] == c for p in POSTS[lang])]
    chips = f'<button class="chip" type="button" data-c="all" aria-pressed="true">{L("All", "Semua")}</button>' + "".join(
        f'<button class="chip" type="button" data-c="{c}" aria-pressed="false">{CATS[c][0 if lang == "en" else 1]}</button>' for c in used)
    n = len(POSTS[lang])
    return dict(
        title=L("Blog: Stories and News · Rumah Visioner", "Blog: Cerita dan Kabar · Rumah Visioner"),
        desc=L("Stories of the children we support, news from our activities, and insights on out-of-school children in Indonesia, from Rumah Visioner.",
               "Cerita anak dampingan, kabar kegiatan, dan wawasan tentang anak putus sekolah di Indonesia, dari tim Rumah Visioner."),
        body=f'''{ptitle("Blog")}
<section class="sec" style="padding-top:12px"><div class="wrap">
<p class="lead">{L("Insights, updates, and impactful stories from Rumah Visioner.", "Cerita, kabar kegiatan, dan wawasan dari Rumah Visioner.")}</p>
<div class="row" style="justify-content:space-between;margin:24px 0 10px">
<div class="chips" id="chips" role="group" aria-label="{L("Categories", "Kategori")}">{chips}</div>
<div style="flex:1 1 240px;max-width:340px"><label for="search" class="skip">{L("Search posts", "Cari tulisan")}</label><input id="search" type="search" placeholder="{L("Search posts…", "Cari tulisan…")}" autocomplete="off"></div>
</div>
<p class="muted" id="count" aria-live="polite" style="font-size:14px" data-one="{L("post", "tulisan")}" data-many="{L("posts", "tulisan")}">{n} {L("posts" if n != 1 else "post", "tulisan")}</p>
<div class="grid g3" id="post-list">{"".join(card(p, lang, src) for p in POSTS[lang])}<div class="empty" hidden>{L("No posts match your search yet.", "Belum ada tulisan yang cocok.")}</div></div>
</div></section>
<section class="sec soft"><div class="wrap split">
<div><h2>{L("Have a story with Rumah Visioner?", "Punya cerita bersama Rumah Visioner?")}</h2><p class="lead">{L("Mentors, volunteers, alumni and families: send us your story. We edit it with you and ask for consent before publishing.", "Mentor, relawan, alumni, dan keluarga: kirimkan ceritamu. Kami sunting bersama dan meminta izin sebelum terbit.")}</p></div>
<div>{wa_btn(L("Hello Rumah Visioner, I would like to share a story for the blog.", "Halo Rumah Visioner, saya ingin mengirim cerita untuk blog."), L("Send your story via WhatsApp", "Kirim cerita lewat WhatsApp"))}</div>
</div></section>''')


def p_post(lang, src, alt, p):
    L = lambda en, idn: en if lang == "en" else idn
    en, idn, cls = CATS.get(p["cat"], CATS["news"])
    more = [q for q in POSTS[lang] if q["slug"] != p["slug"]][:3]
    url = SITE + "/" + src
    from urllib.parse import quote as q
    img = (f'<div class="hero-img"><img src="{rel(src, "assets/img/" + p["image"])}" alt="" sizes="(max-width:760px) 100vw, 760px" style="object-position:{E(p.get("focus", "center 30%"))}"></div>') if p.get("image") else ""
    return dict(
        # Search results cut titles at about 60 characters, so long titles go without the site name
        title=p["title"] + (" · Rumah Visioner" if len(p["title"]) <= 44 else ""), desc=p.get("excerpt", ""), og=p.get("image") or "rv-full-team.jpg",
        body=f'''<section class="sec" style="padding-top:32px"><div class="wrap">
<article class="article"><p><a href="{rel(src, out_path(lang, "blog.html"))}">← {L("Back to Blog", "Kembali ke Blog")}</a></p>
<span class="kat {cls}">{E(en if lang == "en" else idn)}</span>
<h1 style="margin-top:14px;font-size:clamp(24px,4vw,42px)">{E(p["title"])}</h1>
<p class="muted" style="font-size:15px">{E(p.get("author", ""))} · <time datetime="{E(p.get("date", ""))}">{fmt_date(p.get("date", ""), lang)}</time></p>
{img}
{md(p["body"])}
<div class="row" style="margin-top:28px"><a class="btn btn-wa btn-sm" href="https://wa.me/?text={q(p["title"] + " " + url)}">{WA_SVG}{L("Share on WhatsApp", "Bagikan ke WhatsApp")}</a><button class="btn btn-line btn-sm" type="button" data-copy-btn="{E(url)}">{L("Copy link", "Salin tautan")}</button></div>
</article>
{('<div style="margin-top:64px"><h2>' + L("Read more", "Baca juga") + '</h2><div class="grid g3">' + "".join(card(x, lang, src) for x in more) + "</div></div>") if more else ""}
</div></section>
<section class="sec soft center"><div class="wrap"><h2>{L("Help write the next story", "Ikut menulis cerita berikutnya")}</h2><p class="lead" style="margin:0 auto 24px">{L("Sponsor a child as a Kakak Visioner.", "Dampingi satu anak sebagai Kakak Visioner.")}</p><a class="btn btn-pink" href="{rel(src, out_path(lang, "kakak-visioner.html"))}">{L("Be a Kakak Visioner", "Jadi Kakak Visioner")}</a></div></section>''')


def p_contact(lang, src, alt):
    L = lambda en, idn: en if lang == "en" else idn
    topics = [L("Partnership / CSR", "Kemitraan / CSR"), L("Kakak Visioner sponsorship", "Sponsor Kakak Visioner"), L("Volunteering as a mentor", "Menjadi mentor relawan"), L("Referring a child", "Merekomendasikan anak"), L("Media", "Media"), L("Other", "Lainnya")]
    return dict(
        title=L("Contact Us · Rumah Visioner", "Kontak · Rumah Visioner"),
        desc=L("Contact Rumah Visioner for partnerships, Kakak Visioner sponsorship, volunteering or referring an out-of-school child.", "Hubungi Rumah Visioner untuk kemitraan, sponsor Kakak Visioner, kerelawanan, atau merekomendasikan anak putus sekolah."),
        og="lets-collaborate.jpg",
        body=f'''{ptitle(L("Contact Us", "Kontak"))}
{banner(src, "lets-collaborate.jpg", L("Beneficiaries and volunteers gathering around a table", "Anak dampingan dan relawan berkumpul"), L("Let’s Collaborate", "Mari Berkolaborasi"), L("Together, we can end school dropouts in Indonesia and create meaningful educational impact for children.", "Bersama, kita bisa mengakhiri putus sekolah di Indonesia dan menciptakan dampak pendidikan yang bermakna bagi anak-anak."), extra='<div class="row" style="justify-content:center;margin-top:22px">' + wa_btn(L("Hello Rumah Visioner, I would like to get in touch.", "Halo Rumah Visioner, saya ingin menghubungi tim."), L("Contact Us", "Hubungi Kami")) + "</div>")}
<section class="sec soft"><div class="wrap grid g3">
<div><h3>{L("About Rumah Visioner", "Tentang Rumah Visioner")}</h3><p class="muted">{L("Rumah Visioner is a non-profit organization committed to supporting dropout school children in Indonesia through holistic education assistance, mentorship, and family-based support systems.", "Rumah Visioner adalah organisasi nirlaba yang mendampingi anak putus sekolah di Indonesia lewat bantuan pendidikan menyeluruh, mentoring, dan dukungan berbasis keluarga.")}</p></div>
<div><h3>{L("Contact Us", "Kontak")}</h3><p class="muted">Email: <a href="mailto:{E(CFG["email"])}">{E(CFG["email"])}</a><br>WhatsApp: <a href="{E(wa("Hello Rumah Visioner" if lang == "en" else "Halo Rumah Visioner"))}">{E(CFG["whatsapp_display"])}</a><br>Instagram: <a href="{E(CFG["instagram"])}">@rumahvisioner</a><br>Website: rumahvisioner.org</p></div>
<div><h3>{L("Address", "Alamat")}</h3><p class="muted">{L("Bogor, West Java, Indonesia", "Bogor, Jawa Barat, Indonesia")}</p></div>
</div></section>
<section class="sec"><div class="wrap split" style="align-items:start">
<div><h2>{L("Send us a message", "Kirim pesan")}</h2><p class="lead">{L("For partnerships, volunteering, media, donations or referring a child. The form opens a WhatsApp chat with our team.", "Untuk kemitraan, kerelawanan, media, donasi, atau merekomendasikan anak. Formulir akan membuka chat WhatsApp dengan tim kami.")}</p></div>
<form class="card" id="contact-form" data-form="contact" novalidate>
<div class="hp" aria-hidden="true"><label for="ct-web">Website</label><input id="ct-web" name="website" type="text" tabindex="-1" autocomplete="off"></div>
<div class="field"><label for="c-name">{L("Name or organization", "Nama atau lembaga")}</label><input id="c-name" name="name" autocomplete="name" required></div>
<div class="field"><label for="c-phone">{L("WhatsApp or email (optional)", "WhatsApp atau email (opsional)")}</label><input id="c-phone" name="phone" autocomplete="tel"></div>
<div class="field"><label for="c-topic">{L("Topic", "Topik")}</label><select id="c-topic" name="topic">{"".join("<option>" + t + "</option>" for t in topics)}</select></div>
<div class="field"><label for="c-msg">{L("Message", "Pesan")}</label><textarea id="c-msg" name="message" required></textarea></div>
<button class="btn btn-pink" type="submit">{L("Send via WhatsApp", "Kirim lewat WhatsApp")}</button>
<p class="note sent" hidden style="margin-top:10px">{L("WhatsApp did not open?", "WhatsApp tidak terbuka?")} <a href="#">{L("Click here", "Klik di sini")}</a>.</p>
</form></div></section>''')


def p_protect(lang, src, alt):
    L = lambda en, idn: en if lang == "en" else idn
    off_wa = "https://wa.me/" + CFG["safeguarding_whatsapp"] + "?text=" + __import__("urllib.parse").parse.quote(
        L("Hello, I would like to report a child protection concern at Rumah Visioner.", "Halo, saya ingin melaporkan kekhawatiran terkait perlindungan anak di Rumah Visioner."))
    role = CFG["safeguarding_role_en"] if lang == "en" else CFG["safeguarding_role_id"]
    commits = [
        ("lb", L("The child’s best interests come first", "Kepentingan terbaik anak diutamakan"),
         L("Every decision about programs, mentoring, activities and publications puts the child’s safety and well-being first.", "Setiap keputusan tentang program, mentoring, kegiatan, dan publikasi mengutamakan keselamatan dan kesejahteraan anak.")),
        ("lb lb-sun", L("No tolerance for harm", "Tanpa toleransi terhadap kekerasan"),
         L("We do not tolerate any form of physical, psychological or sexual violence, exploitation, neglect or bullying, by anyone involved with Rumah Visioner.", "Kami tidak menoleransi kekerasan fisik, psikis, maupun seksual, eksploitasi, penelantaran, atau perundungan dalam bentuk apa pun, oleh siapa pun yang terlibat di Rumah Visioner.")),
        ("lb lb-pink", L("Consent before publication", "Izin sebelum publikasi"),
         L("Photos, videos and stories of a child are published only with the consent of the child and their parent or guardian. Consent can be withdrawn at any time, and we will take the content down.", "Foto, video, dan cerita anak hanya dipublikasikan dengan izin anak dan orang tua atau walinya. Izin dapat ditarik kapan saja, dan kontennya akan kami turunkan.")),
        ("lb lb-red", L("Privacy of identity and data", "Privasi identitas dan data"),
         L("A child’s full name appears only in blog stories they agreed to. Elsewhere we use initials. Addresses, schools and family circumstances are never published, and personal data is not shared with donors or partners without consent.", "Nama lengkap anak hanya muncul di cerita blog yang sudah disetujui. Di bagian lain kami memakai inisial. Alamat, sekolah, dan kondisi keluarga tidak pernah dipublikasikan, dan data pribadi tidak dibagikan ke donatur atau mitra tanpa izin.")),
        ("lb", L("Safe mentoring", "Mentoring yang aman"),
         L("Mentors, volunteers and staff agree to our child protection code of conduct before working with children, and communicate with them in ways that are appropriate and accountable.", "Mentor, relawan, dan pengurus menyetujui kode etik perlindungan anak sebelum bekerja dengan anak, serta berkomunikasi dengan anak secara pantas dan dapat dipertanggungjawabkan.")),
        ("lb lb-sun", L("Every concern is followed up", "Setiap laporan ditindaklanjuti"),
         L("Reports are handled confidentially, including reports about our own team. Where a child may be at risk, we involve the authorities.", "Laporan ditangani secara rahasia, termasuk laporan tentang tim kami sendiri. Bila anak berpotensi dalam bahaya, kami melibatkan pihak berwenang.")),
    ]
    cards = "".join(f'<div class="card {c}"><h3>{t}</h3><p class="muted">{d}</p></div>' for c, t, d in commits)
    asks = [
        L("Please contact the children through their mentor or our team, not directly.", "Hubungi anak melalui mentor atau tim kami, tidak secara langsung."),
        L("Do not publish or share children’s photos, names or stories without our approval.", "Jangan memublikasikan atau membagikan foto, nama, atau cerita anak tanpa persetujuan kami."),
        L("Give gifts or personal support through Rumah Visioner, not privately.", "Salurkan hadiah atau bantuan pribadi melalui Rumah Visioner, bukan secara pribadi."),
        L("During activities, stay with a member of our team and follow their guidance.", "Saat kegiatan, tetap bersama tim kami dan ikuti arahan mereka."),
    ]
    return dict(
        title=L("Child Protection · Rumah Visioner", "Perlindungan Anak · Rumah Visioner"),
        desc=L("Rumah Visioner’s commitment to keeping children safe: consent, privacy, safe mentoring, and how to report a concern.", "Komitmen Rumah Visioner menjaga keamanan anak: izin, privasi, mentoring yang aman, dan cara melaporkan kekhawatiran."),
        og="kelas-mentoring.jpg",
        body=f'''{ptitle(L("Child Protection", "Perlindungan Anak"))}
<section class="sec" style="padding-top:12px"><div class="wrap split" style="align-items:start">
<div><h2>{L("Every child we support has the right to be safe", "Setiap anak dampingan berhak merasa aman")}</h2>
<p class="lead">{L("Children come to Rumah Visioner at a vulnerable point in their lives. Keeping them safe, physically, emotionally and online, is the foundation of everything we do.", "Anak-anak datang ke Rumah Visioner di masa yang rentan dalam hidup mereka. Menjaga keamanan mereka, secara fisik, emosional, maupun di ranah daring, adalah dasar dari semua yang kami kerjakan.")}</p>
<p class="muted">{L("This page summarizes the Rumah Visioner child protection policy. The full document is available on request.", "Halaman ini merangkum kebijakan perlindungan anak Rumah Visioner. Dokumen lengkapnya tersedia bila diminta.")}</p></div>
<div class="card lb lb-pink" id="report" style="scroll-margin-top:100px"><h3>{L("Report a concern", "Laporkan kekhawatiran")}</h3>
<p class="muted">{L("Anyone can report: a child, a parent, a mentor, a donor or a member of the public. You do not need proof, only a concern.", "Siapa pun bisa melapor: anak, orang tua, mentor, donatur, atau masyarakat umum. Anda tidak perlu bukti, cukup kekhawatiran.")}</p>
<p style="margin:0 0 4px"><b>{E(CFG["safeguarding_officer"])}</b></p>
<p class="muted" style="margin:0 0 14px">{E(role)} · {L("Child protection focal point", "Penanggung jawab perlindungan anak")}<br>WhatsApp: {E(CFG["safeguarding_whatsapp_display"])}<br>Email: <a href="mailto:{E(CFG["email"])}">{E(CFG["email"])}</a></p>
<a class="btn btn-wa" href="{E(off_wa)}">{WA_SVG}{L("Report via WhatsApp", "Lapor lewat WhatsApp")}</a>
<p class="note" style="margin:12px 0 0">{L("Your report is kept confidential.", "Laporan Anda dijaga kerahasiaannya.")}</p></div>
</div></section>
<section class="sec soft"><div class="wrap">
<h2>{L("Our commitments", "Komitmen kami")}</h2>
<div class="grid g3" style="margin-top:24px">{cards}</div>
</div></section>
<section class="sec"><div class="wrap split" style="align-items:start">
<div><h2>{L("What we ask of donors, partners and visitors", "Yang kami minta dari donatur, mitra, dan tamu")}</h2>
<ul class="muted" style="padding-left:20px">{"".join("<li style=\'margin-bottom:8px\'>" + a + "</li>" for a in asks)}</ul></div>
<div class="card lb lb-red"><h3>{L("If a child is in danger right now", "Jika anak sedang dalam bahaya")}</h3>
<p class="muted">{L("Contact the authorities immediately, then let us know.", "Segera hubungi pihak berwenang, lalu kabari kami.")}</p>
<ul class="muted" style="padding-left:20px;margin:0">
<li><b>SAPA 129</b> (KemenPPPA): {L("call", "telepon")} 129, WhatsApp 08111-129-129, <a href="https://laporsapa129.kemenpppa.go.id">laporsapa129.kemenpppa.go.id</a></li>
<li><b>KPAI</b>: WhatsApp 0811-1002-7727</li>
<li>{L("Emergency", "Darurat")}: 112</li></ul></div>
</div></section>''')


def started(v, lang):
    if not v:
        return ""
    if len(v) == 4:
        return f"Started around {v}" if lang == "en" else f"Dimulai sekitar {v}"
    y, m = int(v[:4]), int(v[5:7])
    return f"Started {MONTHS_EN[m - 1]} {y}" if lang == "en" else f"Dimulai {MONTHS_ID[m - 1]} {y}"


CHECK_SVG = '<svg class="vf" viewBox="0 0 24 24" aria-label="verified"><circle cx="12" cy="12" r="10" fill="#1d9bf0"/><path d="M7 12.5l3.2 3L17 9" fill="none" stroke="#fff" stroke-width="2.4"/></svg>'


def campaign_card(c, lang, src):
    L = lambda en, idn: en if lang == "en" else idn
    raised = (f'<div><span class="muted">{L("Raised", "Terkumpul")}</span><b>{E(c["raised"])}</b></div>' if c.get("raised")
              else f'<div><span class="muted">{L("Raised", "Terkumpul")}</span><b class="na">{L("See on", "Lihat di")} {E(c["platform"])}</b></div>')
    return (f'''<a class="kcard" href="{E(c["url"])}" target="_blank" rel="noopener">
<div class="kimg"><img src="{rel(src, "assets/img/" + c["image"])}" alt="{E(c["title"])}" loading="lazy"><span class="kplat">{E(c["platform"])}</span></div>
<div class="kbody"><h3>{E(c["title"])}</h3>
<p class="korg">{E(c["organizer"])} {CHECK_SVG}</p>
<p class="kdate">{started(c.get("start", ""), lang)}</p>
<div class="kbar"><i></i></div>
<div class="kstat">{raised}<div class="r"><span class="muted">Status</span><b>{L("Completed", "Selesai")}</b></div></div></div></a>''')


def p_campaign(lang, src, alt):
    L = lambda en, idn: en if lang == "en" else idn
    A = lambda k: rel(src, out_path(lang, PAGES[k][0]))
    camps = sorted(CFG.get("campaigns", []), key=lambda c: c.get("start", ""), reverse=True)  # newest first

    platforms = sorted({c["platform"] for c in camps})
    ext = '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M14 4h6v6M20 4l-9 9M19 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1h5"/></svg>'
    borders = ["lb", "lb lb-sun", "lb lb-pink", "lb lb-red"]
    cards = "".join(campaign_card(c, lang, src) for c in camps)
    return dict(
        title=L("Our Campaign · Rumah Visioner", "Campaign · Rumah Visioner"),
        desc=L("Fundraising campaigns Rumah Visioner has run to help out-of-school children back to education.", "Campaign penggalangan dana yang pernah dijalankan Rumah Visioner untuk membantu anak putus sekolah kembali belajar."),
        og="kelas-mentoring.jpg",
        body=f'''{ptitle(L("Our Campaign", "Campaign"))}
{banner(src, "kelas-mentoring.jpg", L("A Rumah Visioner mentoring class", "Kelas mentoring Rumah Visioner"), L("Every campaign is a child’s story", "Setiap campaign adalah kisah seorang anak"), L("Since 2017 we have told the stories of children we support to raise funds for their education and their families.", "Sejak 2017 kami mengangkat kisah anak-anak dampingan untuk menggalang dana bagi pendidikan dan keluarga mereka."))}
<section class="sec"><div class="wrap">
<div class="row" style="justify-content:space-between;align-items:flex-end;margin-bottom:24px">
<div><h2 style="margin:0">{L("Campaigns we have run", "Campaign yang pernah kami jalankan")}</h2>
<p class="muted" style="margin:6px 0 0">{len(camps)} {L("campaigns", "campaign")} · {", ".join(platforms)}</p></div></div>
<div class="kgrid">{cards}</div>
<p class="note" style="margin-top:20px">{L("Campaign pages are managed by each platform. Click a card to read the full story.", "Halaman campaign dikelola oleh masing-masing platform. Klik kartu untuk membaca kisah lengkapnya.")}</p>
</div></section>
<section class="sec soft"><div class="wrap center">
<h2>{L("Prefer steady, long-term support?", "Ingin mendukung secara rutin dan jangka panjang?")}</h2>
<p class="lead" style="margin:0 auto 22px">{L("Campaigns help in urgent moments. Monthly Kakak Visioner support lets us stay with a child until they finish.", "Campaign membantu di saat mendesak. Dukungan bulanan Kakak Visioner membuat kami bisa menemani anak sampai tuntas.")}</p>
<div class="row" style="justify-content:center"><a class="btn btn-pink" href="{A("kakak")}">{L("Be a Kakak Visioner", "Jadi Kakak Visioner")}</a><a class="btn btn-line" href="{A("blog")}">{L("Read their stories", "Baca kisah mereka")}</a></div>
</div></section>''')


FIN_PDF = "assets/docs/laporan-keuangan-2025.pdf"
FIN_PDF26 = "assets/docs/laporan-keuangan-2026-sementara.pdf"


def fin_bars(rows, lang):
    """rows: (en, id, value) or (en, id, value, [(css colour, part), ...]) for a bar split by cost group."""
    top = max(r[2] for r in rows)
    total = sum(r[2] for r in rows)
    out = []
    for r in rows:
        en, idn, v = r[:3]
        segs = r[3] if len(r) > 3 else [("var(--teal-d)", v)]
        fill = "".join(f'<div style="width:{part / top * 100:.1f}%;background:{c}"></div>' for c, part in segs)
        jt = f"Rp{v / 1e6:.1f} jt".replace(".", ",") if lang == "id" else f"IDR {v / 1e6:.1f} mn"
        out.append(f'<div class="fbar"><div>{en if lang == "en" else idn}</div><div class="ft">{fill}</div>'
                   f'<div class="fv">{jt} <span>{round(v / total * 100)}%</span></div></div>')
    return "".join(out)


def p_transparency(lang, src, alt):
    L = lambda en, idn: en if lang == "en" else idn
    use = [("Paid to schools (tuition, re-enrolment, exams)", "Dibayar ke sekolah (SPP, daftar ulang, ujian)", 24359999),
           ("Student transport (school, study sessions, internships)", "Transportasi siswa (sekolah, KBM, PKL)", 8769000),
           ("Uniforms, stationery, data & university applications", "Seragam, ATK, kuota & daftar kuliah", 4468000),
           ("Activities & campaigns (MicroFilm, FERBI, Hardiknas, Kakak Asuh)", "Kegiatan & kampanye (MicroFilm, FERBI, Hardiknas, kakak asuh)", 3921027, [("var(--teal-d)", 525000), ("var(--pink)", 3396027)]),
           ("Website, design & promotion", "Website, desain & promosi", 3758920, [("var(--pink)", 3758920)]),
           ("Foundation legal costs (notary & meetings)", "Legalitas yayasan (notaris & rapat)", 3521700, [("var(--muted)", 3521700)]),
           ("Bank & document fees", "Admin bank & dokumen", 427100, [("var(--muted)", 427100)])]
    srcs = [("Project MicroFilm competition prize", "Hadiah kompetisi Project MicroFilm", 33000000),
            ("Individual donations", "Donasi perorangan", 11316500),
            ("Board member donations", "Donasi pengurus", 4101000),
            ("Kitabisa crowdfunding", "Crowdfunding Kitabisa", 3175000),
            ("Partner institutions (scholarship)", "Lembaga mitra (beasiswa)", 2400000),
            ("Content promotion services", "Jasa promosi konten", 300000)]
    kpis = [(L("IDR 54.3 mn", "Rp54,3 jt"), L("Funds received, 2025–2026", "Dana diterima 2025–2026")),
            (L("IDR 49.2 mn", "Rp49,2 jt"), L("Funds spent, 2025–2026", "Dana disalurkan 2025–2026")),
            ("77%", L("Directly for out-of-school children’s education", "Langsung untuk pendidikan anak putus sekolah")),
            (L("IDR 12.1 mn", "Rp12,1 jt"), L("Cash & bank balance, 30 Nov 2026", "Saldo kas & bank 30 Nov 2026"))]
    kp = "".join(f'<div class="fkpi"><b>{a}</b><span>{b}</span></div>' for a, b in kpis)
    return dict(
        title=L("Transparency · Rumah Visioner", "Transparansi · Rumah Visioner"),
        desc=L("Legal status and financial report of Lentera Visioner Indonesia Foundation (Rumah Visioner): where donations come from and where they go.",
               "Legalitas dan laporan keuangan Yayasan Lentera Visioner Indonesia (Rumah Visioner): dari mana donasi berasal dan ke mana disalurkan."),
        body=f'''{ptitle(L("Transparency", "Transparansi"))}
<section class="sec" style="padding-top:12px"><div class="wrap split" style="align-items:start">
<div><h2>{L("Where your donation goes", "Ke mana donasi Anda pergi")}</h2>
<p class="lead">{L("Summary of the financial report of Lentera Visioner Indonesia Foundation (Rumah Visioner) for the two-year period 2025–2026 (to November 2026), prepared by the board with reference to ISAK 35, the Indonesian standard for non-profit financial statements.", "Ringkasan laporan keuangan Yayasan Lentera Visioner Indonesia (Rumah Visioner) untuk periode dua tahunan 2025–2026 (sampai November 2026), disusun pengurus dengan acuan ISAK 35.")}</p>
<p class="muted" style="font-size:14px">{L("This summary covers 2025–2026 (to November 2026), compared with 2023–2024. Full financial reports are prepared per year. The 2026 report is an interim version (to November); the final version follows after the books close in December.", "Ringkasan ini mencakup 2025–2026 (sampai November 2026), dengan pembanding 2023–2024. Laporan keuangan lengkap disusun per tahun. Laporan 2026 masih versi sementara (sampai November); versi final menyusul setelah tutup buku Desember.")}</p>
<p class="row" style="gap:12px"><a class="btn btn-pink" href="{rel(src, FIN_PDF)}" download>{L("Download 2025 Financial Report (PDF)", "Unduh Laporan Keuangan 2025 (PDF)")}</a><a class="btn btn-line" href="{rel(src, FIN_PDF26)}" download>{L("Download 2026 Financial Report – interim (PDF)", "Unduh Laporan Keuangan 2026 – sementara (PDF)")}</a></p></div>
<div class="card lb"><h3>{L("Legal status", "Legalitas")}</h3>
<p class="muted" style="margin:0">{L("Rumah Visioner operates under Lentera Visioner Indonesia Foundation, registered under a decree of the Ministry of Law and Human Rights of the Republic of Indonesia in 2022.", "Rumah Visioner bernaung di bawah Yayasan Lentera Visioner Indonesia, terdaftar dengan SK Kementerian Hukum dan HAM RI tahun 2022.")}</p>
<p class="muted" style="margin:12px 0 0;font-size:14px">{L("Decree", "SK Menkumham")}: AHU-0020305.AH.01.04.{L("Year", "Tahun")} 2022<br>NPWP: 61.183.651.1-404.000</p>
<p class="note" style="margin:8px 0 0">{L("Impact report: coming soon.", "Impact report: segera tersedia.")}</p></div>
</div></section>
<section class="sec soft"><div class="wrap">
<div class="fkpis">{kp}</div>
<div class="grid g2" style="margin-top:24px;align-items:start">
<div class="card"><h3>{L("How funds were used, 2025–2026", "Penggunaan dana 2025–2026")}</h3>
<div class="fsplit" role="img" aria-label="{L("Education programme 77%, management and general 8%, publicity and fundraising 15%", "Program pendidikan anak 77%, manajemen dan umum 8%, publikasi dan penggalangan dana 15%")}"><div style="flex:38121999;background:var(--teal-d)"></div><div style="flex:3948800;background:var(--muted)"></div><div style="flex:7154947;background:var(--pink)"></div></div>
<p class="flegend"><span><i style="background:var(--teal-d)"></i>{L("Education programme", "Program pendidikan anak")} 77%</span><span><i style="background:var(--muted)"></i>{L("Management &amp; general", "Manajemen &amp; umum")} 8%</span><span><i style="background:var(--pink)"></i>{L("Publicity &amp; fundraising", "Publikasi &amp; penggalangan dana")} 15%</span></p>
{fin_bars(use, lang)}</div>
<div class="card"><h3>{L("Where funds came from, 2025–2026", "Sumber dana 2025–2026")}</h3>
{fin_bars(srcs, lang)}
<p class="note" style="margin:16px 0 0">{L("Your regular donations help Rumah Visioner children stay in school until they graduate.", "Donasi rutin Anda membantu anak-anak Rumah Visioner tetap bersekolah sampai lulus.")}</p></div>
</div>
<div class="card" style="margin-top:24px"><h3>{L("Who we support", "Siapa yang dibantu")}</h3>
{"".join(f'<div class="fbar"><div>{t}</div><div class="ft"><div style="width:{v}%"></div></div><div class="fv">{v}%</div></div>' for t, v in [(L("Parents earn under IDR 1 mn a month (2023)", "Penghasilan orang tua &lt; Rp1 juta/bulan (2023)"), 60), (L("Father deceased or not providing support", "Ayah meninggal atau tidak menafkahi"), 60), (L("Feel better prepared for life’s challenges", "Merasa lebih siap menghadapi tantangan hidup"), 100), (L("Alumni already employed (2023, of 5 alumni)", "Alumni yang sudah bekerja (2023, dari 5 alumni)"), 80)])}</div>
<div class="card" style="margin-top:24px"><h3>{L("Compared with 2023–2024", "Dibanding periode 2023–2024")}</h3>
<div style="overflow-x:auto"><table class="ftable"><tr><th>{L("Summary", "Ringkasan")}</th><th>2025–2026</th><th>2023–2024</th></tr>
{"".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in [(L("Funds received", "Dana diterima"), L("IDR 54.3 mn", "Rp54,3 jt"), L("IDR 98.6 mn", "Rp98,6 jt")), (L("Funds spent", "Dana disalurkan"), L("IDR 49.2 mn", "Rp49,2 jt"), L("IDR 98.5 mn", "Rp98,5 jt")), (L("Share spent on the education programme", "Porsi untuk program pendidikan anak"), "77%", "99%"), (L("From crowdfunding", "Dari crowdfunding"), L("IDR 3.2 mn", "Rp3,2 jt"), L("IDR 45.7 mn", "Rp45,7 jt"))])}</table></div>
<p class="note" style="margin:14px 0 0">{L("Income fell because in this period the foundation went through a major institutional strengthening: the first change of board since it was founded, a reorganisation of its systems, the drafting of SOPs and the setting up of an incentive system. This left less time and fewer resources for fundraising. The foundation also invested in its legal registration and website so that future fundraising is stronger.", "Penerimaan turun karena pada periode ini yayasan menjalani penguatan kelembagaan besar: pergantian pengurus pertama sejak yayasan berdiri, penataan sistem, penyusunan SOP, dan pembentukan sistem insentif. Waktu dan sumber daya untuk penggalangan dana jadi berkurang. Yayasan juga berinvestasi pada legalitas dan website agar penggalangan dana ke depan lebih kuat.")}</p></div>
<div class="card" style="margin-top:24px"><h3>{L("Scholarship program results (BVAI)", "Hasil program beasiswa (BVAI)")}</h3>
<p class="muted" style="font-size:14px;margin-top:-4px">{L("BVAI (Visi Anak Indonesia Scholarship) is Rumah Visioner’s scholarship for children who dropped out of school for economic reasons, so they can return to school and stay until they graduate.", "BVAI (Beasiswa Visi Anak Indonesia) adalah beasiswa Rumah Visioner untuk anak yang putus sekolah karena kendala ekonomi, agar bisa kembali dan bertahan di sekolah sampai lulus.")}</p>
<div class="fkpis">{"".join(f'<div class="fkpi"><b>{a}</b><span>{b}</span></div>' for a, b in [(L("11 children", "11 anak"), L("completed scholarship support, 2.9 years on average", "lulus pendampingan beasiswa, rata-rata 2,9 tahun")), (L("3 children", "3 anak"), L("currently supported", "masih didampingi")), (L("1 child", "1 anak"), L("admitted to university through KIP Kuliah (2026)", "diterima kuliah lewat KIP Kuliah (2026)")), (L("IDR 2.8 mn", "Rp2,8 jt"), L("average program cost per child (2025)", "rata-rata biaya program per anak (2025)"))])}</div></div>
<p class="muted" style="margin-top:20px;font-size:14px">{L("The report does not name any child or individual donor. Transaction-level records are kept by the foundation and can be examined by the board, supervisors or an independent reviewer.", "Laporan ini tidak memuat nama anak dan nama donatur perorangan. Rincian per transaksi tersimpan di pembukuan yayasan dan dapat diperiksa oleh pengurus, pembina, pengawas, atau pemeriksa independen.")}</p>
<p style="margin-top:24px"><a class="btn btn-pink" href="{rel(src, out_path(lang, PAGES["kakak"][0]))}">{L("Become a Kakak Visioner", "Jadi Kakak Visioner")}</a></p>
</div></section>''')


BUILDERS = {"transparency": p_transparency, "campaign": lambda lang, src, alt: p_campaign(lang, src, alt), "protect": lambda lang, src, alt: p_protect(lang, src, alt), "home": p_home, "who": p_who, "programs": p_programs, "impact": p_impact, "collab": p_collab, "involved": p_involved, "kakak": p_kakak, "blog": p_blog, "contact": p_contact}


def org_schema():
    return {
        "@context": "https://schema.org", "@type": "NGO", "name": "Rumah Visioner",
        "legalName": "Yayasan Lentera Visioner Indonesia", "alternateName": ["Rumah Visioner Indonesia", "Lentera Visioner Indonesia Foundation"],
        "url": SITE + "/", "logo": SITE + "/assets/img/logo.png", "image": SITE + "/assets/img/rv-full-team.jpg",
        "description": "Social-educational organization in Bogor supporting out-of-school children through education financing, mentoring, equivalency education and family support.",
        "foundingDate": "2017", "email": CFG["email"], "telephone": "+" + CFG["whatsapp"],
        "address": {"@type": "PostalAddress", "addressLocality": "Bogor",
                    "addressRegion": "Jawa Barat", "addressCountry": "ID"},
        "sameAs": [CFG["instagram"], CFG["facebook"], "https://www.youtube.com/watch?v=" + CFG["youtube_id"]],
    }


def post_schema(p, src):
    return {"@context": "https://schema.org", "@type": "BlogPosting", "headline": p["title"], "description": p.get("excerpt", ""),
            "datePublished": p.get("date", ""), "inLanguage": p["lang"], "url": SITE + "/" + src,
            "image": SITE + "/assets/img/" + (p.get("image") or "rv-full-team.jpg"),
            "author": {"@type": "Organization", "name": p.get("author") or "Rumah Visioner"},
            "publisher": {"@type": "Organization", "name": "Rumah Visioner", "logo": {"@type": "ImageObject", "url": SITE + "/assets/img/logo.png"}}}


# Old WordPress addresses -> new pages (so existing links keep working after the domain moves)
REDIRECTS = {"who-we-are": "who-we-are.html", "our-programs": "our-programs.html", "our-social-impact": "our-social-impact.html",
             "collaborations": "collaborations.html", "get-involved": "get-involved.html", "contact-us": "contact-us.html", "blog": "blog.html"}


def write_redirects():
    for old, new in REDIRECTS.items():
        d = os.path.join(OUT, old)
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(
            f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Rumah Visioner</title><meta name="robots" content="noindex">'
            f'<link rel="canonical" href="{E(SITE)}/{new}"><meta http-equiv="refresh" content="0;url=../{new}">'
            f'<script>location.replace("../{new}"+location.hash)</script></head><body><p><a href="../{new}">Rumah Visioner</a></p></body></html>')


def write_404():
    body = f'''<section class="sec center" style="min-height:52vh;display:grid;align-items:center"><div class="wrap">
<p style="font-size:72px;font-weight:700;color:var(--teal);line-height:1;margin:0">404</p>
<h1 style="font-size:32px;margin:14px 0 8px">Page not found</h1>
<p class="lead" style="margin:0 auto 4px">The page you are looking for may have moved.</p>
<p class="muted" style="margin:0 auto 26px">Halaman yang Anda cari tidak ditemukan atau sudah dipindahkan.</p>
<div class="row" style="justify-content:center"><a class="btn btn-pink" href="index.html">Home</a><a class="btn btn-line" href="id/index.html">Beranda (ID)</a><a class="btn btn-line" href="blog.html">Blog</a></div>
</div></section>'''
    page("en", "notfound", "404.html", "id/index.html", "Page not found · Rumah Visioner", "Page not found.", body)
    SITEMAP.pop()
    p = os.path.join(OUT, "404.html")
    doc = open(p, encoding="utf-8").read()
    # This file is served for any missing path, so every relative link must resolve from the site root.
    # The root differs by host (github.io/Profile-RV/ vs / on AI Studio or a custom domain), so it is set
    # in the browser; the same file then works on every host and copies need no edit.
    from urllib.parse import urlsplit
    u = urlsplit(SITE)
    base = ('<script>(function(){var b=document.createElement("base");'
            f'b.href=location.hostname==={json.dumps(u.hostname)}?{json.dumps(u.path.rstrip("/") + "/")}:"/";'
            'document.head.appendChild(b)})()</script>')
    doc = doc.replace("<head>\n", "<head>\n" + base + "\n" + ('<meta name="robots" content="noindex">\n' if LAUNCHED else ""), 1)
    open(p, "w", encoding="utf-8").write(doc)


def main():
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    shutil.copytree(os.path.join(ROOT, "assets"), os.path.join(OUT, "assets"))
    shutil.copy(os.path.join(ROOT, "assets", "img", "favicon.ico"), os.path.join(OUT, "favicon.ico"))
    make_webp()
    for lang in LANGS:
        other = "id" if lang == "en" else "en"
        for key, (f, *_names) in PAGES.items():
            src, alt = out_path(lang, f), out_path(other, f)
            d = BUILDERS[key](lang, src, alt)
            newest = POSTS[lang][0].get("date") if key == "blog" and POSTS[lang] else None
            page(lang, key, src, alt, d["title"], d["desc"], d["body"], d.get("og", "rv-full-team.jpg"), schema=org_schema() if key == "home" else None, lastmod=newest)
        other_slugs = {p["slug"] for p in POSTS[other]}
        for p in POSTS[lang]:
            src = post_out(lang, p["slug"])
            alt = post_out(other, p["slug"]) if p["slug"] in other_slugs else out_path(other, "blog.html")
            d = p_post(lang, src, alt, p)
            page(lang, "post", src, alt, d["title"], d["desc"], d["body"], d["og"], schema=post_schema(p, src), lastmod=p.get("updated") or p.get("date"))
    # lastmod only where the real date is known (article dates); a build date on every page would be wrong
    open(os.path.join(OUT, "sitemap.xml"), "w").write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
                                                    "".join(f"<url><loc>{E(u)}</loc>" + (f"<lastmod>{E(m)}</lastmod>" if m else "") + "</url>\n" for u, m in SITEMAP) + "</urlset>\n")
    # Crawling stays allowed so search engines can see the noindex tag and drop any page they already indexed
    open(os.path.join(OUT, "robots.txt"), "w").write("User-agent: *\nAllow: /\n" + (f"Sitemap: {SITE}/sitemap.xml\n" if LAUNCHED else ""))
    write_404()
    write_redirects()
    if CFG["site_url"].startswith("https://") and "github.io" not in CFG["site_url"]:
        open(os.path.join(OUT, "CNAME"), "w").write(CFG["site_url"].split("://", 1)[1].strip("/") + "\n")
    print(f"Built {len(SITEMAP)} pages into dist/")


if __name__ == "__main__":
    main()
