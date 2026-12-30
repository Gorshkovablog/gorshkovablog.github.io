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
about_title = "Анастасия Листова (Горшкова) — жена, мама и автор кулинарного блога"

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
        description = "Анастасия Листова (Горшкова) — жена, мама и кулинарный блогер из Владимира. Домашние рецепты с пошаговыми фотографиями, расчётом КБЖУ и идеями для семейного меню."
        for attr in ('name="description"', 'property="og:description"'):
            head = re.sub(f'<meta {attr} content="[^"]*">', f'<meta {attr} content="{description}">', head)
        intro = """<h1>Анастасия Листова (Горшкова)</h1>
    <p class="bio-note">Давайте знакомиться!</p>
    <p class="bio-intro">Меня зовут <strong>Анастасия Листова (Горшкова)</strong>. Я жена, мама двоих детей и автор кулинарного блога. Мне 41 год, я родилась во Владимире и до сих пор здесь живу.</p>
    <p class="bio-intro">С 2020 года я домохозяйка. Блог вырос из заметок в телефоне, куда я записывала, сколько чего положила, чтобы в следующий раз получилось так же.</p>
    <p class="bio-intro">Здесь я делюсь рецептами, которые готовлю дома для своей семьи. К каждому рецепту добавляю пошаговые фотографии, а где возможно — калорийность и КБЖУ на порцию.</p>
    """
        if 'id="bio-picks"' not in body:
            start = body.index('<p class="bio-note">Давайте знакомиться!</p>')
            end = body.index('<ul class="bio-social"', start)
            body = body[:start] + intro + body[end:]
            head += """<style>
.bio .bio-hero h1 + .bio-note{margin-top:20px}
.bio .bio-hero p.bio-intro{margin-top:14px;max-width:52ch;line-height:1.6}
#bio-picks{border-top:1px solid #dfd1c1}
#bio-picks h2{max-width:23ch;text-wrap:balance}
#bio-picks p{margin:22px 0;line-height:1.6}
#bio-picks ul{list-style:none;padding:0;margin:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,380px),1fr));gap:16px}
#bio-picks a{display:block;height:100%;padding:22px 26px;background:var(--tint);border-radius:18px;line-height:1.55}
#bio-picks strong{display:block;font:900 1.3rem/1.3 var(--display);margin-bottom:6px}
#bio-picks a:hover strong,#bio-picks a:focus-visible strong{text-decoration:underline;text-decoration-color:var(--orange);text-underline-offset:4px}
</style>"""
            picks = """<section class="bio-wrap bio-section" id="bio-picks">
<h2>С чего начать знакомство с моей кухней</h2>
<p>Если вы впервые заглянули ко мне в блог, вот несколько рецептов, с которых можно начать.</p>
<ul>
<li><a href="/recipes/ovsyanka-s-syrom-i-yaytsom/"><strong>Овсянка с сыром и яйцом</strong>Для тех, кому надоели сладкие завтраки.</a></li>
<li><a href="/recipes/kabachkovye-vafli-s-forelyu/"><strong>Кабачковые вафли с форелью</strong>Ещё один способ пристроить дачные кабачки.</a></li>
<li><a href="/recipes/kuritsa-v-medovo-soevom-souse-s-risom/"><strong>Курица в медово-соевом соусе</strong>Когда хочется чего-нибудь в азиатском стиле.</a></li>
<li><a href="/recipes/syrniki-s-rikottoi/"><strong>Сырники с рикоттой</strong>К утреннему кофе.</a></li>
</ul>
</section>"""
            body = body.replace('</main>', picks + '</main>', 1)
        profile = re.search(r'<script type="application/ld\+json">(.*?)</script>', head, re.S)
        data = json.loads(profile.group(1))
        data["mainEntity"]["alternateName"] = "Анастасия Горшкова"
        head = head[:profile.start(1)] + json.dumps(data, ensure_ascii=False) + head[profile.end(1):]
    # Keep the home page's "Листайте" anchor local to the book animation.
    body = re.sub(r'<a href="/?#about">Обо мне</a>', '<a href="/about/">Обо мне</a>', body)
    if page == about:
        body = body.replace('href="/assets/about/orange-casserole.jpg"',
                            'href="/recipes/tvorozhnaya-zapekanka-s-apelsinovoy-tsedroy/"')
        peach = '/recipes/tvorozhnaya-zapekanka-s-persikom/'
        if f'href="{peach}"' not in body:
            body = re.sub(r'(<figure><img src="/assets/about/casserole.jpg".*?</figure>)',
                          lambda m: f'<a href="{peach}">{m[1]}</a>', body, count=1, flags=re.S)
    if page.parent.parent == site / "recipes" and 'class="recipe-author-card"' not in body:
        marker = '<section class="related-recipes"'
        if marker not in body:
            marker = '</main>'
        if marker not in body:
            raise ValueError(f"Missing author card insertion point: {page}")
        head += """<style>
.recipe-author-card{display:flex;align-items:center;gap:26px;margin:48px auto 0;padding:26px 34px;border-radius:22px;background:var(--tint);color:var(--ink)}
.recipe-author-card .author-photo{width:98px;overflow:hidden;height:98px;object-fit:cover;object-position:center top;border-radius:50%;background:var(--cream);flex:none}
.recipe-author-card img{width:100%;height:100%;object-fit:cover;transform:scale(1.85);transform-origin:53% 24%}
.recipe-author-card small{display:block;font:400 14px/1.5 var(--body)}
.recipe-author-card strong{display:block;margin-top:3px;font:900 clamp(21px,2.1vw,30px)/1.2 var(--display)}
.recipe-author-card a{margin-left:auto;font:700 16px/1.5 var(--display);text-decoration:underline;text-decoration-color:#c95311;text-underline-offset:5px;white-space:nowrap}
.recipe-author-card a:hover{text-decoration-thickness:2px}
@media(max-width:800px){
.recipe-author-card{display:grid;grid-template-columns:66px 1fr;gap:10px 15px;padding:20px 16px;margin-top:32px}
.recipe-author-card .author-photo{width:66px;height:66px}
.recipe-author-card strong{font-size:19px}
.recipe-author-card a{grid-column:2;margin:0;justify-self:start;font-size:15px}
}
@media print{.recipe-author-card{break-inside:avoid}}
</style>"""
        card = """<aside class="recipe-author-card" aria-label="Автор рецепта">
<span class="author-photo"><img src="/assets/anastasia-listova-portrait.png" alt="" width="98" height="98" loading="lazy"></span>
<div><small>Автор рецепта</small><strong>Анастасия Листова (Горшкова)</strong></div>
<a href="/about/" rel="author">Обо мне <svg width="13" height="13" viewBox="0 0 16 16" aria-hidden="true"><path d="M2 14L14 2M4 2h10v10" fill="none" stroke="currentColor" stroke-width="1.7"/></svg></a>
</aside>"""
        body = body.replace(marker, card + marker, 1)
    page.write_text(head + closing_tag + body, encoding="utf-8")
    ElementTree.SubElement(ElementTree.SubElement(sitemap, "url"), "loc").text = url

ElementTree.indent(sitemap)
ElementTree.ElementTree(sitemap).write(site / "sitemap.xml", encoding="utf-8", xml_declaration=True)
(site / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {origin}/sitemap.xml\n", encoding="utf-8")


builder = Path(__file__).resolve().with_name("image-build")
subprocess.run(["npm", "ci", "--ignore-scripts", "--no-audit", "--no-fund"], cwd=builder, check=True)
subprocess.run(["node", str(builder / "optimize.cjs"), str(site), *map(str, pages)], check=True)
