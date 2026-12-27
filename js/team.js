/* News banner and First Look requests, connected to the Agent Zone at team.kr-sp.com */
(function(){
const TEAM=location.hostname==='localhost'&&window.TEAM_URL||'https://team.kr-sp.com';
const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const both=(e,a)=>`<span lang="en">${esc(e)}</span><span lang="ar">${esc(a)}</span>`;
const LABEL={soon:['Coming soon','قريباً'],now:['Now launching','انطلق الآن'],news:['News','أخبار']};
const nb=document.getElementById('news');
fetch(TEAM+'/pub/site.json').then(r=>r.ok?r.json():null).then(t=>{
 const v=((t&&t.news)||[]).filter(x=>String(x.photo).startsWith(TEAM+'/pub/photo/'));if(!v.length)return;
 nb.innerHTML=v.map(x=>{
  const wa='https://wa.me/97336634994?text='+encodeURIComponent('Hello Khawla Real Estate, I would like to know more about: '+x.en);
  const go=x.btn==='wa'?[wa,'Ask on WhatsApp','اسأل عبر واتساب']:x.btn==='link'&&/^https:\/\//.test(x.url||'')?[x.url,'See the project','شاهد المشروع']:null;
  return `<article><img src="${esc(x.photo)}" alt=""><div><span class="nl">${both(...(LABEL[x.label]||LABEL.news))}</span><h2>${both(x.en,x.ar)}</h2>${x.en2?`<p>${both(x.en2,x.ar2)}</p>`:''}${go?`<a class="btn" href="${esc(go[0])}" target="_blank" rel="noopener">${both(go[1],go[2])}</a>`:''}</div></article>`}).join('');
 nb.hidden=false;
}).catch(()=>{});

const f=document.getElementById('flf'),err=document.getElementById('fle'),AR=()=>document.documentElement.lang==='ar';
const digits=s=>String(s).replace(/[٠-٩]/g,c=>c.charCodeAt(0)-1632).replace(/\D/g,'');
f.addEventListener('submit',async e=>{
 e.preventDefault();const d=Object.fromEntries(new FormData(f)),say=(en,ar)=>{err.textContent=AR()?ar:en};
 if(!d.name.trim())return say('Enter your name.','اكتب اسمك.');
 if(digits(d.tel).length<8)return say('Enter your full mobile number.','اكتب رقم هاتفك كاملاً.');
 say('','');const b=f.querySelector('.btn');b.disabled=true;
 try{
  const r=await fetch(TEAM+'/pub/look',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({want:d.deal,area:d.area,beds:d.beds.toLowerCase(),budget:d.budget,name:d.name,tel:d.tel,offers:!!d.offers,site:d.site,lang:AR()?'ar':'en'})});
  if(!r.ok)throw 0;f.reset();f.hidden=true;document.getElementById('flok').hidden=false;
 }catch(_){ // the request still reaches the office, on WhatsApp
  const m=(AR()?['أرغب في تلقي العقارات الجديدة أولاً (أول نظرة).','النوع','المنطقة','الغرف','الميزانية','الاسم']:['Please add me to First Look alerts.','Looking to','Area','Bedrooms','Budget (BHD)','Name']);
  const t=[m[0],m[1]+': '+d.deal,m[2]+': '+(d.area||'Any'),m[3]+': '+(d.beds||'Any'),d.budget?m[4]+': '+d.budget:'',m[5]+': '+d.name].filter(Boolean).join('\n');
  location.href='https://wa.me/97336634994?text='+encodeURIComponent(t);
 }
 b.disabled=false;
});
document.getElementById('flagain').addEventListener('click',()=>{document.getElementById('flok').hidden=true;f.hidden=false});
})();
