"""data/mks.json 으로 /mks/ 목록과 상품 상세페이지, sitemap.xml 을 만듭니다.  실행: python3 tools/build_shop.py"""
import json, os, shutil
from html import escape as h
from urllib.parse import quote
S = 'https://en.rubiworkshop.com'
D = json.load(open('data/mks.json')); P = D['products']; B = D['brand']
GN = dict(D['groups'])

def ld(o): return '<script type="application/ld+json">' + json.dumps(o, ensure_ascii=False).replace('</', '<\\/') + '</script>'

def crumbs(items):
    return ld({'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': S + u} for i, (n, u) in enumerate(items)]})

def page(path, title, desc, img, alt, body, extra=''):
    url = S + path
    html = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{h(title)}</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="{h(desc)}">
<link rel="canonical" href="{url}">
<meta name="robots" content="index,follow,max-image-preview:large">
<link rel="icon" type="image/png" href="/images/favicon.png">
<link rel="apple-touch-icon" href="/images/apple-touch-icon.png">
<meta name="theme-color" content="#ffffff">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Rubi Workshop">
<meta property="og:locale" content="en_US">
<meta property="og:url" content="{url}">
<meta property="og:title" content="{h(title)}">
<meta property="og:description" content="{h(desc)}">
<meta property="og:image" content="{S}/{img}">
<meta property="og:image:alt" content="{h(alt)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{h(title)}">
<meta name="twitter:description" content="{h(desc)}">
<meta name="twitter:image" content="{S}/{img}">
{extra}
<script>document.documentElement.className='js'</script>
<link rel="stylesheet" href="/assets/site.css">
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header><div class="w">
  <div><button class="menu" id="menu" aria-expanded="false" aria-controls="nav">Menu</button>
  <nav class="main" id="nav" aria-label="Main"><a href="/#bikes">Bikes</a><a href="/#lookbook">Lookbook</a><a href="/#about">About</a><a href="/#shoes">Shoes</a><a href="/mks/" aria-current="true">MKS pedals</a><a href="/#showroom">Showroom</a><a href="/#contact">Contact</a></nav></div>
  <a href="/" aria-label="Rubi Workshop home"><img src="/images/logo.png" alt="Rubi Workshop" width="128" height="22"></a>
  <a class="lang" href="https://rubiworkshop.com/" lang="ko" hreflang="ko">한국어</a>
</div></header>
<main id="main">
{body}
</main>
<footer><div class="w ft">
  <div><b>Rubi Workshop</b><p>Rubi Building, 320 Sinbanpo-ro, Seocho-gu, Seoul<br>help@rubi.kr<br>Phone within Korea: 1551-5320</p></div>
  <div><a href="https://www.instagram.com/rubi.workshop">Instagram</a><a href="https://www.youtube.com/@rubiworkshop">YouTube</a><a href="https://www.facebook.com/rubiworkshop">Facebook</a></div>
  <div><a href="https://rubiworkshop.com/" lang="ko">한국어 사이트</a><a href="/mks/">MKS pedals</a></div>
</div></footer>
<script src="/assets/site.js" defer></script>
</body>
</html>
'''
    os.makedirs('.' + path, exist_ok=True)
    open('.' + path + 'index.html', 'w').write(html)

def card(p):
    n = len(p['colours'])
    sub = f'{n} colours' if n > 1 else dict(p['specs']).get('Platform') or p['specs'][0][1]
    if n == 1 and len(sub) > 34: sub = GN[p['group']]
    return f'''<a class="card" href="/mks/{p['slug']}/"><div class="ph"><img src="/{p['colours'][0]['image']}" alt="{B} {h(p['name'])}" loading="lazy" width="900" height="900"></div><b>{h(p['name'])}</b><span>{h(sub)}</span></a>'''

def fit(p):
    s = dict(p['specs']); g = p['group']; q = s.get('Quick release', '')
    if g in ('clips', 'tools', 'outdoor'): return []
    r = ['Fits cranks with a 9/16 inch pedal thread, which covers most adult bicycles. It does not fit one-piece cranks with a 1/2 inch thread.']
    if q:
        r.append('To fit an adapter for the first time you need a 15 mm pedal spanner no thicker than 3.2 mm, such as the MKS PT-2. An ordinary pedal wrench is too thick.')
        r.append('Ezy and Ezy Superior are different systems, and their adapters are not interchangeable.')
        if q.startswith('Ezy Superior'): r.append('Ezy Superior does not need stoppers. The original Ezy does.')
    else:
        r.append('Fit with a 15 mm pedal wrench and a thin layer of grease on the thread.')
    r.append('The left pedal has a reverse thread, so it tightens anticlockwise.')
    if 'up and cone' in s.get('Bearings', ''): r.append('Cup and cone bearings can be adjusted when play develops, and cleaned and greased again. That is how these pedals last.')
    return r

shutil.rmtree('mks', ignore_errors=True)
secs = ''.join(f'<section class="grp" id="{g}"><h2>{h(n)}</h2><div class="grid">' + ''.join(card(p) for p in P if p['group'] == g) + '</div></section>' for g, n in D['groups'])
flt = ''.join(f'<a href="#{g}">{h(n)}</a>' for g, n in D['groups'])
lst = ld({'@context': 'https://schema.org', '@type': 'ItemList', 'name': 'MKS pedals at Rubi Workshop', 'numberOfItems': len(P),
          'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'url': f"{S}/mks/{p['slug']}/", 'name': f"{B} {p['name']}"} for i, p in enumerate(P)]})
page('/mks/', 'MKS Pedals | Rubi Workshop, Seoul',
     f'{len(P)} MKS pedals, clips and tools at Rubi Workshop in Seoul: Sylvan, Lambda, Allways, Ezy Superior quick release and NJS track pedals, made in Japan.',
     'images/mks/factory.jpg', 'MKS pedal factory in Tokorozawa, Japan', f'''<div class="w"><p class="crumb"><a href="/">Home</a> / MKS</p>
<div class="intro"><div><h1>MKS pedals</h1><p>Mikashima has made pedals in Tokorozawa, Japan, since 1946. They are forged, machined and assembled in one factory, and built to be serviced for decades.</p><p>Rubi Workshop is the official MKS distributor in Korea. Write to us for price, stock and delivery.</p></div><img src="/images/mks/factory.jpg" alt="Inside the MKS pedal factory in Tokorozawa, Japan" width="1400" height="788"></div></div>
<div class="filter"><nav class="w" aria-label="Product groups">{flt}</nav></div>
<div class="w">{secs}</div>''', crumbs([('Home', '/'), ('MKS', '/mks/')]) + '\n' + lst)

for p in P:
    c = p['colours']; multi = len(c) > 1; full = f"{B} {p['name']}"; path = f"/mks/{p['slug']}/"
    alt = lambda x: full + (f", {x['name'].lower()}" if multi else '')
    sw = ''
    if multi:
        sw = f'<div class="cols"><p><span class="mute">Colour</span> <span id="colour">{h(c[0]["name"])}</span></p><div class="sw">' + ''.join(
            f'<button aria-pressed="{str(i == 0).lower()}" aria-label="{h(x["name"])}" data-src="/{x["image"]}" data-alt="{h(alt(x))}" data-name="{h(x["name"])}"><img src="/{x["image"]}" alt="" width="72" height="72"></button>' for i, x in enumerate(c)) + '</div></div>'
    rows = list(p['specs'])
    if multi: rows.append(['Colours', ', '.join(x['name'] for x in c)])
    if p['group'] not in ('clips', 'tools', 'outdoor'): rows.append(['Thread', '9/16 inch'])
    rows.append(['Made by', 'MKS, Japan'])
    mail = 'mailto:help@rubi.kr?subject=' + quote('Enquiry: ' + full)
    f = fit(p)
    same = [x for x in P if x['group'] == p['group'] and x is not p]
    base = p['name'].split(' Ezy')[0].replace(' One-side', '')
    kin = [x for x in P if x is not p and x['name'].split(' Ezy')[0].replace(' One-side', '') == base]
    i = [x['slug'] for x in P if x['group'] == p['group']].index(p['slug'])
    rot = same[i:] + same[:i]
    rel = (kin + [x for x in rot if x not in kin])[:4]
    prod = {'@context': 'https://schema.org', '@type': 'Product', 'name': full, 'brand': {'@type': 'Brand', 'name': B}, 'category': GN[p['group']],
            'description': ' '.join(p['desc']), 'image': [S + '/' + x['image'] for x in c], 'url': S + path,
            'additionalProperty': [{'@type': 'PropertyValue', 'name': k, 'value': v} for k, v in p['specs']]}
    d = p['desc'][0]; d = d if len(d) < 155 else d[:152].rsplit(' ', 1)[0] + '…'
    page(path, f'{full} | Rubi Workshop, Seoul', d, c[0]['image'], alt(c[0]), f'''<div class="w"><p class="crumb"><a href="/">Home</a> / <a href="/mks/">MKS</a> / <a href="/mks/#{p['group']}">{h(GN[p['group']])}</a></p>
<div class="pd"><div class="pic"><img id="photo" src="/{c[0]['image']}" alt="{h(alt(c[0]))}" width="900" height="900" fetchpriority="high"></div>
<div class="info"><p class="by">{B}</p><h1>{h(p['name'])}</h1><div class="txt">{''.join(f'<p>{h(t)}</p>' for t in p['desc'])}</div>{sw}
<a class="ask" id="ask" href="{mail}" data-base="{mail}">Ask about this product</a><p class="askn">Write to help@rubi.kr with your country, and we will reply with price, stock and delivery.</p>
<table>{''.join(f'<tr><th scope="row">{h(k)}</th><td>{h(v)}</td></tr>' for k, v in rows)}</table></div></div></div>
''' + (f'<section class="fit"><div class="w"><h2>Fitting and care</h2><ul>{"".join(f"<li>{h(t)}</li>" for t in f)}</ul></div></section>' if f else '') +
f'<section class="rel"><div class="w"><h2>You may also like</h2><div class="grid">{"".join(card(x) for x in rel)}</div></div></section>',
         crumbs([('Home', '/'), ('MKS', '/mks/'), (p['name'], path)]) + '\n' + ld(prod))

urls = ['/', '/mks/'] + [f"/mks/{p['slug']}/" for p in P]
open('sitemap.xml', 'w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(f'  <url><loc>{S}{u}</loc><lastmod>{D["updated"]}</lastmod></url>\n' for u in urls) + '</urlset>\n')
print(len(P), 'products,', len(urls), 'urls')
