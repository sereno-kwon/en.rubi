"""data/mks.json 으로 /mks/ 목록과 상품 상세페이지, sitemap.xml 을 만듭니다.  실행: python3 tools/build_shop.py"""
import json, os, shutil
from html import escape as h
from urllib.parse import quote
S = 'https://en.rubiworkshop.com'
D = json.load(open('data/mks.json')); P = D['products']; B = D['brand']
GN = dict(D['groups'])

# 판매 설정: data/shop.json. open 이 false 이면 가격과 장바구니 없이 문의 방식으로 만듭니다.
import math, re
SH = json.load(open('data/shop.json')); OPEN = SH['open'] or os.environ.get('SHOP_OPEN') == '1'
API = os.environ.get('SHOP_API') or SH['api']
def cents(krw): return math.ceil(krw / (1 + SH['vat']) / SH['krwPerUsd']) * 100
def usd(c): return f'US${c // 100:,}'
def grams(p):
    w = dict(p['specs']).get('Weight', ''); m = re.search(r'(\d+) g', w)
    return int(m.group(1)) + 80 if m else SH['groupGrams'][p['group']]
V = {c['id']: {'name': f"{B} {p['name']}" + (f", {c['name']}" if len(p['colours']) > 1 else ''), 'cents': cents(SH['variants'][c['id']]['krw']),
               'grams': grams(p), 'stock': SH['variants'][c['id']]['stock']} for p in P for c in p['colours']}
json.dump({**{k: SH[k] for k in ('currency', 'maxQty', 'maxGrams', 'packagingGrams', 'countries', 'ratesArePlaceholder', 'rates')}, 'variants': V},
          open('worker/catalog.json', 'w'), ensure_ascii=False, indent=1)
def prange(p):
    q = sorted(V[c['id']]['cents'] for c in p['colours']); return usd(q[0]) if q[0] == q[-1] else 'From ' + usd(q[0])
def sold(p): return not any(V[c['id']]['stock'] for c in p['colours'])
CARTLINK = '<a class="cartl" href="/cart/">Cart <span data-count></span></a>' if OPEN else ''
SHOPJS = '\n<script src="/assets/shop.js" defer></script>' if OPEN else ''

def ld(o): return '<script type="application/ld+json">' + json.dumps(o, ensure_ascii=False).replace('</', '<\\/') + '</script>'

def crumbs(items):
    return ld({'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': S + u} for i, (n, u) in enumerate(items)]})

def page(path, title, desc, img, alt, body, extra='', index=True):
    url = S + path
    html = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{h(title)}</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="{h(desc)}">
<link rel="canonical" href="{url}">
<meta name="robots" content="{'index,follow,max-image-preview:large' if index else 'noindex'}">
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
  <div class="end">{CARTLINK}<a class="lang" href="https://rubiworkshop.com/" lang="ko" hreflang="ko">한국어</a></div>
</div></header>
<main id="main">
{body}
</main>
<footer><div class="w ft">
  <div><b>Rubi Workshop</b><p>Rubi Building, 320 Sinbanpo-ro, Seocho-gu, Seoul<br>help@rubi.kr<br>Phone within Korea: 1551-5320</p></div>
  <div><a href="https://www.instagram.com/rubi.workshop">Instagram</a><a href="https://www.youtube.com/@rubiworkshop">YouTube</a><a href="https://www.facebook.com/rubiworkshop">Facebook</a></div>
  <div><a href="https://rubiworkshop.com/" lang="ko">한국어 사이트</a><a href="/mks/">MKS pedals</a>{'<a href="/shipping-returns/">Shipping and returns</a>' if OPEN else ''}</div>
</div></footer>
<script src="/assets/site.js" defer></script>{SHOPJS}
</body>
</html>
'''
    os.makedirs('.' + path, exist_ok=True)
    open('.' + path + 'index.html', 'w').write(html)

def card(p):
    n = len(p['colours'])
    sub = f'{n} colours' if n > 1 else dict(p['specs']).get('Platform') or p['specs'][0][1]
    if n == 1 and len(sub) > 34: sub = GN[p['group']]
    pr = f'<span class="cp">{"Out of stock" if sold(p) else prange(p)}</span>' if OPEN else ''
    return f'''<a class="card" href="/mks/{p['slug']}/"><div class="ph"><img src="/{p['colours'][0]['image']}" alt="{B} {h(p['name'])}" loading="lazy" width="900" height="900"></div><b>{h(p['name'])}</b><span>{h(sub)}</span>{pr}</a>'''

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

for d in ('mks', 'cart', 'shipping-returns'): shutil.rmtree(d, ignore_errors=True)
secs = ''.join(f'<section class="grp" id="{g}"><h2>{h(n)}</h2><div class="grid">' + ''.join(card(p) for p in P if p['group'] == g) + '</div></section>' for g, n in D['groups'])
flt = ''.join(f'<a href="#{g}">{h(n)}</a>' for g, n in D['groups'])
lst = ld({'@context': 'https://schema.org', '@type': 'ItemList', 'name': 'MKS pedals at Rubi Workshop', 'numberOfItems': len(P),
          'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'url': f"{S}/mks/{p['slug']}/", 'name': f"{B} {p['name']}"} for i, p in enumerate(P)]})
page('/mks/', 'MKS Pedals | Rubi Workshop, Seoul',
     f'{len(P)} MKS pedals, clips and tools at Rubi Workshop in Seoul: Sylvan, Lambda, Allways, Ezy Superior quick release and NJS track pedals, made in Japan.',
     'images/mks/factory.jpg', 'MKS pedal factory in Tokorozawa, Japan', f'''<div class="w"><p class="crumb"><a href="/">Home</a> / MKS</p>
<div class="intro"><div><h1>MKS pedals</h1><p>Mikashima has made pedals in Tokorozawa, Japan, since 1946. They are forged, machined and assembled in one factory, and built to be serviced for decades.</p><p>Rubi Workshop is the official MKS distributor in Korea. {'We ship to eight countries in Asia and Oceania. <a href="/shipping-returns/">Shipping and returns</a>' if OPEN else 'Write to us for price, stock and delivery.'}</p></div><img src="/images/mks/factory.jpg" alt="Inside the MKS pedal factory in Tokorozawa, Japan" width="1400" height="788"></div></div>
<div class="filter"><nav class="w" aria-label="Product groups">{flt}</nav></div>
<div class="w">{secs}</div>''', crumbs([('Home', '/'), ('MKS', '/mks/')]) + '\n' + lst)

def buy(x):
    v = V[x['id']]
    return f' data-id="{x["id"]}" data-price="{usd(v["cents"])}" data-stock="{int(v["stock"])}"' if OPEN else ''

for p in P:
    c = p['colours']; first = next((i for i, x in enumerate(c) if V[x['id']]['stock']), 0) if OPEN else 0; f0 = c[first]; multi = len(c) > 1; full = f"{B} {p['name']}"; path = f"/mks/{p['slug']}/"
    alt = lambda x: full + (f", {x['name'].lower()}" if multi else '')
    sw = ''
    if multi:
        sw = f'<div class="cols"><p><span class="mute">Colour</span> <span id="colour">{h(f0["name"])}</span></p><div class="sw">' + ''.join(
            f'<button aria-pressed="{str(i == first).lower()}" aria-label="{h(x["name"])}" data-src="/{x["image"]}" data-alt="{h(alt(x))}" data-name="{h(x["name"])}"{buy(x)}><img src="/{x["image"]}" alt="" width="72" height="72"></button>' for i, x in enumerate(c)) + '</div></div>'
    rows = list(p['specs'])
    if multi: rows.append(['Colours', ', '.join(x['name'] for x in c)])
    if p['group'] not in ('clips', 'tools', 'outdoor'): rows.append(['Thread', '9/16 inch'])
    rows.append(['Made by', 'MKS, Japan'])
    mail = 'mailto:help@rubi.kr?subject=' + quote('Enquiry: ' + full)
    v0 = V[f0['id']]
    shopbox = f'''<p class="price" id="price">{usd(v0['cents'])}</p>
<button class="ask add" id="add"{buy(f0)}{'' if v0['stock'] else ' disabled'}>{'Add to cart' if v0['stock'] else 'Out of stock'}</button><p class="added" id="added" role="status"></p>
<p class="askn">Korean tax is not included in the price. Shipping is added in the cart. Import duty and tax are paid on delivery.</p>''' if OPEN else ''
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
    if OPEN: prod['offers'] = [{'@type': 'Offer', 'sku': x['id'], 'name': V[x['id']]['name'], 'price': f"{V[x['id']]['cents'] / 100:.2f}", 'priceCurrency': 'USD', 'url': S + path,
        'availability': 'https://schema.org/' + ('InStock' if V[x['id']]['stock'] else 'OutOfStock')} for x in c]
    d = p['desc'][0]; d = d if len(d) < 155 else d[:152].rsplit(' ', 1)[0] + '…'
    page(path, f'{full} | Rubi Workshop, Seoul', d, c[0]['image'], alt(c[0]), f'''<div class="w"><p class="crumb"><a href="/">Home</a> / <a href="/mks/">MKS</a> / <a href="/mks/#{p['group']}">{h(GN[p['group']])}</a></p>
<div class="pd"><div class="pic"><img id="photo" src="/{f0['image']}" alt="{h(alt(f0))}" width="900" height="900" fetchpriority="high"></div>
<div class="info"><p class="by">{B}</p><h1>{h(p['name'])}</h1><div class="txt">{''.join(f'<p>{h(t)}</p>' for t in p['desc'])}</div>{sw}
{shopbox}<a class="{'more' if OPEN else 'ask'}" id="ask" href="{mail}" data-base="{mail}">Ask about this product</a>{'' if OPEN else '<p class="askn">Write to help@rubi.kr with your country, and we will reply with price, stock and delivery.</p>'}
<table>{''.join(f'<tr><th scope="row">{h(k)}</th><td>{h(v)}</td></tr>' for k, v in rows)}</table></div></div></div>
''' + (f'<section class="fit"><div class="w"><h2>Fitting and care</h2><ul>{"".join(f"<li>{h(t)}</li>" for t in f)}</ul></div></section>' if f else '') +
f'<section class="rel"><div class="w"><h2>You may also like</h2><div class="grid">{"".join(card(x) for x in rel)}</div></div></section>',
         crumbs([('Home', '/'), ('MKS', '/mks/'), (p['name'], path)]) + '\n' + ld(prod))

if OPEN:
    names = [n for n, z in sorted(SH['countries'].values())]
    opts = ''.join(f'<option value="{k}">{h(v[0])}</option>' for k, v in sorted(SH['countries'].items(), key=lambda t: t[1][0]))
    json.dump({k: {'n': V[k]['name'], 'p': V[k]['cents'], 's': int(V[k]['stock']), 'i': '/' + c['image'], 'u': f"/mks/{p['slug']}/"} for p in P for c in p['colours'] for k in [c['id']]}, open('assets/catalog.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    fld = lambda i, n, ac, req=True, t='text', mx=100: f'<label for="{i}">{n}{"" if req else " <span>(optional)</span>"}<input id="{i}" name="{i}" type="{t}" autocomplete="{ac}" maxlength="{mx}"{" required" if req else ""}></label>'
    page('/cart/', 'Cart | Rubi Workshop, Seoul', 'Your cart at Rubi Workshop.', 'images/mks/factory.jpg', 'MKS pedal factory', f'''<div class="w cart" id="cart" data-api="{h(API)}" data-max="{SH['maxQty']}">
<h1>Cart</h1><p class="test" id="test" hidden>Test mode. No real payment is taken and nothing is shipped.</p>
<noscript><p>The cart needs JavaScript. You can also order by writing to help@rubi.kr.</p></noscript>
<div id="empty" hidden><p>Your cart is empty.</p><p><a class="more" href="/mks/">See MKS pedals</a></p></div>
<div id="done" hidden tabindex="-1"><h2>Thank you, your order is placed</h2><p>Order number <b id="ono"></b></p><p id="dmsg"></p><p>We normally pack within two working days, and will email you the FedEx tracking number. For any question, write to help@rubi.kr with the order number.</p></div>
<div id="full" class="cgrid" hidden><div><ul id="lines"></ul>
<form id="addr" novalidate><h2>Delivery address</h2><p class="askn">Please write in English letters. FedEx uses this address on the customs form.</p>
<label for="country">Country or region<select id="country" name="country" autocomplete="country" required><option value="">Choose</option>{opts}</select></label>
{fld('name', 'Full name', 'name')}{fld('phone', 'Phone, with country code', 'tel', True, 'tel', 25)}{fld('line1', 'Address', 'address-line1')}{fld('line2', 'Apartment, building', 'address-line2', False)}
<div class="two">{fld('city', 'City', 'address-level2')}{fld('state', 'State or province', 'address-level1', False)}</div>{fld('postal', 'Postal code', 'postal-code', True, 'text', 20)}</form></div>
<aside><h2>Summary</h2><dl><div><dt>Items</dt><dd id="sub"></dd></div><div><dt>FedEx shipping</dt><dd id="ship">Choose a country</dd></div><div class="tot"><dt>Total</dt><dd id="tot"></dd></div></dl>
<p class="askn">Import duty and tax are not included. The courier collects them from you on delivery.</p>
<p id="msg" class="msg" role="alert"></p>
<label class="agree"><input type="checkbox" id="agree"> <span>I have read the <a href="/shipping-returns/" target="_blank">shipping and returns policy</a>, and I will pay any import duty and tax.</span></label>
<div id="pp"></div></aside></div></div>''', index=False)
    page('/shipping-returns/', 'Shipping and Returns | Rubi Workshop, Seoul', 'Where Rubi Workshop ships, what it costs, who pays import duty, and how returns work.', 'images/mks/factory.jpg', 'MKS pedal factory', f'''<div class="w pol"><p class="crumb"><a href="/">Home</a> / Shipping and returns</p><h1>Shipping and returns</h1>
<h2>Where we ship</h2><p>{', '.join(names[:-1])} and {names[-1]}. For any other country, write to help@rubi.kr.</p>
<h2>Shipping cost and time</h2><p>We ship by FedEx from Seoul. The cart shows the cost for your country and the weight of your order before you pay. We normally pack within two working days, and email you the tracking number.</p>
<h2>Import duty and tax</h2><p>Prices do not include Korean tax. Your country may charge import duty, tax and a handling fee. You pay these to the courier, and we cannot know the exact amount in advance. If a parcel is refused because of these charges, we refund the order less the shipping cost both ways and any charges we have to pay.</p>
<h2>Bicycles and frames</h2><p>Bicycles, frames and heavy orders are quoted one by one. Write to help@rubi.kr with your country.</p>
<h2>Returns</h2><p>Write to us within 14 days of delivery. Items must be unused and in the original packaging. You pay the return shipping, and we refund the price of the items to your PayPal account.</p>
<h2>Damaged or wrong items</h2><p>Write to us with photos within 7 days of delivery. We pay the return shipping and send a replacement or a full refund.</p>
<h2>If something is out of stock</h2><p>We also sell in our Seoul showroom, so an item can sell out as you order. If that happens we write to you within two working days, and refund you in full unless you prefer to wait.</p>
<h2>Your details</h2><p>We use your name, address, phone and email to deliver your order. They are shared with PayPal for payment and FedEx for delivery and customs.</p></div>''', crumbs([('Home', '/'), ('Shipping and returns', '/shipping-returns/')]))

urls = ['/', '/mks/'] + (['/shipping-returns/'] if OPEN else []) + [f"/mks/{p['slug']}/" for p in P]
open('sitemap.xml', 'w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(f'  <url><loc>{S}{u}</loc><lastmod>{D["updated"]}</lastmod></url>\n' for u in urls) + '</urlset>\n')
print(len(P), 'products,', len(urls), 'urls')
