# -*- coding: utf-8 -*-
"""
4-Topic Pinterest RSS Rotator (25 items x 4 boards = 100 items total per run)
Runs twice weekly (Mon & Thu 11:00 KST) via GitHub Actions.
Feeds:
  - rss-animals.xml    (animals, dinosaurs)
  - rss-characters.xml (characters, anime, heroes)
  - rss-holidays.xml   (holidays, seasons, santa, letters)
  - rss-crafts.xml     (A4 paper crafts, keycaps, squishies, boxes, bookmarks, crowns + mandala)
"""
import json
import time
import urllib.parse
from pathlib import Path
from xml.sax.saxutils import escape as xe

ROOT = Path(__file__).resolve().parent.parent
R2 = "https://pub-e5864db5cb104b7588b15eea1db1a202.r2.dev/colorbob/"
HIST_PATH = ROOT / "scripts" / "pinterest_rss_history.json"
BATCH_PER_FEED = 20

FEED_SPECS = [
    (
        "rss-animals.xml",
        "ColorBob Dinosaur & Animal Coloring Pages",
        "Free printable A4 dinosaur, puppy, cat, and animal coloring pages at colorbob.com.",
        lambda x: x.get("theme") == "animals",
    ),
    (
        "rss-characters.xml",
        "ColorBob Anime & Character Coloring Pages",
        "Free printable A4 anime, cartoon, and character coloring pages at colorbob.com.",
        lambda x: x.get("theme") == "characters" and not x["id"].startswith("cb-objects-craft-"),
    ),
    (
        "rss-holidays.xml",
        "ColorBob Christmas & Holiday Coloring Pages",
        "Free printable A4 Christmas, Santa letter, Halloween, and seasonal coloring pages at colorbob.com.",
        lambda x: x.get("theme") == "holidays",
    ),
    (
        "rss-crafts.xml",
        "ColorBob Paper Crafts & Keycap Templates",
        "Free printable A4 paper keycap, squishy, box, bookmark, and crown crafts at colorbob.com.",
        lambda x: x["id"].startswith("cb-objects-craft-") or x["id"] == "cb-objects-keycap-9set" or x.get("theme") == "korea",
    ),
    (
        "rss-mandala-learning.xml",
        "ColorBob Mandala & Kids Learning Worksheets",
        "Free printable A4 adult mandalas, alphabet, numbers, maze, and sudoku worksheets at colorbob.com.",
        lambda x: x.get("theme") in ("mandala", "learning", "maze", "sudoku", "words"),
    ),
]


def build_feed_xml(title, desc, batch, pubdate):
    xml_items = []
    for x in batch:
        t = x.get("title", {})
        en = (t.get("en") or t.get("ko") or x["id"]).strip()
        q = urllib.parse.quote(en.split()[0] if en.split() else "coloring")
        img = R2 + x["imageSrc"].lstrip("/")
        link = f"https://www.colorbob.com/?lang=en&q={q}"
        item_desc = f"{en} - Free printable A4 sheet. Print or color online at colorbob.com."
        xml_items.append(
            "    <item>\n"
            f"      <title>{xe(en + ' - Free Printable Sheet')}</title>\n"
            f"      <link>{xe(link)}</link>\n"
            f'      <guid isPermaLink="false">{xe(x["id"])}</guid>\n'
            f"      <description>{xe(item_desc)}</description>\n"
            f'      <enclosure url="{xe(img)}" type="image/png" length="50000" />\n'
            f"      <pubDate>{pubdate}</pubDate>\n"
            "    </item>"
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0">\n'
        "  <channel>\n"
        f"    <title>{xe(title)}</title>\n"
        "    <link>https://www.colorbob.com/</link>\n"
        f"    <description>{xe(desc)}</description>\n"
        "    <language>en-us</language>\n"
        + "\n".join(xml_items)
        + "\n  </channel>\n</rss>\n"
    )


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

    pubdate = time.strftime("%a, %d %b %Y %H:%M:%S +0000", time.gmtime())
    for fname, title, desc, pred in FEED_SPECS:
        pool = [x for x in approved if pred(x) and x["id"] not in used_ids]
        if len(pool) < BATCH_PER_FEED:
            # Top up from already-rotated pool only if exhausted
            pool = [x for x in approved if pred(x)]
        # Prefer crisp cb-/korea-/mandala- or mm- or sc-
        pool.sort(key=lambda x: 0 if x["id"].startswith(("cb-", "mandala-")) else (1 if x["id"].startswith("mm-") else 2))
        batch = pool[:BATCH_PER_FEED]
        xml = build_feed_xml(title, desc, batch, pubdate)
        (ROOT / fname).write_text(xml, encoding="utf-8")
        used_ids.update(x["id"] for x in batch)
        print(f"Updated {fname}: {len(batch)} items")

    HIST_PATH.write_text(json.dumps(sorted(used_ids), ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Total tracked history: {len(used_ids)}")


if __name__ == "__main__":
    main()
