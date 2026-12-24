{
const KEY='rubi-cart',$=id=>document.getElementById(id);
const read=()=>{try{const a=JSON.parse(localStorage.getItem(KEY));return Array.isArray(a)?a.filter(x=>x&&typeof x.id==='string'&&Number.isInteger(x.qty)&&x.qty>0):[]}catch{return[]}};
let mem=read();
const count=()=>{const n=mem.reduce((s,x)=>s+x.qty,0);document.querySelectorAll('[data-count]').forEach(e=>e.textContent=n||'')};
const save=a=>{mem=a;try{localStorage.setItem(KEY,JSON.stringify(a))}catch{}count()};
count();

/* 상품 페이지 */
const add=$('add');
if(add){
  document.querySelectorAll('.sw button').forEach(b=>b.addEventListener('click',()=>{
    add.dataset.id=b.dataset.id;$('price').textContent=b.dataset.price;$('added').textContent='';
    const ok=b.dataset.stock==='1';add.disabled=!ok;add.textContent=ok?'Add to cart':'Out of stock';
  }));
  add.onclick=()=>{
    const a=read(),x=a.find(i=>i.id===add.dataset.id);
    if(x&&x.qty>=5){$('added').textContent='You already have 5 in your cart.';return}
    x?x.qty++:a.push({id:add.dataset.id,qty:1});save(a);
    $('added').innerHTML='Added. <a href="/cart/">Go to cart</a>';
  };
}

/* 장바구니 */
const box=$('cart');
if(box)(async()=>{
  const API=box.dataset.api,MAX=+box.dataset.max,form=$('addr'),usd=c=>'US$'+(c/100).toLocaleString('en-US',{minimumFractionDigits:2});
  const msg=t=>{$('msg').textContent=t||''};
  let cat,q=null,seq=0,busy=false,finished=false,order='';
  const post=async(p,b)=>{
    const r=await fetch(API+p,{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(b||{})});
    const d=await r.json().catch(()=>({}));
    if(!r.ok){const e=new Error(d.message||'Something went wrong. Please try again.');e.known=true;e.code=d.error;throw e}
    return d;
  };
  const say=e=>msg(e.known?e.message:'We could not reach the shop. Please check your connection and try again.');
  try{cat=await(await fetch('/assets/catalog.json')).json()}catch{$('full').hidden=false;say({});return}
  const show=()=>{
    save(mem.filter(x=>cat[x.id]));
    const has=mem.length>0;$('empty').hidden=has||finished;$('full').hidden=!has||finished;
    $('lines').replaceChildren(...mem.map(x=>{
      const c=cat[x.id],li=document.createElement('li');
      li.innerHTML='<img alt="" width="84" height="84"><div><a></a><div class="q"><select></select><button type="button">Remove</button></div></div><span></span>';
      li.querySelector('img').src=c.i;const a=li.querySelector('a');a.href=c.u;a.textContent=c.n+(c.s?'':' (out of stock)');
      const s=li.querySelector('select');s.setAttribute('aria-label','Quantity, '+c.n);
      for(let i=1;i<=Math.max(MAX,x.qty);i++)s.add(new Option(i,i,false,i===x.qty));
      s.onchange=()=>{x.qty=+s.value;save(mem);show()};
      const b=li.querySelector('button');b.setAttribute('aria-label','Remove '+c.n);b.onclick=()=>{save(mem.filter(y=>y!==x));show()};
      li.lastElementChild.textContent=usd(c.p*x.qty);return li;
    }));
    $('sub').textContent=usd(mem.reduce((s,x)=>s+cat[x.id].p*x.qty,0));
    if(has)price();
  };
  const price=async()=>{
    const n=++seq,country=form.country.value;q=null;$('tot').textContent='';msg('');
    $('ship').textContent=country?'Calculating':'Choose a country';if(!country)return;
    try{const r=await post('/quote',{country,items:mem});if(n!==seq)return;q=r;$('sub').textContent=usd(r.subtotal);$('ship').textContent=usd(r.shipping);$('tot').textContent=usd(r.total)}
    catch(e){if(n!==seq)return;$('ship').textContent='';say(e)}
  };
  const need=()=>{form.postal.required=form.country.value!=='HK';form.state.required=form.country.value==='AU'};
  const ready=()=>{
    need();let bad=null;for(const f of form.elements){const b=f.willValidate&&(!f.checkValidity()||(f.required&&!f.value.trim()));f.toggleAttribute&&f.setAttribute('aria-invalid',!!b);if(b&&!bad)bad=f}
    if(bad){msg('Please fill in the delivery address.');bad.focus();return false}
    if(!q){if(!$('msg').textContent)msg('Please wait for the shipping cost, then try again.');return false}
    if(!$('agree').checked){msg('Please read and accept the shipping and returns policy.');$('agree').focus();return false}
    msg('');return true;
  };
  form.country.onchange=()=>{need();price()};form.onsubmit=e=>e.preventDefault();
  form.oninput=e=>e.target.removeAttribute('aria-invalid');
  show();
  if(!mem.length)return;
  try{
    const r=await fetch(API+'/config');if(!r.ok)throw 0;const c=await r.json();$('test').hidden=!c.test;
    if(!window.paypal)await new Promise((ok,no)=>{const s=document.createElement('script');s.src='https://www.paypal.com/sdk/js?'+new URLSearchParams({'client-id':c.clientId,currency:c.currency,intent:'capture',components:'buttons'});s.onload=ok;s.onerror=no;document.head.append(s)});
    await paypal.Buttons({
      style:{shape:'rect',color:'black',height:48},
      onClick:(d,a)=>ready()?a.resolve():a.reject(),
      createOrder:async()=>{
        const f=Object.fromEntries(new FormData(form));
        try{const o=await post('/orders',{country:f.country,items:mem,address:f,expected:q.total});order=o.order;return o.id}
        catch(e){if(e.code==='PRICE_CHANGED')await price();say(e);e.shown=true;throw e}
      },
      onApprove:async(d,a)=>{
        if(busy)return;busy=true;
        try{const r=await post('/orders/'+d.orderID+'/capture');finished=true;save([]);show();$('done').hidden=false;$('ono').textContent=r.order;
          $('dmsg').textContent=r.pending?'PayPal is still reviewing the payment. We will ship as soon as it clears.':'PayPal will email your receipt.';$('done').focus()}
        catch(e){if(e.code==='DECLINED'){say(e);busy=false;return a.restart()}
          msg(e.known?e.message:'We could not confirm the payment. Please check your PayPal account before trying again, or write to help@rubi.kr with order number '+order+'.')}
        busy=false;
      },
      onCancel:()=>msg('Payment was cancelled. You have not been charged.'),
      onError:()=>{if(!$('msg').textContent)msg('PayPal could not open. Please try again, or write to help@rubi.kr.')}
    }).render('#pp');
  }catch{msg('Online payment is not available right now. You can order by writing to help@rubi.kr.')}
})();
}
