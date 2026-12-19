// Photo sliders on listing pages and cards: invisible left/right arrows, swipe, keys.
document.querySelectorAll('.sl').forEach(sl=>{
  const imgs=[...sl.querySelectorAll('img')];if(imgs.length<2)return;
  let i=0;const dots=[...sl.querySelectorAll('.dots i')],cnt=sl.querySelector('.cnt');
  const go=d=>{imgs[i].hidden=true;i=(i+d+imgs.length)%imgs.length;imgs[i].hidden=false;
    dots.forEach((t,k)=>t.classList.toggle('on',k===i));if(cnt)cnt.textContent=(i+1)+' / '+imgs.length};
  dots[0]&&dots[0].classList.add('on');
  sl.querySelectorAll('.sa').forEach(b=>b.addEventListener('click',e=>{e.preventDefault();e.stopPropagation();go(b.classList.contains('l')?-1:1)}));
  if(sl.classList.contains('big')){imgs.forEach(im=>im.addEventListener('click',e=>{const r=im.getBoundingClientRect();go(e.clientX-r.left<r.width/3?-1:1)}));
    addEventListener('keydown',e=>{if(e.key==='ArrowLeft')go(-1);if(e.key==='ArrowRight')go(1)})}
  let x0=null;sl.addEventListener('touchstart',e=>{x0=e.touches[0].clientX},{passive:true});
  sl.addEventListener('touchend',e=>{if(x0===null)return;const dx=e.changedTouches[0].clientX-x0;if(Math.abs(dx)>40){e.preventDefault();go(dx<0?1:-1)}x0=null});
});

// First Look: build a WhatsApp message from the form.
document.querySelectorAll('.flf').forEach(f=>f.addEventListener('submit',ev=>{
  ev.preventDefault();const d=Object.fromEntries(new FormData(f));const ar=f.dataset.lang==='ar';
  const L=ar?['أرغب في تلقي العقارات الجديدة أولاً (أول نظرة).','النوع','المنطقة','الغرف','الميزانية','الاسم','إيجار','شراء','أي']:['Please add me to First Look alerts.','Looking to','Area','Bedrooms','Budget (BHD)','Name','Rent','Buy','Any'];
  const msg=[L[0],`${L[1]}: ${d.deal==='buy'?L[7]:L[6]}`,`${L[2]}: ${d.area||L[8]}`,`${L[3]}: ${d.beds||L[8]}`,d.budget?`${L[4]}: ${d.budget}`:'',d.name?`${L[5]}: ${d.name}`:'',location.href].filter(Boolean).join('\n');
  window.open('https://wa.me/'+f.dataset.wa+'?text='+encodeURIComponent(msg),'_blank','noopener');
}));

// Share: copy link and the phone's own share sheet (Instagram, Messages, etc.).
document.querySelectorAll('[data-copy]').forEach(b=>b.addEventListener('click',async()=>{const ar=document.documentElement.lang==='ar';
  try{await navigator.clipboard.writeText(b.dataset.copy);const o=b.textContent;b.textContent=ar?'تم النسخ ✓':'Copied ✓';setTimeout(()=>b.textContent=o,1800)}catch(_){prompt(ar?'انسخ الرابط':'Copy this link',b.dataset.copy)}}));
document.querySelectorAll('[data-native]').forEach(b=>{if(!navigator.share)return;b.hidden=false;
  b.addEventListener('click',()=>navigator.share({title:b.dataset.title,url:b.dataset.native}).catch(()=>{}))});

// Mortgage estimate on sale listings.
document.querySelectorAll('.mort[data-pr]').forEach(m=>{const pr=+m.dataset.pr,ar=m.dataset.lang==='ar',out=m.querySelector('.mout');
  const calc=()=>{const v=n=>+m.querySelector(`[name=${n}]`).value||0;const L=pr*(1-v('dp')/100),n=v('yr')*12,r=v('rt')/1200;
    const pm=r?L*r/(1-Math.pow(1+r,-n)):L/n;const f=x=>Math.round(x).toLocaleString('en-US');
    out.innerHTML=ar?`القسط الشهري التقريبي <b>${f(pm)} د.ب</b> على قرض ${f(L)} د.ب`:`About <b>BHD ${f(pm)} a month</b> on a BHD ${f(L)} loan`};
  m.addEventListener('input',calc);calc()});
