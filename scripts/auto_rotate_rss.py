# -*- coding: utf-8 -*-
"""
Self-contained 2-week Pinterest RSS rotator for GitHub Actions (reads deploy_dist/sheets/manifest_theme_*.json)
"""
import json
import time
import urllib.parse
from pathlib import Path
from xml.sax.saxutils import escape as xe

ROOT = Path(__file__).resolve().parent.parent
R2 = "https://pub-e5864db5cb104b7588b15eea1db1a202.r2.dev/colorbob/"
HIST_PATH = ROOT / "scripts" / "pinterest_rss_history.json"
RSS_PATH = ROOT / "pinterest-rss.xml"
BATCH_SIZE = 100


def main():
    items = []
    for p in sorted((ROOT / "sheets").glob("manifest_theme_*.json")):
        try:
            items.extend(json.loads(p.read_text(encoding="utf-8")))
        except Exception:
            pass
    approved = [x for x in items if x.get("imageSrc")]

    used_ids = set()
    if HIST_PATH.exists():
        try:
            used_ids = set(json.loads(HIST_PATH.read_text(encoding="utf-8")))
        except Exception:
            used_ids = set()

    candidates = [x for x in approved if x["id"] not in used_ids]
    candidates.sort(key=lambda x: (
        0 if x["id"].startswith(("cb-", "korea-", "mandala-")) else (1 if x["id"].startswith("mm-") else 2),
        0 if x.get("theme") in ("characters", "animals", "holidays") else 1,
    ))
    batch = candidates[:BATCH_SIZE]
    if not batch:
        used_ids.clear()
        batch = approved[:BATCH_SIZE]

    pubdate = time.strftime("%a, %d %b %Y %H:%M:%S +0000", time.gmtime())
    xml_items = []
    for x in batch:
        t = x.get("title", {})
        en = (t.get("en") or t.get("ko") or x["id"]).strip()
        q = urllib.parse.quote(en.split()[0] if en.split() else "coloring")
        img = R2 + x["imageSrc"].lstrip("/")
        link = f"https://www.colorbob.com/?lang=en&q={q}"
        desc = f"{en} - Free printable A4 coloring page. Color online or print at colorbob.com."
        xml_items.append(
            "    <item>\n"
            f"      <title>{xe(en + ' - Free Printable Coloring Page')}</title>\n"
            f"      <link>{xe(link)}</link>\n"
            f'      <guid isPermaLink="false">{xe(x["id"])}</guid>\n'
            f"      <description>{xe(desc)}</description>\n"
            f'      <enclosure url="{xe(img)}" type="image/png" length="50000" />\n'
            f"      <pubDate>{pubdate}</pubDate>\n"
            "    </item>"
        )

    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0">\n'
        "  <channel>\n"
        "    <title>ColorBob Free Printable Coloring Pages</title>\n"
        "    <link>https://www.colorbob.com/</link>\n"
        "    <description>64,000+ free printable A4 coloring pages &amp; online coloring studio.</description>\n"
        "    <language>en-us</language>\n"
        + "\n".join(xml_items)
        + "\n  </channel>\n</rss>\n"
    )
    RSS_PATH.write_text(xml, encoding="utf-8")
    used_ids.update(x["id"] for x in batch)
    HIST_PATH.write_text(json.dumps(sorted(used_ids), ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Rotated pinterest-rss.xml with {len(batch)} fresh items (total history: {len(used_ids)})")


if __name__ == "__main__":
    main()
