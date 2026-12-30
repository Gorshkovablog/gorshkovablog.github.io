"""Apply the search settings for the public GitHub Pages build."""

import json
import re
import subprocess
import sys
import shutil
from pathlib import Path
from xml.etree import ElementTree


origin = "https://gorshkovablog.github.io"
site = Path(sys.argv[1])
# Add new recipes and updated indexes before enumerating canonical URLs.
overlay = Path(__file__).with_name("site-overlay")
if overlay.is_dir():
    shutil.copytree(overlay, site, dirs_exist_ok=True)
pages = [site / path for path in ("index.html", "about/index.html", "recipes/index.html")]
pages.extend(sorted(site.glob("recipes/*/index.html")))
about = site / "about/index.html"
about_title = "Анастасия Горшкова (Листова) — биография и семья"

sitemap = ElementTree.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
for page in pages:
    head, closing_tag, body = page.read_text(encoding="utf-8").partition("</head>")
    url = origin + "/" + page.relative_to(site).as_posix().removesuffix("index.html")
    if not closing_tag or f'<link rel="canonical" href="{url}">' not in head:
        raise ValueError(f"Missing head or unexpected canonical: {page}")

    head = head.replace('<meta name="robots" content="noindex,nofollow">', "")
    if page == site / "index.html":
        author = {"@id": origin + "/about/#anastasia", "@type": "Person",
                  "name": "Анастасия Листова (Горшкова)", "url": origin + "/about/"}
        graph = {"@context": "https://schema.org", "@graph": [
            {"@type": "WebSite", "@id": url + "#website", "url": url,
             "name": author["name"], "alternateName": "Анастасия Листова",
             "inLanguage": "ru-RU", "author": author},
            {"@type": "WebPage", "@id": url + "#webpage", "url": url,
             "name": "Анастасия Листова (Горшкова) — официальный сайт",
             "inLanguage": "ru-RU", "isPartOf": {"@id": url + "#website"},
             "author": {"@id": author["@id"]}}
        ]}
        head = re.sub(r'<script id="home-schema".*?</script>', "", head, flags=re.S)
        head += '<script id="home-schema" type="application/ld+json">' + json.dumps(graph, ensure_ascii=False) + "</script>"
    if page == about:
        head = re.sub(r"<title>[^<]+</title>", f"<title>{about_title}</title>", head)
        head = re.sub(r'<meta property="og:title" content="[^"]+">',
                      f'<meta property="og:title" content="{about_title}">', head)
        profile = re.search(r'<script type="application/ld\+json">(.*?)</script>', head, re.S)
        data = json.loads(profile.group(1))
        data["mainEntity"]["alternateName"] = "Анастасия Горшкова"
        head = head[:profile.start(1)] + json.dumps(data, ensure_ascii=False) + head[profile.end(1):]
    page.write_text(head + closing_tag + body, encoding="utf-8")
    ElementTree.SubElement(ElementTree.SubElement(sitemap, "url"), "loc").text = url

ElementTree.indent(sitemap)
ElementTree.ElementTree(sitemap).write(site / "sitemap.xml", encoding="utf-8", xml_declaration=True)
(site / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {origin}/sitemap.xml\n", encoding="utf-8")


builder = Path(__file__).resolve().with_name("image-build")
subprocess.run(["npm", "ci", "--ignore-scripts", "--no-audit", "--no-fund"], cwd=builder, check=True)
subprocess.run(["node", str(builder / "optimize.cjs"), str(site), *map(str, pages)], check=True)
