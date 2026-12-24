// 실행: cd worker && node --test   (가짜 PayPal 응답으로 확인, 실제 통신 없음)
import test from 'node:test'; import assert from 'node:assert/strict';
import w, { quote, address } from '../index.js'; import shop from '../catalog.json' with { type: 'json' };
const S = 'https://en.rubiworkshop.com', on = Object.keys(shop.variants).find(k => shop.variants[k].stock), off = Object.keys(shop.variants).find(k => !shop.variants[k].stock);
const A = { name: 'Kenji Mori', phone: '+81 90 1234 5678', line1: '1-2-3 Shibuya', city: 'Shibuya', state: 'Tokyo', postal: '150-0002' };
const code = c => e => e.code === c;
const res = (o, s = 200) => new Response(JSON.stringify(o), { status: s });
const env = (h, x = {}) => { const calls = []; return { SITE: S, PAYPAL_ENV: 'sandbox', PAYPAL_CLIENT_ID: 'id', PAYPAL_SECRET: 'sec', calls, ...x,
  fetch: async (u, o) => { const p = new URL(u).pathname; if (p.endsWith('/token')) return res({ access_token: 't' }); calls.push([o.method, p, o.body && JSON.parse(o.body)]); return h(o.method, p); } }; };
const call = (e, p, b, origin = S) => w.fetch(new Request('https://x.dev' + p, { method: 'POST', headers: { origin }, body: JSON.stringify(b) }), e).then(async r => [r.status, await r.json(), r]);

test('금액과 배송비', () => { const v = shop.variants[on], q = quote({ country: 'JP', items: [{ id: on, qty: 2, price: 1 }] }); assert.equal(q.subtotal, v.cents * 2); assert.equal(q.total, q.subtotal + q.shipping); assert.equal(q.grams, v.grams * 2 + shop.packagingGrams); });
test('여덟 나라 모두 계산', () => { for (const c of ['JP', 'SG', 'HK', 'TW', 'AU', 'MY', 'ID', 'PH']) assert.ok(quote({ country: c, items: [{ id: on, qty: 1 }] }).shipping > 0); });
test('막아야 할 주문', () => {
  const q = (country, id, qty) => () => quote({ country, items: [{ id, qty }] });
  for (const c of ['US', '', 'constructor']) assert.throws(q(c, on, 1), code('COUNTRY'));
  assert.throws(q('JP', off, 1), code('SOLD_OUT')); assert.throws(q('JP', '999999', 1), code('UNKNOWN_ITEM')); assert.throws(q('JP', '__proto__', 1), code('UNKNOWN_ITEM'));
  for (const n of [0, -1, 1.5, '2', 99]) assert.throws(q('JP', on, n), code('BAD_QTY'));
  assert.throws(() => quote({ country: 'JP', items: Object.keys(shop.variants).filter(k => shop.variants[k].stock).slice(0, 25).map(id => ({ id, qty: 5 })) }), code('TOO_HEAVY'));
});
test('주소 확인', () => { address(A, 'JP'); address({ ...A, postal: '' }, 'HK'); assert.throws(() => address({ ...A, postal: '' }, 'JP'), code('ADDRESS')); assert.throws(() => address({ ...A, state: '' }, 'AU'), code('ADDRESS')); assert.throws(() => address({ ...A, line1: '渋谷' }, 'JP'), code('LATIN')); assert.throws(() => address({ ...A, phone: 'abc' }, 'JP'), code('PHONE')); });
test('PayPal로 보내는 합계가 맞음', async () => {
  const q = quote({ country: 'JP', items: [{ id: on, qty: 3 }] }), e = env(() => res({ id: 'ORDER1234567' }, 201));
  const [s, d] = await call(e, '/orders', { country: 'JP', items: [{ id: on, qty: 3 }], address: A, expected: q.total }); assert.equal(s, 200); assert.equal(d.id, 'ORDER1234567');
  const u = e.calls[0][2].purchase_units[0], sum = u.items.reduce((t, i) => t + i.unit_amount.value * i.quantity, 0);
  assert.equal(sum, +u.amount.breakdown.item_total.value); assert.equal(+u.amount.value, sum + +u.amount.breakdown.shipping.value); assert.equal(u.shipping.address.country_code, 'JP');
});
test('화면 금액과 다르면 시작 안 함', async () => { const e = env(() => res({})); const [s, d] = await call(e, '/orders', { country: 'JP', items: [{ id: on, qty: 1 }], address: A, expected: 100 }); assert.equal(s, 409); assert.equal(d.error, 'PRICE_CHANGED'); assert.equal(e.calls.length, 0); });
const done = st => ({ status: 'COMPLETED', purchase_units: [{ payments: { captures: [{ status: st, invoice_id: 'RW-1', amount: {} }] } }] });
const cap = '/orders/ORDER1234567/capture';
test('결제 완료, 보류', async () => { assert.deepEqual((await call(env(() => res(done('COMPLETED'), 201)), cap))[1].pending, false); assert.equal((await call(env(() => res(done('PENDING'), 201)), cap))[1].pending, true); });
test('거절', async () => { assert.equal((await call(env(() => res({ details: [{ issue: 'INSTRUMENT_DECLINED' }] }, 422)), cap))[0], 402); assert.equal((await call(env(() => res(done('DECLINED'), 201)), cap))[0], 402); });
test('응답이 끊겨도 완료된 결제를 찾음', async () => { const [s, d] = await call(env(m => m === 'POST' ? res({}, 500) : res(done('COMPLETED'))), cap); assert.equal(s, 200); assert.equal(d.order, 'RW-1'); });
test('승인 안 된 주문은 완료로 보지 않음', async () => assert.equal((await call(env(m => m === 'POST' ? res({}, 422) : res({ status: 'CREATED', purchase_units: [{}] })), cap))[0], 502));
test('다른 사이트의 요청과 임시 배송비 실결제 차단', async () => { assert.equal((await call(env(() => res({})), '/quote', {}, 'https://evil.com'))[0], 403);
  if (shop.ratesArePlaceholder) assert.equal((await call(env(() => res({}), { PAYPAL_ENV: 'live' }), '/quote', {}))[1].error, 'CLOSED'); });
