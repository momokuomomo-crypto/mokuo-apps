#!/usr/bin/env python3
"""Build the static mokuo apps site from config/site.json.

Product names and all translated copy live in that one JSON file.
Apps whose site_status is not "ready" or "live" are never built or listed.
"""
import html
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = json.loads((ROOT / "config" / "site.json").read_text(encoding="utf-8"))
BASE = DATA.get("base_url", "").rstrip("/")
LANGUAGES = DATA["languages"]
APPS = [a for a in DATA["apps"] if a.get("site_status") in {"ready", "live"}]

def e(value):
    return html.escape(str(value), quote=True)

def absolute(path):
    return f"{BASE}/{path.lstrip('/')}" if BASE else ""

def head(lang, title, description, prefix, page_path, image_path=None, alternates=None):
    tags = [
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<title>{e(title)}</title>",
        f'<meta name="description" content="{e(description)}">',
        f'<meta property="og:title" content="{e(title)}">',
        f'<meta property="og:description" content="{e(description)}">',
        '<meta property="og:type" content="website">',
        f'<meta property="og:site_name" content="{e(DATA["site_name"])}">',
    ]
    if BASE:
        tags.append(f'<link rel="canonical" href="{e(absolute(page_path))}">')
        tags.append(f'<meta property="og:url" content="{e(absolute(page_path))}">')
        for code, path in (alternates or {}).items():
            tags.append(f'<link rel="alternate" hreflang="{e(code)}" href="{e(absolute(path))}">')
        if image_path:
            tags.append(f'<meta property="og:image" content="{e(absolute(image_path))}">')
            tags.append('<meta name="twitter:card" content="summary_large_image">')
    tags.append(f'<link rel="stylesheet" href="{prefix}assets/styles.css">')
    return "\n".join(tags)

def shell(lang, title, description, prefix, page_path, body, image_path=None, alternates=None, language_links=None):
    ui = LANGUAGES[lang]["ui"]
    links = ""
    if language_links:
        links = "".join(
            f'<a href="{e(href)}" lang="{e(code)}">{e(LANGUAGES[code]["label"])}</a>'
            for code, href in language_links.items() if code != lang
        )
    return f'''<!doctype html>
<html lang="{e(LANGUAGES[lang]["html_lang"])}">
<head>
{head(lang, title, description, prefix, page_path, image_path, alternates)}
</head>
<body>
<a class="skip" href="#content">{e(ui["skip"])}</a>
<header><div class="wrap nav">
<a class="brand" href="{prefix}{lang}/">{e(DATA["site_name"])}</a>
<nav aria-label="{e(ui["home"])}"><a href="{prefix}{lang}/#apps">{e(ui["apps"])}</a>{links}</nav>
</div></header>
<main id="content">
{body}
</main>
<footer><div class="wrap"><strong>{e(DATA["site_name"])}</strong> — {e(ui["footer"])}</div></footer>
</body>
</html>
'''

def build_home(lang):
    copy = LANGUAGES[lang]["home"]
    ui = LANGUAGES[lang]["ui"]
    cards = []
    for app in APPS:
        t = app["translations"].get(lang)
        if not t:
            continue
        cards.append(f'''<article class="card">
<img src="../{e(t["assets"]["screenshot"])}" alt="{e(t["screen_alt"])}" width="1366" height="768" loading="lazy">
<h3>{e(t["name"])}</h3><p>{e(t["card_text"])}</p>
<a class="text-link" href="{e(app["slug"])}/">{e(ui["see_app"])} →</a>
</article>''')
    body = f'''<div class="hero"><div class="wrap">
<p class="eyebrow">{e(copy["eyebrow"])}</p><h1>{e(copy["heading"])}</h1>
<p class="lead">{e(copy["lead"])}</p></div></div>
<section id="apps"><div class="wrap"><h2>{e(copy["apps_heading"])}</h2>
<div class="cards">{''.join(cards)}</div></div></section>'''
    alternates = {code: f"{code}/" for code in LANGUAGES}
    links = {code: f"../{code}/" for code in LANGUAGES}
    return shell(lang, copy["title"], copy["description"], "../", f"{lang}/", body,
                 alternates=alternates, language_links=links)

def li(items):
    return "".join(f"<li>{e(x)}</li>" for x in items)

def build_app(lang, app):
    t = app["translations"][lang]
    ui = LANGUAGES[lang]["ui"]
    prefix = "../../"
    store = f'<a class="button" href="{e(app["store_url"])}">{e(ui["store_button"])}</a>'
    steps = "".join(
        f'<li><h3>{e(s["title"])}</h3><p>{e(s["text"])}</p></li>' for s in t["steps"]
    )
    # The demo-video section is optional: apps without a video file omit it
    # entirely instead of linking to a file that does not exist.
    video_section = ""
    if t["assets"].get("video"):
        video_section = f'''<section><div class="wrap"><h2>{e(t["video_heading"])}</h2><p class="muted">{e(t["video_text"])}</p>
<div class="media"><video controls preload="metadata" playsinline poster="{prefix}{e(t["assets"]["poster"])}">
<source src="{prefix}{e(t["assets"]["video"])}" type="video/mp4">
</video></div></div></section>
'''
    body = f'''<div class="hero"><div class="wrap">
<p class="eyebrow">{e(t["eyebrow"])}</p>
<p class="product-name">{e(t["name"])}</p>
<h1>{e(t["heading"])}</h1><p class="lead">{e(t["lead"])}</p>
{store}<p class="note">{e(ui["store_note"])}</p>
<ul class="points">{li(t["points"])}</ul>
</div></div>
<section><div class="wrap narrow"><h2>{e(t["problem_heading"])}</h2><p>{e(t["problem_text"])}</p></div></section>
<section class="soft"><div class="wrap"><h2>{e(t["before_after_heading"])}</h2>
<p class="muted narrow">{e(t["before_after_text"])}</p>
<div class="compare">
<div class="panel before"><h3>{e(t["before_title"])}</h3>
<img class="compare-photo" src="{prefix}{e(t["assets"]["example_photo"])}" alt="{e(t["photo_alt"])}" width="960" height="600">
<ul class="status-list">{''.join(f'<li><span>{e(r["label"])}</span><strong class="found">{e(r["before"])}</strong></li>' for r in t["comparison"])}</ul></div>
<div class="panel after"><h3>{e(t["after_title"])}</h3>
<img class="compare-photo" src="{prefix}{e(t["assets"]["example_photo"])}" alt="{e(t["photo_alt"])}" width="960" height="600">
<ul class="status-list">{''.join(f'<li><span>{e(r["label"])}</span><strong class="removed">{e(r["after"])}</strong></li>' for r in t["comparison"])}</ul></div>
</div><p class="note">{e(t["comparison_note"])}</p></div></section>
<section><div class="wrap"><h2>{e(t["steps_heading"])}</h2><ol class="steps">{steps}</ol></div></section>
<section class="soft"><div class="wrap"><h2>{e(t["screen_heading"])}</h2>
<p class="muted narrow">{e(t["screen_text"])}</p>
<div class="media"><img src="{prefix}{e(t["assets"]["screenshot"])}" alt="{e(t["screen_alt"])}" width="1366" height="768"></div>
</div></section>
{video_section}<section><div class="wrap narrow"><div class="limits"><h2>{e(t["limits_heading"])}</h2><ul>{li(t["limits"])}</ul></div></div></section>
<section class="cta soft"><div class="wrap"><h2>{e(t["get_heading"])}</h2>
<ol>{li(t["get_steps"])}</ol>{store}<p class="note">{e(ui["store_note"])}</p></div></section>'''
    available = [c for c in LANGUAGES if c in app["translations"]]
    alternates = {c: f"{c}/{app['slug']}/" for c in available}
    links = {c: f"{prefix}{c}/{app['slug']}/" for c in available}
    title = f'{t["name"]} — {t["seo_title_suffix"]} | {DATA["site_name"]}'
    return shell(lang, title, t["seo_description"], prefix, f"{lang}/{app['slug']}/", body,
                 image_path=t["assets"].get("poster") or t["assets"]["screenshot"],
                 alternates=alternates, language_links=links)

def main():
    # Remove only generated language folders, never config or assets.
    for lang in list(LANGUAGES) + DATA.get("planned_languages", []):
        path = ROOT / lang
        if path.is_dir():
            shutil.rmtree(path)
    urls = []
    for lang in LANGUAGES:
        out = ROOT / lang
        out.mkdir(parents=True, exist_ok=True)
        (out / "index.html").write_text(build_home(lang), encoding="utf-8")
        urls.append(f"{lang}/")
        for app in APPS:
            if lang not in app["translations"]:
                continue
            page = out / app["slug"]
            page.mkdir(parents=True, exist_ok=True)
            (page / "index.html").write_text(build_app(lang, app), encoding="utf-8")
            urls.append(f"{lang}/{app['slug']}/")
    default = DATA["default_language"]
    copy = LANGUAGES[default]["home"]
    (ROOT / "index.html").write_text(f'''<!doctype html>
<html lang="{e(LANGUAGES[default]["html_lang"])}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(copy["title"])}</title><meta name="description" content="{e(copy["description"])}">
<meta http-equiv="refresh" content="0; url={default}/"></head>
<body><p><a href="{default}/">{e(DATA["site_name"])}</a></p></body></html>
''', encoding="utf-8")
    (ROOT / "robots.txt").write_text(
        "User-agent: *\nAllow: /\n" + (f"Sitemap: {absolute('sitemap.xml')}\n" if BASE else ""),
        encoding="utf-8")
    if BASE:
        # Group URLs by page (path after the language prefix) so each
        # sitemap entry can name its other-language versions as alternates.
        by_page = {}
        for u in urls:
            lang, _, rest = u.partition("/")
            by_page.setdefault(rest, {})[lang] = u
        items = ""
        for u in urls:
            lang, _, rest = u.partition("/")
            links = "".join(
                f'<xhtml:link rel="alternate" hreflang="{e(code)}" '
                f'href="{e(absolute(other))}"/>'
                for code, other in sorted(by_page[rest].items())
            )
            items += f"<url><loc>{e(absolute(u))}</loc>{links}</url>"
        (ROOT / "sitemap.xml").write_text(
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
            'xmlns:xhtml="http://www.w3.org/1999/xhtml">'
            f"{items}</urlset>\n", encoding="utf-8")
    elif (ROOT / "sitemap.xml").exists():
        (ROOT / "sitemap.xml").unlink()
    print("built", ", ".join(urls))

if __name__ == "__main__":
    main()
