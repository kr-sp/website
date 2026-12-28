/* Visitor count for the company: how many devices visit, which ads they open, and when they press WhatsApp, call, email or send a form.
   No names, numbers or addresses are sent. A random mark on the device tells a returning visitor from a new one. */
(function(){
const LOCAL=location.hostname==='localhost'&&window.TEAM_URL;
if(!LOCAL&&!/^(www\.)?kr-sp\.com$/.test(location.hostname)||navigator.webdriver&&!LOCAL)return;
const TO=(LOCAL||'https://team.kr-sp.com')+'/pub/hit';
const today=new Date(Date.now()+108e5).toISOString().slice(0,10);
let v='',first=today,team=0;
try{
 const L=localStorage,q=new URLSearchParams(location.search).get('team');
 if(q==='1')L.setItem('kr_team','1');else if(q==='0')L.removeItem('kr_team'); // kr-sp.com/?team=1 leaves this phone out of the count
 team=L.getItem('kr_team')?1:0;
 const m=/^([0-9a-f]{16})\.(\d{4}-\d\d-\d\d)$/.exec(L.getItem('kr_v')||'');
 if(m){v=m[1];first=m[2]}
 else{v=[...crypto.getRandomValues(new Uint8Array(8))].map(x=>x.toString(16).padStart(2,'0')).join('');L.setItem('kr_v',v+'.'+today)}
}catch(e){}
const send=(k,o)=>{try{
 const b=JSON.stringify({k,v,f:first===today?1:0,t:team,...o});
 if(!(navigator.sendBeacon&&navigator.sendBeacon(TO,b)))fetch(TO,{method:'POST',body:b,credentials:'include',mode:'no-cors',keepalive:true}).catch(()=>{});
}catch(e){}};
const here=()=>(/^#p-([\w-]+)/.exec(location.hash)||/\/property\/[^/]*?-(\w+)\/?$/.exec(location.pathname)||[])[1]||'';
let from='';try{const h=document.referrer&&new URL(document.referrer).hostname;if(h&&!/(^|\.)kr-sp\.com$/.test(h))from=h}catch(e){}
const tag=new URLSearchParams(location.search).get('utm_source')||'';
let last=null;
function view(){const r=here();if(last===r)return;const ad=last!==null&&!r;last=r;if(!ad)send('view',{r,s:tag||from})}
let spent=0,told=false;
function start(){view();setInterval(()=>{if(!told&&!document.hidden&&++spent>=15){told=true;send('stay')}},1000)}
if(document.visibilityState==='visible')start();else document.addEventListener('visibilitychange',function f(){if(document.visibilityState==='visible'){document.removeEventListener('visibilitychange',f);start()}});
addEventListener('hashchange',view);
const OFFICE=/97336634994|97313300603|info@kr-sp\.com/;
document.addEventListener('click',e=>{
 const a=e.target.closest&&e.target.closest('a');if(!a||a.closest('form'))return;
 if(a.closest('.book')&&a.dataset.ref)return send('book',{r:a.dataset.ref});
 const h=a.getAttribute('href')||'',k=h.startsWith('tel:')?'call':h.startsWith('mailto:')?'mail':/^https:\/\/wa\.me\/\d/.test(h)?'wa':'';if(!k)return;
 let t=h;try{t=decodeURIComponent(h)}catch(e){}
 const to=t.replace(/^(tel:\+?|mailto:|https:\/\/wa\.me\/)/,'').split('?')[0].slice(0,60);
 const m=/-(\w+)\/(?:\s|$)/.exec((/https:\/\/kr-sp\.com\/(?:ar\/)?property\/\S+/.exec(t)||[''])[0])||/#p-([\w-]+)/.exec(t)||/(?:Ref:? ?|الرقم المرجعي:? ?)([\w-]{5,})/.exec(t);
 send(k,{r:m?m[1]:OFFICE.test(to)?'':here(),a:to});
},true);
document.addEventListener('submit',e=>{const f=e.target;if(!f.matches||!f.matches('#f,.flf'))return;
 const n=f.elements.name,p=f.elements.tel;if(n&&!n.value.trim()||p&&p.value.replace(/\D/g,'').length<8&&!/[٠-٩]{8}/.test(p.value))return;send('form')},true);
})();
