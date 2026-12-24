// en.rubiworkshop.com 주문 서버 (Cloudflare Worker)
// 금액은 모두 여기서 계산합니다. 브라우저가 보낸 가격은 받지 않습니다.
import shop from './catalog.json' with { type: 'json' };

const PP = { live: 'https://api-m.paypal.com', sandbox: 'https://api-m.sandbox.paypal.com' };
class Bad extends Error { constructor(code, msg, status = 400) { super(msg); this.code = code; this.status = status; } }
const usd = c => (c / 100).toFixed(2);
const money = c => ({ currency_code: shop.currency, value: usd(c) });

export function quote(input) {
  const country = String(input?.country || '');
  const dest = Object.hasOwn(shop.countries, country) ? shop.countries[country] : null;
  const src = input?.items;
  if (!Array.isArray(src) || !src.length || src.length > 30) throw new Bad('EMPTY', 'Your cart is empty.');
  const qty = new Map();
  for (const it of src) {
    const id = String(it?.id), n = it?.qty;
    if (!Object.hasOwn(shop.variants, id)) throw new Bad('UNKNOWN_ITEM', 'An item in your cart is no longer listed.');
    if (!Number.isInteger(n) || n < 1) throw new Bad('BAD_QTY', 'Please check the quantities in your cart.');
    qty.set(id, (qty.get(id) || 0) + n);
  }
  let subtotal = 0, grams = shop.packagingGrams;
  const lines = [];
  for (const [id, n] of qty) {
    const v = shop.variants[id];
    if (!v.stock) throw new Bad('SOLD_OUT', `${v.name} is out of stock. Please remove it from your cart.`);
    if (n > shop.maxQty) throw new Bad('BAD_QTY', `For more than ${shop.maxQty} of one item, please write to help@rubi.kr.`);
    subtotal += v.cents * n; grams += v.grams * n;
    lines.push({ id, name: v.name, qty: n, cents: v.cents });
  }
  if (!dest) throw new Bad('COUNTRY', 'We do not ship to this country yet. Please write to help@rubi.kr.');
  const band = grams <= shop.maxGrams && shop.rates[dest[1]].find(r => grams <= r[0]);
  if (!band) throw new Bad('TOO_HEAVY', 'This order is too heavy for our standard rates. Please write to help@rubi.kr for a quote.');
  const shipping = Math.round(band[1] * 100);
  return { country, lines, grams, subtotal, shipping, total: subtotal + shipping, currency: shop.currency };
}

export function address(a, country) {
  const t = (k, max, need = true) => {
    const v = String(a?.[k] ?? '').replace(/[\u0000-\u001f\u007f]+/g, ' ').trim();
    if (need && !v) throw new Bad('ADDRESS', 'Please fill in every required field.');
    if (v.length > max) throw new Bad('ADDRESS', 'One of the address lines is too long.');
    return v;
  };
  // FedEx 세관 서류에 쓰므로 영문 주소만 받습니다.
  const r = { name: t('name', 100), phone: t('phone', 25), line1: t('line1', 100), line2: t('line2', 100, false),
    city: t('city', 100), state: t('state', 100, country === 'AU'), postal: t('postal', 20, country !== 'HK') };
  if (!/^\+?[0-9 ()-]{6,25}$/.test(r.phone)) throw new Bad('PHONE', 'Please enter a phone number the courier can call.');
  if (!/^[\u0020-\u024f\u2018\u2019]*$/.test(r.name + r.line1 + r.line2 + r.city + r.state + r.postal)) throw new Bad('LATIN', 'Please write the name and address in English letters, as they appear on the customs form.');
  return r;
}

async function pp(env, path, { body, id } = {}) {
  const base = PP[env.PAYPAL_ENV === 'live' ? 'live' : 'sandbox'];
  const f = env.fetch || fetch;
  const tk = await f(base + '/v1/oauth2/token', { method: 'POST', body: 'grant_type=client_credentials',
    headers: { authorization: 'Basic ' + btoa(env.PAYPAL_CLIENT_ID + ':' + env.PAYPAL_SECRET), 'content-type': 'application/x-www-form-urlencoded' } });
  if (!tk.ok) throw new Bad('PAYPAL', 'Payment is not available right now. Please try again later.', 502);
  const { access_token } = await tk.json();
  const r = await f(base + path, { method: body ? 'POST' : 'GET', body: body && JSON.stringify(body),
    headers: { authorization: 'Bearer ' + access_token, 'content-type': 'application/json', ...(id && { 'PayPal-Request-Id': id }) } });
  return { ok: r.ok, status: r.status, data: await r.json().catch(() => ({})) };
}

const failed = r => { console.error('paypal', r.status, r.data?.debug_id, JSON.stringify(r.data?.details || '')); return r.data?.details?.[0]?.issue; };

export async function createOrder(env, input) {
  const q = quote(input), a = address(input.address, q.country);
  // 화면에 보여 준 금액과 다르면 결제를 시작하지 않습니다.
  if (input.expected !== q.total) throw new Bad('PRICE_CHANGED', 'The total has changed. Please check it and try again.', 409);
  const no = 'RW-' + new Date().toISOString().slice(2, 10).replaceAll('-', '') + '-' + crypto.randomUUID().slice(0, 6).toUpperCase();
  const r = await pp(env, '/v2/checkout/orders', { id: no, body: {
    intent: 'CAPTURE',
    purchase_units: [{
      invoice_id: no, custom_id: `${q.country}|${a.phone}`, description: 'Rubi Workshop order ' + no,
      amount: { ...money(q.total), breakdown: { item_total: money(q.subtotal), shipping: money(q.shipping) } },
      items: q.lines.map(l => ({ name: l.name.slice(0, 127), sku: l.id, quantity: String(l.qty), unit_amount: money(l.cents), category: 'PHYSICAL_GOODS' })),
      shipping: { name: { full_name: a.name }, address: { address_line_1: a.line1, ...(a.line2 && { address_line_2: a.line2 }), admin_area_2: a.city,
        ...(a.state && { admin_area_1: a.state }), ...(a.postal && { postal_code: a.postal }), country_code: q.country } },
    }],
    payment_source: { paypal: { experience_context: { brand_name: 'Rubi Workshop', shipping_preference: 'SET_PROVIDED_ADDRESS', user_action: 'PAY_NOW',
      return_url: env.SITE + '/cart/', cancel_url: env.SITE + '/cart/' } } },
  } });
  if (!r.ok) {
    const issue = failed(r) || '';
    if (/ADDRESS|POSTAL|CITY|STATE|COUNTRY/.test(issue)) throw new Bad('ADDRESS', 'PayPal could not confirm this address. Please check the city, state and postal code.');
    throw new Bad('PAYPAL', 'Payment could not be started. You have not been charged.', 502);
  }
  return { id: r.data.id, order: no };
}

export async function captureOrder(env, id) {
  const path = '/v2/checkout/orders/' + id;
  let r = await pp(env, path + '/capture', { id: 'cap-' + id, body: {} });
  if (!r.ok) {
    const issue = failed(r);
    if (issue === 'INSTRUMENT_DECLINED') throw new Bad('DECLINED', 'PayPal declined this payment method. Please choose another.', 402);
    // 응답만 끊기고 결제는 끝난 경우를 확인합니다.
    r = await pp(env, path);
    if (!r.ok) throw new Bad('UNKNOWN', 'We could not confirm the payment. Please check your PayPal account before trying again, or write to help@rubi.kr.', 502);
  }
  const u = r.data.purchase_units?.[0], c = u?.payments?.captures?.[0];
  if (r.data.status !== 'COMPLETED' || !c) throw new Bad('UNKNOWN', 'We could not confirm the payment. Please check your PayPal account before trying again, or write to help@rubi.kr.', 502);
  if (c.status === 'DECLINED' || c.status === 'FAILED') throw new Bad('DECLINED', 'The payment was declined. Please choose another method.', 402);
  return { order: c.invoice_id || u.invoice_id || id, pending: c.status !== 'COMPLETED', total: c.amount };
}

export default {
  async fetch(req, env) {
    const url = new URL(req.url), origin = req.headers.get('origin');
    const allow = [env.SITE, ...(env.TEST_ORIGIN ? [env.TEST_ORIGIN] : [])];
    const head = { 'content-type': 'application/json', 'cache-control': 'no-store', vary: 'Origin',
      ...(allow.includes(origin) && { 'access-control-allow-origin': origin, 'access-control-allow-methods': 'GET,POST', 'access-control-allow-headers': 'content-type' }) };
    const out = (o, status = 200) => new Response(JSON.stringify(o), { status, headers: head });
    if (req.method === 'OPTIONS') return new Response(null, { status: 204, headers: head });
    try {
      if (req.method === 'GET' && url.pathname === '/config') return out({ clientId: env.PAYPAL_CLIENT_ID, currency: shop.currency, test: env.PAYPAL_ENV !== 'live' });
      if (req.method !== 'POST') return out({ error: 'NOT_FOUND' }, 404);
      if (!allow.includes(origin)) return out({ error: 'ORIGIN' }, 403);
      // 임시 배송비가 남아 있으면 실제 결제를 막습니다.
      if (env.PAYPAL_ENV === 'live' && shop.ratesArePlaceholder) throw new Bad('CLOSED', 'Online payment is not open yet.', 503);
      const m = url.pathname.match(/^\/orders\/([A-Z0-9]{10,36})\/capture$/);
      if (m) return out(await captureOrder(env, m[1]));
      const text = await req.text();
      if (text.length > 20000) throw new Bad('BAD_REQUEST', 'Request too large.', 413);
      let body; try { body = JSON.parse(text); } catch { throw new Bad('BAD_REQUEST', 'Invalid request.'); }
      if (url.pathname === '/quote') return out(quote(body));
      if (url.pathname === '/orders') return out(await createOrder(env, body));
      return out({ error: 'NOT_FOUND' }, 404);
    } catch (e) {
      if (e instanceof Bad) return out({ error: e.code, message: e.message }, e.status);
      console.error(e); return out({ error: 'SERVER', message: 'Something went wrong. Please try again, or write to help@rubi.kr.' }, 500);
    }
  },
};
