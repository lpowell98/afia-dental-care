#!/usr/bin/env python3
"""Build afiadentalcare.com into site/.

Sources: site.json (business facts), src/pages/*.html (page bodies),
src/partials/footer.html (shared footer). Never hand-edit the built
.html files, robots.txt, sitemap.xml or llms.txt in site/; edit the
sources and run:  python3 tools/build.py
"""
import hashlib, html, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC, OUT = ROOT / "src", ROOT / "site"
sys.path.insert(0, str(SRC))
from services import SERVICES  # noqa: E402
SVC = {x["slug"]: x for x in SERVICES}
S = json.loads((ROOT / "site.json").read_text())
UPDATED_ISO = "2026-11-24"          # change when page content changes
UPDATED = "November 24, 2026"
URL = S["url"]

PAGES = [  # slug, title (<60 chars), description (~140-160), indexable
    ("", "Dentist in West Roxbury, MA | Afia Dental",
     "Family and cosmetic dentistry in West Roxbury, MA, open Monday to Thursday and every other Saturday. Crowns, fillings, kids' care and same-day emergencies. Book online.", True),
    ("privacy", "Privacy Policy | Afia Dental",
     "How the Afia Dental website handles visit statistics, online booking through Simplifeye and the information you share with our West Roxbury office.", True),
    ("terms", "Terms of Use | Afia Dental",
     "Terms for using afiadentalcare.com, including site information, online booking through Simplifeye, links to other sites and Massachusetts governing law.", True),
    ("disclaimer", "Disclaimer | Afia Dental",
     "The Afia Dental website offers general dental information, not a diagnosis. Call (617) 325-4100 for urgent problems or 911 for emergencies.", True),
    ("accessibility", "Accessibility | Afia Dental",
     "Afia Dental aims to meet WCAG 2.1 AA on afiadentalcare.com. Call (617) 325-4100 for help booking or to report an accessibility problem.", True),
    ("contact", "Contact & Directions | Afia Dental, West Roxbury MA",
     "Call (617) 325-4100, book online or visit Afia Dental at 1208B VFW Parkway, Suite 307, West Roxbury, with parking right outside. Hours and directions.", True),
    ("new-patients", "New Patients | Afia Dental, West Roxbury MA",
     "New to Afia Dental without insurance? Your $99 first visit includes an exam, cleaning and 4 digital X-rays. What to bring, insurance and payment options in West Roxbury.", True),
    ("notice-of-privacy-practices", "Notice of Privacy Practices | Afia Dental",
     "How Afia Dental may use and share your dental and health information, your rights under HIPAA, and how to contact our Privacy Officer or file a complaint.", True),
    ("nondiscrimination", "Nondiscrimination & Language Help | Afia Dental",
     "Afia Dental does not discriminate and offers free interpreters, language help and accessible formats. How to ask for help or file a grievance or complaint.", True),
    ("our-dentists", "Our Team in West Roxbury, MA | Afia Dental",
     "Meet the Afia Dental team in West Roxbury: Dr. E, DDS, Dr. Natalie Sokoloff, DMD, and pediatric dentist Dr. Eriselda Bano.", True),
    ("about", "About Us | Afia Dental, West Roxbury MA",
     "Afia comes from the Arabic word for good health and well-being. Family dentistry in West Roxbury, formerly Parkway Dental.", True),
    ("404", "Page Not Found | Afia Dental",
     "This page doesn't exist. Visit the Afia Dental homepage, book online or call (617) 325-4100.", False),
]


# Photo on the right of the green band (smaller than the service-page hero photo)
BAND_IMG = {
    "new-patients": ("cleanings", "Smiling patient with her hygienist and dentist during a check-up"),
    "our-dentists": ("family", "Two dental team members with a smiling young patient"),
    "about": ("pediatric", "Smiling girl in the dental chair with her mother and dentist"),
    "contact": ("invisalign", "Patient talking with her dentist in a bright treatment room"),
}

def page_url(slug):
    return f"{URL}/" if slug in ("", "404") else f"{URL}/{slug}/"


def business():
    a = S["address"]
    days = [{"@type": "OpeningHoursSpecification", "dayOfWeek": h["days"],
             "opens": h["opens"], "closes": h["closes"]} for h in S["hours"]]
    b = {
        "@type": S["schemaType"], "@id": f"{URL}/#business",
        "name": S["name"], "legalName": S["legalName"], "url": f"{URL}/",
        "description": S["description"], "telephone": S["telephone"],
        "logo": f"{URL}/icon-512.png", "image": f"{URL}/img/og-home.png",
        "address": {"@type": "PostalAddress", **a},
        "openingHoursSpecification": days, "priceRange": S["priceRange"],
        "hasMap": S["hasMap"], "sameAs": S["sameAs"],
        "areaServed": [{"@type": "Place", "name": n} for n in S["areaServed"]],
        "contactPoint": {"@type": "ContactPoint", "telephone": S["telephone"],
                         "contactType": "appointments", "areaServed": "US",
                         "availableLanguage": "en"},
        "employee": [{"@type": "Person", "name": d["name"], "jobTitle": d["focus"]} for d in S["dentists"]],
    }
    if S.get("email"):
        b["email"] = S["email"]
    return b


def faq(body, fid=None):
    qs = re.findall(r"<summary>(.*?)<span class=\"plus\"></span></summary><p>(.*?)</p>", body)
    return {"@type": "FAQPage", "@id": fid or f"{URL}/#faq", "mainEntity": [
        {"@type": "Question", "name": html.unescape(re.sub("<[^>]+>", "", q)),
         "acceptedAnswer": {"@type": "Answer", "text": html.unescape(re.sub("<[^>]+>", "", a))}}
        for q, a in qs]}


def graph(slug, title, body):
    g = [business(), {"@type": "WebSite", "@id": f"{URL}/#website", "url": f"{URL}/",
                      "name": S["name"], "publisher": {"@id": f"{URL}/#business"}}]
    if slug == "":
        g.append(faq(body))
    elif slug in SVC:
        sv = SVC[slug]
        g.append({"@type": "Service", "@id": f"{page_url(slug)}#service", "name": title.split(" | ")[0],
                  "serviceType": sv["name"].replace("®", ""), "description": sv["desc"], "url": page_url(slug),
                  "provider": {"@id": f"{URL}/#business"},
                  "areaServed": [{"@type": "Place", "name": n} for n in S["areaServed"]]})
        g.append(faq(body, f"{page_url(slug)}#faq"))
        g.append({"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{URL}/"},
            {"@type": "ListItem", "position": 2, "name": "Services", "item": f"{URL}/#services"},
            {"@type": "ListItem", "position": 3, "name": sv["name"], "item": page_url(slug)}]})
    if slug == "our-dentists":
        g += [{"@type": "Person", "@id": f"{page_url(slug)}#{d['id']}", "name": d["name"], "jobTitle": d["focus"],
               "image": f"{URL}/img/{d['id']}.webp", "url": f"{page_url(slug)}#{d['id']}",
               "worksFor": {"@id": f"{URL}/#business"}, **({"alumniOf": [{"@type": "CollegeOrUniversity", "name": n} for n in d["alumniOf"]]} if d.get("alumniOf") else {})}
              for d in S["dentists"]]
    if slug == "new-patients" and "<details" in body:
        g.append(faq(body, f"{page_url(slug)}#faq"))
    if slug == "contact":
        g.append({"@type": "ContactPage", "@id": page_url(slug), "url": page_url(slug), "name": title.split(" | ")[0], "about": {"@id": f"{URL}/#business"}})
    if slug not in ("", "404") and slug not in SVC:
        g.append({"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{URL}/"},
            {"@type": "ListItem", "position": 2, "name": title.split(" | ")[0], "item": page_url(slug)}]})
    return json.dumps({"@context": "https://schema.org", "@graph": g}, ensure_ascii=False, separators=(",", ":"))


HEAD = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{title}</title>
<meta name="description" content="{desc}">
{robots}<link rel="canonical" href="{canon}">
<meta name="theme-color" content="{theme}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{name}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{canon}">
<meta property="og:image" content="{url}/img/og-{og}.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{title}">
<meta name="twitter:description" content="{desc}">
<meta name="twitter:image" content="{url}/img/og-{og}.png">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="icon" href="/favicon-32.png" sizes="32x32" type="image/png">
<link rel="icon" href="/icon-192.png" sizes="192x192" type="image/png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="preconnect" href="https://embed.simplifeye.co" crossorigin>
<link rel="preload" href="/fonts/bricolage-grotesque.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/css/site.css?v={ver}">
<script>document.documentElement.classList.add('js')</script>
<script src="/js/site.js?v={ver}" defer></script>
<script type="application/ld+json">{ld}</script>
</head>
<body>
"""

PROMO_TERMS = "For new patients without dental insurance. Cleaning is included in the absence of gum disease; if other treatment is needed, your cleaning may be scheduled for a later visit. One use per patient. Cannot be combined with other offers. Additional treatment and fees may apply. No cash value."

HEADER = """<a class="skip" href="#main">Skip to content</a>
<header class="bar" id="top">
  {{TOPBAR}}
</header>
"""

BAR = HEADER + """<main id="main" class="wrap doc">
{body}</main>
"""

SHORT = {
    "dental-check-ups": "Exam, cleaning and oral cancer screening every six months.",
    "preventative-dentistry": "Fluoride, sealants and habits that stop problems early.",
    "dental-crowns-and-bridges": "Crowns, bridges and fillings that look natural.",
    "restorative-dentistry": "Fillings, crowns, bridges and dentures.",
    "invisalign": "Coming soon: clear aligners that straighten teeth without metal braces.",
    "cosmetic-dentistry": "Whitening, veneers, bonding and smile makeovers.",
    "pediatric-dentistry": "Gentle visits for toddlers to teens, led by Dr. Bano.",
    "tooth-extraction": "Simple and surgical extractions, including wisdom teeth.",
    "dental-emergencies": "Same-day care for pain, chips and broken teeth.",
}


SOON = ' <span class="soon">Coming soon</span>'


def tile(slug):
    from PIL import Image
    sv = SVC[slug]
    iw, ih = Image.open(OUT / f"img/{sv['img']}.webp").size
    return (f'<a class="tile" href="/{slug}/"><div class="stage"><div class="smile-img">'
            f'<img src="/img/{sv["img"]}.webp" alt="" width="{iw}" height="{ih}" loading="lazy"></div></div>'
            f'<h3>{notr(sv["name"])}{SOON if sv.get("soon") else ""}</h3><p>{SHORT[slug]}</p></a>')


def notr(t):
    """Keep brand names out of browser auto-translation in visible copy."""
    return re.sub(r"(Invisalign®?(?: Teen)?|All-on-4®|Afia Dental)", r'<span translate="no">\1</span>', t)


HERO_BOOK = '<div class="hero-actions"><a class="btn" href="/#book" data-book>Request an appointment</a><a class="btn ghost" href="tel:+16173254100">Call (617) 325-4100</a></div>'
HERO_SOON = '<div class="hero-actions"><a class="btn" href="tel:+16173254100">Call to ask about Invisalign</a></div>'
SIDE_BOOK = '<a class="btn" href="/#book" data-book>Request an appointment</a>'
SIDE_SOON = '<a class="btn" href="tel:+16173254100">Call to ask about Invisalign</a>'


def service_body(sv):
    from PIL import Image
    w, h = Image.open(OUT / f"img/{sv['img']}.webp").size
    h1 = sv["title"].split(" | ")[0]
    w = h1.split(" "); keep = {"West", "Roxbury,", "MA", "Invisalign", "Invisalign®", "X-rays"}
    h1 = " ".join([w[0]] + [x if x in keep else x.lower() for x in w[1:]])  # sentence case (brand guide p.15)
    secs = notr("".join(f'<h2>{hd}</h2>\n{bd.strip()}\n' for hd, bd in sv["sections"]))
    qs = notr("".join(f'<details name="faq"><summary>{q}<span class="plus"></span></summary><p>{a}</p></details>\n'
                 for q, a in sv["faqs"]))
    rel = "".join(tile(r) for r in sv["related"])
    return HEADER + f"""<main id="main">
<section class="svc-hero"><div class="wrap svc-hero-in">
<div class="svc-hero-text">
<nav class="crumbs" aria-label="Breadcrumb"><a href="/">Home</a><span aria-hidden="true">/</span><a href="/#services">Services</a><span aria-hidden="true">/</span><span aria-current="page">{sv["name"]}</span></nav>
<h1>{notr(h1)}{SOON if sv.get("soon") else ""}</h1>
<p class="svc-lead">{notr(sv["lead"])}</p>
{HERO_SOON if sv.get("soon") else HERO_BOOK}
</div>
<div class="svc-hero-img smile-img"><img src="/img/{sv["img"]}.webp" alt="{sv["alt"]}" width="{w}" height="{h}" fetchpriority="high"></div>
</div></section>
<div class="wrap svc-body">
<article class="svc-article">
{secs}<h2 id="faq-h">Frequently asked questions</h2>
<div class="qs">
{qs}</div>
</article>
<div class="svc-side"><div class="side-card">
<p class="side-h">{"Ask about Invisalign" if sv.get("soon") else "Book a visit"}</p>
<p>New patients without dental insurance: <strong>$99</strong> exam, cleaning and 4 digital X-rays. Emergency exam <strong>$59</strong>.</p>
{SIDE_SOON if sv.get("soon") else SIDE_BOOK}
<a class="side-tel" href="tel:+16173254100">(617) 325-4100</a>
<p class="side-small">Mon–Thu 9–5 · every other Sat 9–3 · Fri, Sun closed<br>1208B VFW Parkway, Suite 307, West Roxbury<br><a href="/contact/#map">Map and directions</a></p>
</div></div>
</div>
<section class="wrap svc-related" aria-labelledby="rel-h"><h2 id="rel-h">Related services</h2><div class="tiles rel">{rel}</div></section>
</main>

{{{{FOOTER}}}}
"""


def build():
    import hashlib
    ver = hashlib.md5((OUT / "css/site.css").read_bytes() + (OUT / "js/site.js").read_bytes()).hexdigest()[:8]
    footer = (SRC / "partials/footer.html").read_text()
    topbar = (SRC / "partials/topbar.html").read_text().strip()
    promo_bar = (SRC / "partials/promo-bar.html").read_text().strip()
    promo_pop = (SRC / "partials/promo-pop.html").read_text().strip().replace("{{PROMO_TERMS}}", PROMO_TERMS)
    email_sentence = f", email <a href=\"mailto:{S['email']}\">{S['email']}</a>," if S.get("email") else ","
    allp = [(s_, t, d, i, None) for s_, t, d, i in PAGES] + [(x["slug"], x["title"], x["desc"], True, service_body(x)) for x in SERVICES]
    for slug, title, desc, index, sbody in allp:
        assert len(title) <= 60, (slug, len(title))
        if sbody:
            body = sbody
        else:
            body = (SRC / f"pages/{slug or 'index'}.html").read_text()
            if slug:
                wide = body.startswith("<!--wide-->")
                inner = body[len("<!--wide-->"):].lstrip() if wide else body
                # Green band at the top of inner pages (matches the service-page hero)
                m = re.match(r'\s*(<div class="pg-head">.*?</div>)\s*', inner, re.S) if wide else \
                    re.match(r'\s*(<h1>.*?</h1>\s*(?:<p class="updated">.*?</p>)?)\s*', inner, re.S)
                top = m.group(1) if wide else f'<div class="pg-head">{m.group(1)}</div>'
                if slug in BAND_IMG:
                    im, alt = BAND_IMG[slug]
                    from PIL import Image
                    iw, ih = Image.open(OUT / f"img/{im}.webp").size
                    top = (f'<div class="pg-band-in">{top}<div class="pg-img smile-img"><img src="/img/{im}.webp" alt="{alt}" '
                           f'width="{iw}" height="{ih}" fetchpriority="high"></div></div>')
                body = (HEADER + f'<main id="main">\n<section class="pg-band"><div class="wrap">{top}</div></section>\n'
                        f'<div class="wrap {"page" if wide else "doc"}">\n{inner[m.end():]}</div></main>\n' + "\n{{FOOTER}}\n")
        body = body.replace("{{FOOTER}}", footer).replace("{{TOPBAR}}", topbar)
        # $99 new-patient promo: banner above the header on every page, popup before </body> (Nov 29, 2026)
        if slug != "404":
            body = body.replace('<a class="skip" href="#main">Skip to content</a>', '<a class="skip" href="#main">Skip to content</a>\n' + promo_bar, 1)
            body = body.rstrip() + "\n" + promo_pop
        body = body.replace("{{NPP_EFFECTIVE}}", S.get("nppEffective") or "to be set when Afia Dental adopts this notice").replace("{{UPDATED}}", UPDATED).replace("{{EMAIL_SENTENCE}}", email_sentence).replace("{{EMAIL}}", S.get("email", ""))
        head = HEAD.format(title=html.escape(title), desc=html.escape(desc), canon=page_url(slug),
                           robots='<meta name="robots" content="noindex">\n' if not index else "",
                           theme=S["themeColor"], name=S["name"], url=URL, og=slug or "home",
                           ver=ver, ld=graph(slug, title, body))
        out = OUT / ("index.html" if slug == "" else "404.html" if slug == "404" else f"{slug}/index.html")
        out.parent.mkdir(parents=True, exist_ok=True)
        page = head + body.rstrip() + "\n</body>\n</html>\n"
        # Version tag on photos so browsers and Cloudflare fetch new files when a photo changes
        page = re.sub(r'(/img/[\w-]+\.webp)"', lambda m: f'{m.group(1)}?v={hashlib.md5((OUT / m.group(1)[1:]).read_bytes()).hexdigest()[:8]}"', page)
        out.write_text(page)
        assert "{{" not in out.read_text(), out

    idx = [p[:4] for p in allp if p[3]]
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"  <url><loc>{page_url(s)}</loc><lastmod>{UPDATED_ISO}</lastmod></url>\n" for s, *_ in idx)
        + "</urlset>\n")
    # Content signals (contentsignals.org): allow search, AI answers and AI training (Lans, Nov 29).
    (OUT / "robots.txt").write_text(f"User-agent: *\nContent-Signal: search=yes, ai-input=yes, ai-train=yes\nAllow: /\n\nSitemap: {URL}/sitemap.xml\n")
    a = S["address"]
    legal = {"privacy", "terms", "disclaimer", "accessibility", "notice-of-privacy-practices", "nondiscrimination"}
    link = lambda s, t, d: f"- [{t.split(' | ')[0]}]({page_url(s)}): {d}\n"
    head_txt = (f"# {S['name']}\n\n> {S['description']}\n\n"
        f"- Address: {a['streetAddress']}, {a['addressLocality']}, {a['addressRegion']} {a['postalCode']} (parking right outside)\n"
        f"- Areas served: {', '.join(x.split(',')[0] for x in S['areaServed'])}\n"
        f"- Phone: {S['phoneDisplay']}\n- Hours: Mon-Thu 9 am-5 pm; every other Sat 9 am-3 pm (call to confirm); closed Fri, Sun\n"
        f"- New-patient visit $99 for patients without dental insurance (exam, cleaning, 4 digital X-rays); emergency exam $59\n"
        f"- Dentists: " + "; ".join(f"{d['name']} ({d['focus'].lower()})" for d in S["dentists"]) + "\n"
        f"- Book online: {URL}/#book\n")
    (OUT / "llms.txt").write_text(
        head_txt + f"- Full text of every page: {URL}/llms-full.txt\n\n## Pages\n\n"
        + "".join(link(s, t, d) for s, t, d, _ in idx if s not in legal and s not in SVC)
        + "\n## Services\n\n" + "".join(link(s, t, d) for s, t, d, _ in idx if s in SVC)
        + "\n## Optional\n\n" + "".join(link(s, t, d) for s, t, d, _ in idx if s in legal))
    # llms-full.txt: plain text of each indexable page's <main>, taken from the built HTML
    full = [head_txt]
    for s, t, d, _ in idx:
        built = (OUT / ("index.html" if s == "" else f"{s}/index.html")).read_text()
        full.append(f"\n\n---\n\n# {t.split(' | ')[0]}\n\nURL: {page_url(s)}\n\n{main_text(built)}\n")
    (OUT / "llms-full.txt").write_text("".join(full))
    print("built", len(allp), "pages, version", ver)


def main_text(page):
    """Plain text of <main>: headings as #, list items as -, links kept as text, scripts/forms dropped."""
    from html.parser import HTMLParser
    # From the first <h1> or <main> (homepage hero sits above <main>) to </main>
    m = re.search(r"(?:<h1\b|<main\b).*?</main>", page, re.S)

    class P(HTMLParser):
        skip_tags = {"script", "style", "svg", "noscript", "dialog", "button", "template"}
        blocks = {"p", "div", "section", "li", "h1", "h2", "h3", "h4", "h5", "tr", "dt", "dd", "br", "summary", "details", "table", "ul", "ol", "address"}
        def __init__(s):
            super().__init__(); s.out, s.skip = [], 0
        def handle_starttag(s, tag, attrs):
            if tag in s.skip_tags: s.skip += 1
            elif not s.skip and tag in ("a", "small", "span"): s.out.append(" ")
            elif not s.skip and tag in s.blocks:
                s.out.append("\n" + ("#" * int(tag[1]) + " " if tag[0] == "h" and tag[1:].isdigit() else "- " if tag == "li" else ""))
        def handle_endtag(s, tag):
            if tag in s.skip_tags: s.skip = max(0, s.skip - 1)
            elif not s.skip and tag == "small": s.out.append(" ·")
            elif not s.skip and tag in s.blocks: s.out.append("\n")
        def handle_data(s, data):
            if not s.skip: s.out.append(data)
    p = P(); p.feed(m.group(0) if m else page)
    lines = [re.sub(r"[ \t\r\f\v]+", " ", ln).strip() for ln in "".join(p.out).split("\n")]
    lines = [ln for ln in lines if ln and ln not in ("-", "#")]
    return "\n\n".join(ln for i, ln in enumerate(lines) if i == 0 or ln != lines[i - 1])


if __name__ == "__main__":
    sys.exit(build())
