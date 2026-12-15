#!/usr/bin/env python3
"""Buduje stronę "Trzy głosy o futbolu" z pliku data.tsv.

Wejście:  data.tsv (kolumny: date, authors, type, medium, title, url, summary), config.json
Wyjście:  public/index.html, public/data.json, public/feed.xml, public/feed-<autor>.xml,
          public/og.png oraz public/m/<pid>/ (strona pod link we wpisie na X: podgląd z obrazkiem
          i przekierowanie do pozycji na liście, /#m-<pid>)

pid = pierwsze 10 znaków sha1 z adresu materiału, więc link do pozycji się nie zmienia,
nawet gdy poprawimy tytuł albo opis.
"""
import csv, json, html, pathlib, datetime, email.utils, hashlib, shutil

try:
    import og  # Pillow; bez niego strona buduje się bez obrazków pozycji
except Exception as e:  # noqa: BLE001
    og = None
    print(f"Uwaga: brak obrazków podglądu ({e}).")

ROOT = pathlib.Path(__file__).parent
OUT = ROOT / "public"
cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))

AUTHORS = {"stec": "Stec", "zachodny": "Zachodny", "zelazny": "Żelazny"}
CATEGORY = {
    "Artykuł": "teksty", "Felieton": "teksty", "Newsletter": "teksty", "Wpis na blogu": "teksty",
    "Podcast": "podcasty", "Podcast (gość)": "podcasty", "Podcast (wideo)": "podcasty",
    "Analiza wideo": "wideo", "Wideo (studio)": "wideo", "Reportaż wideo": "wideo", "Program TV": "wideo",
    "Magazyn": "ksiazki", "Książka": "ksiazki",
}


def load():
    rows = []
    with open(ROOT / "data.tsv", encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            if not r.get("date"):
                continue
            keys = [k for k, name in AUTHORS.items() if name in r["authors"]]
            r["keys"] = keys
            r["cat"] = CATEGORY.get(r["type"], "teksty")
            r["id"] = hashlib.sha1(r["url"].encode() + r["title"].encode()).hexdigest()[:10]
            r["pid"] = hashlib.sha1(r["url"].encode()).hexdigest()[:10]
            rows.append(r)
    rows.sort(key=lambda r: r["date"], reverse=True)
    return rows


def rss(items, title, link, self_url):
    def item(r):
        d = datetime.datetime.fromisoformat(r["date"]).replace(hour=12, tzinfo=datetime.timezone.utc)
        desc = f'{r["authors"]} · {r["medium"]} · {r["type"]}. {r["summary"]}'
        return (
            "<item>"
            f"<title>{html.escape(r['title'])}</title>"
            f"<link>{html.escape(r['url'])}</link>"
            f"<guid isPermaLink=\"false\">{r['id']}</guid>"
            f"<pubDate>{email.utils.format_datetime(d)}</pubDate>"
            f"<category>{html.escape(r['type'])}</category>"
            f"<description>{html.escape(desc)}</description>"
            "</item>"
        )
    now = email.utils.format_datetime(datetime.datetime.now(datetime.timezone.utc))
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>'
        f"<title>{html.escape(title)}</title><link>{html.escape(link)}</link>"
        f'<atom:link href="{html.escape(self_url)}" rel="self" type="application/rss+xml"/>'
        "<description>Nieoficjalny przegląd tekstów, podcastów i wideo Rafała Steca, Michała Zachodnego i Piotra Żelaznego.</description>"
        f"<language>pl</language><lastBuildDate>{now}</lastBuildDate>"
        + "".join(item(r) for r in items[:60])
        + "</channel></rss>\n"
    )


def share_page(r, base, has_img):
    """Strona /m/<pid>/: znaczniki podglądu dla X i przekierowanie do pozycji na liście."""
    e = lambda s: html.escape(s, quote=True)
    target = f"../../#m-{r['pid']}"
    desc = f'{r["authors"]} · {r["medium"]} · {r["type"]}. {r["summary"]}'
    if len(desc) > 200:
        desc = desc[:197].rsplit(" ", 1)[0] + "…"
    img = f"{base}/m/{r['pid']}/og.png" if has_img else f"{base}/og.png"
    title = f'{r["title"]} ({r["authors"]})'
    return f"""<!DOCTYPE html>
<html lang="pl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)} · {e(cfg["site_name"])}</title>
<meta name="description" content="{e(desc)}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="{e(cfg["site_name"])}">
<meta property="og:locale" content="pl_PL">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{e(base)}/m/{r['pid']}/">
<meta property="og:image" content="{e(img)}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{e(r["authors"] + ": " + r["title"])}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{e(title)}">
<meta name="twitter:description" content="{e(desc)}">
<meta name="twitter:image" content="{e(img)}">
<meta name="twitter:image:alt" content="{e(r["authors"] + ": " + r["title"])}">
<meta http-equiv="refresh" content="0; url={target}">
<script>location.replace("{target}");</script>
<style>body{{margin:0;padding:40px 20px;background:#0B120F;color:#EEF2EC;font:16px/1.5 system-ui,sans-serif}}a{{color:#D4F05A}}</style>
</head><body><p>Przechodzę do pozycji <a href="{target}">{e(r["title"])}</a> na stronie {e(cfg["site_name"])}…</p></body></html>
"""


def main():
    rows = load()
    OUT.mkdir(exist_ok=True)
    public = [{k: r[k] for k in ("id", "pid", "date", "authors", "keys", "type", "cat", "medium", "title", "url", "summary")} for r in rows]
    (OUT / "data.json").write_text(json.dumps(public, ensure_ascii=False, indent=0), encoding="utf-8")

    base = cfg.get("site_url", "").rstrip("/")
    feeds = {"feed.xml": (rows, cfg["site_name"])}
    for k, name in AUTHORS.items():
        feeds[f"feed-{k}.xml"] = ([r for r in rows if k in r["keys"]], f'{cfg["site_name"]}: {name}')
    for fname, (items, title) in feeds.items():
        (OUT / fname).write_text(rss(items, title, base or "https://example.invalid/", f"{base}/{fname}"), encoding="utf-8")

    # obrazki podglądu i strony /m/<pid>/ pod linki we wpisach na X
    static = ROOT / "static"
    if static.is_dir():
        for f in static.iterdir():
            if f.is_file():
                shutil.copy2(f, OUT / f.name)
    if og and not (OUT / "og.png").exists():
        og.site_card(OUT / "og.png")
    mdir = OUT / "m"
    if mdir.exists():
        shutil.rmtree(mdir)
    imgs = 0
    for r in rows:
        d = mdir / r["pid"]
        d.mkdir(parents=True, exist_ok=True)
        has_img = False
        if og:
            try:
                og.item_card(r, d / "og.png")
                has_img = True
                imgs += 1
            except Exception as e:  # noqa: BLE001
                print(f"Uwaga: obrazek dla {r['url']} nie powstał ({e}).")
        (d / "index.html").write_text(share_page(r, base, has_img), encoding="utf-8")

    page = (ROOT / "template.html").read_text(encoding="utf-8")
    page = page.replace("__SITE_URL__", html.escape(base, quote=True))
    page = page.replace("/*__DATA__*/[]", json.dumps(public, ensure_ascii=False))
    page = page.replace("/*__CONFIG__*/{}", json.dumps({
        "subscribeFormAction": cfg.get("subscribe_form_action", ""),
        "subscribePageUrl": cfg.get("subscribe_page_url", ""),
        "siteUrl": base,
        "contactEmail": cfg.get("contact_email", ""),
        "topics": cfg.get("topics", []),
        "goatcounter": cfg.get("goatcounter_code", ""),
        "built": datetime.date.today().isoformat(),
    }, ensure_ascii=False))
    (OUT / "index.html").write_text(page, encoding="utf-8")
    print(f"OK: {len(rows)} pozycji, {len(feeds)} kanały RSS, {imgs} obrazków podglądu -> {OUT}")


if __name__ == "__main__":
    main()
