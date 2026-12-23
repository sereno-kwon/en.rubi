{
const nav=document.getElementById('nav'),menu=document.getElementById('menu');
if(menu)menu.onclick=()=>{const o=nav.classList.toggle('open');menu.setAttribute('aria-expanded',o);menu.textContent=o?'Close':'Menu'};
const main=document.getElementById('photo'),label=document.getElementById('colour'),ask=document.getElementById('ask');
document.querySelectorAll('.sw button').forEach(b=>b.onclick=()=>{
  document.querySelectorAll('.sw button').forEach(x=>x.setAttribute('aria-pressed',x===b));
  main.src=b.dataset.src;main.alt=b.dataset.alt;label.textContent=b.dataset.name;
  ask.href=ask.dataset.base+encodeURIComponent(', '+b.dataset.name);
});
const links=[...document.querySelectorAll('.filter a')];
if(links.length){const io=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting)links.forEach(a=>{const on=a.hash==='#'+e.target.id;a.classList.toggle('on',on);if(on&&a.offsetLeft)a.parentElement.scrollLeft=a.offsetLeft-40})}),{rootMargin:'-140px 0px -70% 0px'});document.querySelectorAll('.grp').forEach(s=>io.observe(s))}
}
