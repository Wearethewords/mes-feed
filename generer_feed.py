#!/usr/bin/env python3
"""Génère feed.xml depuis la page https://monentreprise.es/blog (le site n'a pas de flux RSS).
Usage : python3 generer_feed.py [dossier_de_sortie]   (défaut : dossier du script)
"""
import re, sys, html, urllib.request
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path

BASE = "https://monentreprise.es"

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (feed-generator)"})
    return urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "replace")

def meta(page, key):
    m = re.search(r'<meta[^>]+(?:name|property)="%s"[^>]+content="([^"]*)"' % re.escape(key), page)
    return html.unescape(m.group(1)) if m else ""

blog = get(BASE + "/blog")
# La page embarque ses données : "<url du post>","<date ISO>",null,"<titre>"
found = {}
for m in re.finditer(r'https:\\u002F\\u002Fmonentreprise\.es\\u002Fpost\\u002F([a-z0-9-]+)","(\d{4}-\d\d-\d\dT[\d:.]+Z)"', blog):
    found.setdefault(m.group(1), m.group(2))
for slug in re.findall(r'href="https://monentreprise\.es/post/([a-z0-9-]+)"', blog):
    found.setdefault(slug, None)

items = []
for slug, date in found.items():
    url = f"{BASE}/post/{slug}"
    page = get(url)
    if not date:
        d = re.search(r'post\\u002F%s","(\d{4}-\d\d-\d\dT[\d:.]+Z)"' % slug, page)
        date = d.group(1) if d else None
    dt = datetime.fromisoformat(date.replace("Z", "+00:00")) if date else datetime.now(timezone.utc)
    items.append((dt, url, meta(page, "og:title"), meta(page, "description"), meta(page, "og:image")))
items.sort(reverse=True)

esc = lambda s: html.escape(s, quote=False)
out = ['<?xml version="1.0" encoding="UTF-8"?>',
       '<rss version="2.0"><channel>',
       "<title>MonEntreprise.es — Blog</title>", f"<link>{BASE}/blog</link>",
       "<description>S'installer et travailler en Espagne : statut, fiscalité, démarches.</description>",
       "<language>fr</language>", f"<lastBuildDate>{format_datetime(datetime.now(timezone.utc))}</lastBuildDate>"]
for dt, url, title, desc, img in items:
    out.append(f"<item><title>{esc(title)}</title><link>{url}</link><guid isPermaLink=\"true\">{url}</guid>"
               f"<pubDate>{format_datetime(dt)}</pubDate><description>{esc(desc)}</description></item>")
out.append("</channel></rss>")

dest = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent
(dest / "feed.xml").write_text("\n".join(out), encoding="utf-8")
print(f"{len(items)} articles -> {dest / 'feed.xml'}")
