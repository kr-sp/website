{
/* Khawla listings, synced from Property Finder into data/listings.json */
const SITE='https://kr-sp.com/';
const WA='97336634994';
const $=s=>document.querySelector(s);
const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const both=(e,a)=>`<span lang="en">${e}</span><span lang="ar">${a}</span>`;
const T=(e,a)=>document.documentElement.lang==='ar'?a:e;
const fmt=n=>Number(n||0).toLocaleString('en-US');
const CAT={1:['Buy','للبيع'],2:['Rent','للإيجار'],3:['Commercial sale','تجاري للبيع'],4:['Commercial rent','تجاري للإيجار']};
const AREA_AR={"Al Juffair": "الجفير", "Seef": "السيف", "The Lagoon": "اللاجون", "Bahrain Bay": "خليج البحرين", "Amwaj Avenue": "أمواج أفينيو", "Reef Island": "جزيرة الريف", "Hidd": "الحد", "Marassi Al Bahrain": "مراسي البحرين", "Amwaj Marina": "مارينا أمواج", "Adliya": "العدلية", "Water Garden City": "ووتر جاردن سيتي", "Sanabis": "السنابس", "Busaiteen": "البسيتين", "Breeze of Dilmunia": "بريز ديلمونيا", "Essence of Dilmunia": "إسنس ديلمونيا", "Mahooz": "الماحوز", "Manama Sea Front": "واجهة المنامة البحرية", "Al Naseem": "النسيم", "Arad": "عراد", "Canal View": "كانال فيو", "Amwaj Islands": "جزر أمواج", "Marassi Residences": "مراسي ريزيدنسز", "Karbabad": "كرباباد", "Muharraq": "المحرق", "Riffa Al Sharqi": "الرفاع الشرقي", "The Treasure": "ذا تريجر", "Amwaj Homes": "أمواج هومز", "Al Marsa Floating City": "المرسى المدينة العائمة", "Amwaj Beachfront": "واجهة أمواج البحرية", "Diyar Al Muharraq": "ديار المحرق", "Dilmunia Island": "جزيرة ديلمونيا", "Manama": "المنامة", "Riffa": "الرفاع", "Capital Governorate": "محافظة العاصمة", "Muharraq Governorate": "محافظة المحرق", "Southern Governorate": "المحافظة الجنوبية", "Northern Governorate": "المحافظة الشمالية"};
const AA=k=>T(k,AREA_AR[k]||k);const AB=k=>both(esc(k),esc(AREA_AR[k]||k));const LFB=s=>both(esc(s),esc((s||'').split(',').map(p=>AREA_AR[p.trim()]||p.trim()).join('، ')));
let DETP=null;const loadDet=()=>DETP||(DETP=fetch('data/details.json?v='+(DB.updated||'')).then(r=>r.ok?r.json():{}).catch(()=>({})));
const fillDet=x=>{loadDet().then(D=>{const d=D[x.id];const el=document.getElementById('ddet');if(!d||!el||!el.isConnected)return;
 const par=t=>esc(t).split(/\n{2,}/).filter(s=>s.trim()).map(s=>`<p>${s.replace(/\n/g,'<br>')}</p>`).join('');
 const ps=String(d.ps||'').toLowerCase();const f=[];
 if(ps)f.push([both('Status','الحالة'),ps.includes('off')?both('Off plan','على الخارطة'):both('Ready','جاهز')]);
 if(d.dev)f.push([both('Developer','المطور'),esc(d.dev)]);
 if(d.fl!=null&&d.fl!=='')f.push([both('Floor','الطابق'),esc(d.fl)+(d.nf?' / '+esc(d.nf):'')]);
 if(d.pk)f.push([both('Parking','مواقف السيارات'),esc(d.pk)]);
 if(d.age)f.push([both('Building age','عمر المبنى'),both(d.age+' years',d.age+' سنوات')]);
 if(d.av&&isRent(x)&&d.av>new Date().toISOString().slice(0,10))f.push([both('Available from','متاح من'),`<span dir="ltr">${esc(d.av)}</span>`]);
 if(d.dp)f.push([both('Down payment','الدفعة المقدمة'),both('BHD '+Number(d.dp).toLocaleString('en'),Number(d.dp).toLocaleString('en')+' د.ب')]);
 if(d.chq)f.push([both('Cheques','عدد الشيكات'),esc(d.chq)]);
 const en=d.d||d.da,ar=d.da||d.d,showD=en&&!(x.de||x.dea);
 el.innerHTML=(f.length?`<div class="specs dx">${f.map(([k,v])=>`<span><b>${k}:</b> ${v}</span>`).join('')}</div>`:'')
  +(showD?`<h3>${both('Description','الوصف')}</h3><div class="pdesc"><div lang="en" dir="${en===d.da?'rtl':'ltr'}">${par(en)}</div><div lang="ar" dir="${ar===d.da?'rtl':'ltr'}">${par(ar)}</div></div>`:'')
  +(d.v3?`<p><a class="btn o" href="${esc(d.v3)}" target="_blank" rel="noopener">${both('360° virtual tour','جولة افتراضية 360°')}</a></p>`:'');})};
const arTitle=x=>{if(x.tia)return x.tia;const st=x.b==='studio';const t=st?'استوديو':(TYPE_AR[x.t]||x.t);const bd=x.b&&!st?(x.b==='1'?' غرفة نوم واحدة':' '+x.b+' غرف نوم'):'';return t+bd+' '+(isRent(x)?'للإيجار':'للبيع')+' في '+(AREA_AR[x.ln]||x.ln)};
const TYPE_AR={Apartment:'شقة',Villa:'فيلا',Duplex:'دوبلكس','Whole Building':'مبنى كامل','Office Space':'مكتب',Penthouse:'بنتهاوس',Townhouse:'تاون هاوس'};
const FURN={YES:['Furnished','مفروش'],PARTLY:['Semi-furnished','شبه مفروش'],NO:['Unfurnished','غير مفروش']};
const IGSVG='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r="1" fill="currentColor"/></svg>';
const ic={tt:'<svg viewBox="0 0 24 24" fill="currentColor" stroke="none"><path d="M16.6 2h-3.3v13.4a2.9 2.9 0 1 1-2.9-2.9c.3 0 .6 0 .8.1V9.2a6.3 6.3 0 1 0 5.4 6.2V8.6a8 8 0 0 0 4.7 1.5V6.8a4.7 4.7 0 0 1-4.7-4.8z"/></svg>',ig:IGSVG,
 bed:'<svg viewBox="0 0 24 24"><path d="M3 18v-7a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v7M3 14h18M3 18v2M21 18v2M7 9V6h4v3"/></svg>',
 bath:'<svg viewBox="0 0 24 24"><path d="M4 12h16v3a4 4 0 0 1-4 4H8a4 4 0 0 1-4-4zM6 12V5a2 2 0 0 1 4 0M7 19l-1 2M17 19l1 2"/></svg>',
 area:'<svg viewBox="0 0 24 24"><path d="M4 4h16v16H4zM4 9h5V4M20 15h-5v5"/></svg>',
 play:'<svg viewBox="0 0 24 24"><path d="M8 5v14l11-7z" fill="currentColor" stroke="none"/></svg>',
 share:'<svg viewBox="0 0 24 24" class="fill"><path fill="currentColor" stroke="none" d="M18 16.08c-.76 0-1.44.3-1.96.77L8.91 12.7c.05-.23.09-.46.09-.7s-.04-.47-.09-.7l7.05-4.11A2.99 2.99 0 0 0 21 5a3 3 0 1 0-5.91.7L8.04 9.81A3 3 0 1 0 6 15c.79 0 1.5-.31 2.04-.81l7.12 4.16c-.05.21-.08.43-.08.65A2.92 2.92 0 1 0 18 16.08z"/></svg>',
 wa:'<svg viewBox="0 0 24 24"><path fill="currentColor" stroke="none" d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2zm4.5 12.1c-.2-.1-1.5-.7-1.7-.8s-.4-.1-.6.1-.6.8-.8 1-.3.2-.5.1a6.7 6.7 0 0 1-3.3-2.9c-.2-.4.2-.4.7-1.3a.5.5 0 0 0 0-.4l-.8-1.8c-.2-.5-.4-.4-.6-.4h-.5a1 1 0 0 0-.7.3 3 3 0 0 0-.9 2.2 5.2 5.2 0 0 0 1.1 2.7 11.9 11.9 0 0 0 4.6 4c1.7.7 2.3.8 3.2.7a2.7 2.7 0 0 0 1.8-1.3 2.2 2.2 0 0 0 .2-1.3c-.1-.1-.2-.2-.5-.3z"/></svg>',
 phone:'<svg viewBox="0 0 24 24"><path d="M5 3h4l2 5-3 2a12 12 0 0 0 6 6l2-3 5 2v4a2 2 0 0 1-2 2A18 18 0 0 1 3 5a2 2 0 0 1 2-2"/></svg>',
 link:'<svg viewBox="0 0 24 24" class="lk"><path d="M10 13a5 5 0 0 0 7.07 0l3-3a5 5 0 0 0-7.07-7.07l-1.5 1.5"/><path d="M14 11a5 5 0 0 0-7.07 0l-3 3a5 5 0 0 0 7.07 7.07l1.5-1.5"/></svg>',
 copy:'<svg viewBox="0 0 24 24"><rect x="9" y="9" width="12" height="12" rx="2"/><path d="M5 15H4a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v1"/></svg>'
};
let DB={rows:[],agents:{},amen:[]},ALL=[],view=[],shown=0;
const st={cat:'2',q:'',area:'',type:'',beds:'',max:'',furn:'',sort:'new',agent:'',fav:false};
let FAV=[];try{FAV=JSON.parse(localStorage.getItem('kfav')||'[]')}catch(e){}
const saveFav=()=>{try{localStorage.setItem('kfav',JSON.stringify(FAV))}catch(e){}};
const isNew=x=>DB&&DB.updated&&x.dt&&(Date.parse(DB.updated)-Date.parse(x.dt))<=5*864e5;
const HEART='<svg viewBox="0 0 24 24"><path d="M12 21s-7.5-4.6-9.6-9.3C.9 8.4 3 4.5 6.7 4.5c2.1 0 3.8 1.2 5.3 3 1.5-1.8 3.2-3 5.3-3 3.7 0 5.8 3.9 4.3 7.2C19.5 16.4 12 21 12 21z"/></svg>';
let FEAT=[];const isFeat=x=>FEAT.includes(String(x.id));
const isOffplan=x=>x.op||/off.?plan|payment plan|\d+\s*(?:yrs?|years?)\s*payment|handover|under construction/i.test(x.ti||'');
const toObj=r=>({id:r[0],c:r[1],t:r[2],pr:r[3],per:r[4],ti:r[5],ln:r[6],lf:r[7],b:r[8],ba:r[9],sz:r[10],f:r[11],u:r[12],fo:r[13],nimg:(r[14]||[]).length,ic:r[15],ag:String(r[16]),v:r[17],dt:r[18],am:r[19]||[]});
/* Listings and featured ads that the agents publish from team.kr-sp.com. If it can't be reached, the page works as before. */
const TEAM=location.hostname==='localhost'&&window.TEAM_URL||'https://team.kr-sp.com',PH={};
const teamFeed=fetch(TEAM+'/pub/site.json').then(r=>r.ok?r.json():null).catch(()=>null);
const okPic=u=>{if(typeof u!=='string')return false;const m=/^pk:([\w-]+):(\d+)$/.exec(u);return m?!!(PK&&PK[m[1]]&&PK[m[1]].g[+m[2]]):u.startsWith(SITE+'photos/')||u.startsWith(TEAM+'/pub/photo/')};
function addTeam(t){
 const hide=new Set((t.hide||[]).map(String)),own=(t.show||[]).map(o=>{const id=String(o.id).replace(/^pf-/,''),ph=(o.photos||[]).filter(okPic);PH[id]=ph;
  return{id,c:+o.cat,t:o.type||'',pr:+o.price||0,per:+o.cat===2||+o.cat===3?'monthly':'sell',ti:o.title||'',tia:o.titleAr||'',ln:o.area||'',lf:o.area||'',b:String(o.beds||''),ba:String(o.baths||''),sz:o.size||'',f:o.furn||'',u:o.bills?'inclusive':'',nimg:ph.length,ic:ph.length,ag:String(o.ag),v:((o.video||'').match(/(?:v=|youtu\.be\/|shorts\/|embed\/)([\w-]{11})/)||[])[1]||'',dt:String(o.at||'').slice(0,10),am:o.am||[],de:o.desc||'',dea:o.descAr||'',op:!!o.offplan}});
 const mine=new Set(own.map(x=>x.id));ALL=[...own,...ALL.filter(x=>!mine.has(x.id)&&!hide.has(x.id))];
 if((t.featured||[]).length)FEAT=t.featured.map(String);
 return own.length+hide.size;
}
const nPics=x=>PH[x.id]?PH[x.id].length:(PK&&PK[x.id]&&PK[x.id].g.length)||x.nimg;
let PK=null;const PKF={},PKU={};
const pack=n=>PKF[n]||(PKF[n]=new Promise((ok,no)=>{const im=new Image();im.onload=()=>ok(im);im.onerror=no;im.src='pk/'+n+'.jpg'}));
function hyd(el){const k=el.dataset.pk;el.removeAttribute('data-pk');let [t,id,i]=k.split(':');if(PH[id]){const u=PH[id][t==='t'?0:+i];if(u&&u.startsWith('pk:')){[,id,i]=u.split(':');t='g'}else{if(u)el.src=u;else el.style.visibility='hidden';return}}if(!PK)return;const e=PK[id];if(!e)return el.remove();const ref=t==='t'?e.t:e.g[+i];if(!ref)return el.remove();
 if(PKU[k]){el.src=PKU[k];return}
 pack(ref[0]).then(im=>{const c=document.createElement('canvas');c.width=ref[3];c.height=ref[4];c.getContext('2d').drawImage(im,ref[1],ref[2],ref[3],ref[4],0,0,ref[3],ref[4]);
  c.toBlob(bl=>{PKU[k]=URL.createObjectURL(bl);el.src=PKU[k]},'image/jpeg',0.9)}).catch(()=>{el.style.visibility='hidden'})}
const hydAll=r=>(r||document).querySelectorAll('img[data-pk]').forEach(hyd);
new MutationObserver(()=>hydAll()).observe(document.documentElement,{childList:true,subtree:true});
const PLIC={'5183':'PM202508/1158'};
const isRent=x=>x.c==2||x.c==4;
const inC=(x,c)=>c==='op'?(!isRent(x)&&isOffplan(x)):String(x.c)===c;
const priceHTML=x=>{const p='BHD '+fmt(x.pr),pa=fmt(x.pr)+' د.ب';const per=x.per==='monthly'?['/month','شهرياً']:x.per==='yearly'?['/year','سنوياً']:['',''];return both(`${p} <small>${per[0]}</small>`,`${pa} <small>${per[1]}</small>`)};
const bedsTxt=x=>x.b==='studio'?both('Studio','استوديو'):both(esc(x.b)+' bed',esc(x.b)+' غرف');
const pfUrl=x=>`https://www.propertyfinder.bh/to/${x.id}/en`;
let URLS={};const shareUrl=x=>URLS[x.id]?SITE.replace(/\/$/,'')+URLS[x.id]:`${SITE}#p-${x.id}`;
const agentOf=x=>DB.agents[x.ag]||{n:'Khawla Real Estate'};
const cn=x=>Math.min(3,nPics(x)||1);
const awa=x=>agentOf(x).wa||WA;
const ttUrl=h=>`https://www.tiktok.com/@${encodeURIComponent(h)}`;
const igUrl=h=>`https://www.instagram.com/${encodeURIComponent(h)}/`;
const shareWa=x=>'https://wa.me/?text='+encodeURIComponent(x.ti+' – '+x.ln+', BHD '+fmt(x.pr)+(x.per==='monthly'?'/month':'')+'\n'+shareUrl(x));
const waMsg=x=>`Hello Khawla Real Estate${agentOf(x).n?', '+agentOf(x).n:''}. I am interested in: ${x.ti} (${x.t}, ${x.ln}, BHD ${fmt(x.pr)}${x.per==='monthly'?'/month':''}).\nRef: ${x.id}\nLink: ${shareUrl(x)}\nMy name: `;

function card(x){
 const a=agentOf(x);
 return `<article class="pcard" data-id="${esc(x.id)}">
  <div class="pimgw"><button type="button" class="pfav${FAV.includes(x.id)?' on':''}" data-fav="${esc(x.id)}" aria-label="Save to shortlist" title="Save to shortlist">${HEART}</button><a class="pimg" href="#p-${esc(x.id)}" aria-label="${esc(x.ti)}"><img data-pk="t:${esc(x.id)}" alt="">
   <span class="pbs">${isFeat(x)?`<span class="pbadge feat"><b>★</b> ${both('Featured','مميز')}</span>`:''}${isNew(x)?`<span class="pbadge new">${both('New','جديد')}</span>`:''}${x.v?`<span class="pbadge vid" title="Video tour" aria-label="Video tour">${ic.play}</span>`:''}</span><span class="pbadge cnt">${esc(x.ic||x.nimg)} ${both('photos','صور')}</span></a>
   ${cn(x)>1?`<button type="button" class="cnav cp" data-cs="-1" aria-label="Previous photo">‹</button><button type="button" class="cnav cn" data-cs="1" aria-label="Next photo">›</button><span class="cdots">${Array.from({length:cn(x)},(_,i)=>`<i${i?'':' class="on"'}></i>`).join('')}</span>`:''}</div>
  <div class="pbody">
   <div class="pprice">${priceHTML(x)}<span class="pref" title="Reference number">${both("Ref","رقم")} <span dir="ltr">${esc(x.id)}</span></span></div>
   <a class="ptitle" href="#p-${esc(x.id)}">${both(esc(x.ti),esc(arTitle(x)))}</a>
   <div class="ploc">${both(esc(x.t),esc(TYPE_AR[x.t]||x.t))} · ${LFB(x.lf)}</div>
   <div class="pfacts"><span>${ic.bed}${bedsTxt(x)}</span><span>${ic.bath}${esc(x.ba)}</span><span>${ic.area}${esc(x.sz)} m²</span></div>
   <div class="pfoot">
    <span class="pagent">${a.img?`<img src="${esc(a.img)}" alt="">`:''}<span class="pan" title="${esc(a.n)}">${esc((a.n||"").split(" ")[0])}</span></span>
    <span class="pacts"><a class="icb wa" href="https://wa.me/${awa(x)}?text=${encodeURIComponent(waMsg(x))}" aria-label="WhatsApp" title="WhatsApp">${ic.wa}</a><a class="shp" data-native="${esc(x.id)}" href="${shareWa(x)}" target="_blank" rel="noopener" aria-label="Share" title="Share">${ic.share}</a><button class="icb" type="button" data-copy="${esc(x.id)}" aria-label="Copy link" title="Copy link">${ic.copy}</button></span>
   </div>
  </div></article>`;
}

function apply(){const fa=$('#fagent');if(fa)fa.value=st.agent||'';
 const q=st.q.toLowerCase().trim();
 if(/^\d{5,}$/.test(q)){view=ALL.filter(x=>x.id.includes(q))}else
 view=st.fav?ALL.filter(x=>FAV.includes(x.id)):ALL.filter(x=>inC(x,st.cat)&&(!st.agent||x.ag===st.agent)&&(!st.area||x.ln===st.area)&&(!st.type||x.t===st.type)
  &&(!st.beds||(st.beds==='studio'?x.b==='studio':st.beds==='4'?(parseInt(x.b)>=4):x.b===st.beds))
  &&(!st.max||x.pr<=+st.max)&&(!st.furn||x.f===st.furn)&&(!q||(x.ti+' '+x.lf+' '+x.t+' '+x.id+' '+(AREA_AR[x.ln]||'')+' '+arTitle(x)).toLowerCase().includes(q)));
 const s={new:(a,b)=>b.dt.localeCompare(a.dt),lo:(a,b)=>a.pr-b.pr,hi:(a,b)=>b.pr-a.pr,vid:(a,b)=>(!!b.v-!!a.v)||b.dt.localeCompare(a.dt)}[st.sort];
 view.sort(s);shown=0;$('#plist').innerHTML='';more();
 favBar();areaChips();
 $('#pcount').innerHTML=both(`${view.length} ${view.length===1?'property':'properties'}`,`${view.length} عقار`);
 const ag=st.agent&&DB.agents[st.agent];
 $('#pagentbar').hidden=!ag;
 if(ag)$('#pagentbar').innerHTML=`<img src="${esc(ag.img)}" alt=""><div><b>${esc(ag.n)}</b><span>${both('Listings by this agent','عقارات هذا الوسيط')}</span></div><button type="button" class="btn o" id="pagentx">${both('Show all agents','كل وكلاء خولة')}</button><button type="button" class="btn" id="pagentsh">${ic.share}${both('Share my listings','شارك عقاراتي')}</button>`;
}
function favBar(){const b=$('#pfavbar');if(!b)return;const n=FAV.length;b.hidden=!n&&!st.fav;
 const items=ALL.filter(x=>FAV.includes(x.id));
 const msg=encodeURIComponent('Hello Khawla Real Estate, these are the properties I like:\n'+items.map(x=>`• ${x.ti} – ${x.ln}, BHD ${fmt(x.pr)}${x.per==='monthly'?'/month':''} (Ref ${x.id}) ${shareUrl(x)}`).join('\n'));
 b.innerHTML=`<span class="fh">${HEART}</span><b>${both('My shortlist','قائمتي')} (${n})</b>${st.fav?`<button type="button" class="btn o" data-favview="0">${both('Back to all listings','العودة لكل العقارات')}</button>`:`<button type="button" class="btn o" data-favview="1"${n?'':' disabled'}>${both('Show my shortlist','عرض قائمتي')}</button>`}${n?`<a class="btn wa" href="https://wa.me/${WA}?text=${msg}" target="_blank" rel="noopener">${ic.wa}${both('Send to us on WhatsApp','أرسلها لنا عبر واتساب')}</a><button type="button" class="btn o" data-favclear>${both('Clear','مسح')}</button>`:''}`}
function areaChips(){const c=$('#pareas');if(!c)return;if(st.fav){c.innerHTML='';return}
 const m={};ALL.filter(x=>inC(x,st.cat)).forEach(x=>m[x.ln]=(m[x.ln]||0)+1);
 const top=Object.entries(m).sort((a,b)=>b[1]-a[1]).slice(0,8);
 c.innerHTML=top.length>1?`<span>${both('Popular areas:','مناطق رائجة:')}</span>`+top.map(([k,n])=>`<button type="button" data-area="${esc(k)}" aria-pressed="${st.area===k}">${AB(k)} <i>${n}</i></button>`).join(''):''}
function more(){const n=view.slice(shown,shown+12);shown+=n.length;$('#plist').insertAdjacentHTML('beforeend',n.map(card).join(''));$('#pmore').hidden=shown>=view.length;
 if(!view.length)$('#plist').innerHTML=`<p class="pnone">${both('No properties match. Try fewer filters.','لا توجد نتائج. جرّب تقليل الفلاتر.')}</p>`;}

function fillSelects(){
 const inCat=ALL.filter(x=>inC(x,st.cat));
 const cnt=k=>{const m={};inCat.forEach(x=>m[x[k]]=(m[x[k]]||0)+1);return Object.entries(m).sort((a,b)=>b[1]-a[1])};
 $('#farea').innerHTML=`<option value="">${T('All areas','كل المناطق')}</option>`+cnt('ln').map(([k,n])=>`<option value="${esc(k)}">${esc(AA(k))} (${n})</option>`).join('');
 $('#ftype').innerHTML=`<option value="">${T('All types','كل الأنواع')}</option>`+cnt('t').map(([k,n])=>`<option value="${esc(k)}">${esc(T(k,TYPE_AR[k]||k))} (${n})</option>`).join('');
 const steps=(st.cat!=='op'&&isRent({c:+st.cat}))?[200,300,400,500,700,1000,1500,2500]:[40000,60000,80000,100000,150000,250000,500000];
 $('#fmax').innerHTML=`<option value="">${T('Any price','أي سعر')}</option>`+steps.map(v=>`<option value="${v}">${T('Up to BHD ','حتى ')}${fmt(v)}${T('',' د.ب')}</option>`).join('');
 $('#fbeds').innerHTML=[['',T('Any beds','أي عدد غرف')],['studio',T('Studio','استوديو')],['1',T('1 bed','غرفة')],['2',T('2 beds','غرفتان')],['3',T('3 beds','3 غرف')],['4',T('4+ beds','4 غرف أو أكثر')]].map(([v,t])=>`<option value="${v}">${t}</option>`).join('');
 $('#fsort').innerHTML=[['new',T('Newest','الأحدث')],['lo',T('Price: low to high','السعر: من الأقل')],['hi',T('Price: high to low','السعر: من الأعلى')],['vid',T('With video first','الفيديو أولاً')]].map(([v,t])=>`<option value="${v}">${t}</option>`).join('');
 const ags=Object.keys(DB.agents).filter(id=>inCat.some(x=>x.ag===id)||id===st.agent);
 $('#fagent').innerHTML=`<option value="">${T('All agents','كل وكلاء خولة')}</option>`+ags.map(id=>`<option value="${id}">${esc(DB.agents[id].n)} (${inCat.filter(x=>x.ag===id).length})</option>`).join('');$('#fagent').value=st.agent||'';
 $('#ffurn').innerHTML=[['',T('Furnished or not','مفروش أو غير مفروش')],['YES',T('Furnished','مفروش')],['PARTLY',T('Semi-furnished','شبه مفروش')],['NO',T('Unfurnished','غير مفروش')]].map(([v,l])=>`<option value="${v}">${l}</option>`).join('');$('#ffurn').value=st.furn;
 $('#fbeds').value=st.beds;$('#fsort').value=st.sort;$('#fq').placeholder=T('Search: Seef, sea view, or ref no.','ابحث: السيف، إطلالة بحرية، أو الرقم المرجعي');
 $('#farea').value=st.area;$('#ftype').value=st.type;$('#fmax').value=st.max;
 document.querySelectorAll('#pcat button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.c===st.cat));
 document.querySelectorAll('#pcat button').forEach(b=>{const n=ALL.filter(x=>inC(x,b.dataset.c)).length;b.querySelector('i').textContent=n;b.hidden=!n});
}
function agentsBar(){
 const AORD=['5177','5183','5189','6179','7301','7724'];const ids=Object.keys(DB.agents).filter(id=>ALL.some(x=>x.ag===id)).sort((a,b)=>((AORD.indexOf(a)+1)||99)-((AORD.indexOf(b)+1)||99));
 if($('#agrid'))$('#agrid').innerHTML=ids.map(id=>{const a=DB.agents[id];const n=ALL.filter(x=>x.ag===id).length;const msg=encodeURIComponent(`Hello, I would like to speak with ${a.n} from Khawla Real Estate.`);return `<div class="acard"><img src="${esc(a.img)}" alt=""><b>${esc(a.n)}</b>${a.ti?`<small class="ati">${both(a.ti,a.tia||a.ti)}</small>`:''}<small>${n} ${both(n===1?'listing':'listings','عقار')}${a.exp?' · '+both('Since '+a.exp,'منذ '+a.exp):''}</small>${a.areas?`<small class="aar">${esc(a.areas)}</small>`:''}${a.lic?`<small>${both('RERA licence','ترخيص ريرا')} <span dir="ltr">${esc(PLIC[id]||a.lic)}</span></small>`:''}<div class="ab"><a class="btn" href="#agent-${id}">${both('View listings','عرض العقارات')}</a><a class="btn wa" href="https://wa.me/${a.wa||WA}?text=${msg}" target="_blank" rel="noopener">${ic.wa}${both('WhatsApp','واتساب')}</a>${a.ig?`<a class="icb" href="${igUrl(a.ig)}" target="_blank" rel="noopener" title="@${esc(a.ig)}" aria-label="Instagram">${ic.ig}</a>`:''}${a.tt?`<a class="icb" href="${ttUrl(a.tt)}" target="_blank" rel="noopener" title="@${esc(a.tt)}" aria-label="TikTok">${ic.tt}</a>`:''}</div></div>`}).join('');
}

/* detail */
const dlg=$('#pdlg');
function similar(x){
 return ALL.filter(y=>y.id!==x.id&&y.c===x.c).map(y=>{let s=0;if(y.ln===x.ln)s+=3;if(y.b===x.b)s+=2;if(y.t===x.t)s+=1;const r=Math.abs(y.pr-x.pr)/x.pr;s+=r<.15?2:r<.35?1:0;return[s,y]}).sort((a,b)=>b[0]-a[0]).slice(0,4).map(z=>z[1]);
}
function mortCalc(){const o=$('#mout');if(!o)return;const P=+o.dataset.pr*(1-(+$('#mdp').value||0)/100),n=(+$('#myr').value||25)*12,i=(+$('#mrt').value||0)/1200;
 const m=i?P*i/(1-Math.pow(1+i,-n)):P/n;o.innerHTML=both(`About <b>BHD ${fmt(Math.round(m))}</b> a month · loan BHD ${fmt(Math.round(P))}`,`حوالي <b>${fmt(Math.round(m))} د.ب</b> شهرياً · مبلغ التمويل ${fmt(Math.round(P))} د.ب`)}
function bookLink(){const g=$('#bkgo');if(!g)return;const x=ALL.find(y=>y.id===g.dataset.ref);const d=$('#bkd').value,t=$('#bkt').value;
 g.href=`https://wa.me/${g.dataset.ag}?text=${encodeURIComponent(`Hello ${agentOf(x).n}, I would like to view this property${d?` on ${new Date(d+'T12:00').toLocaleDateString('en-GB',{weekday:'long',day:'numeric',month:'long'})}`:''} at ${t}: ${x.ti}.\nRef: ${x.id}\nLink: ${shareUrl(x)}\nMy name: `)}`}
document.addEventListener('input',e=>{if(e.target.closest('.mort'))mortCalc();if(e.target.closest('.book'))bookLink()});
document.addEventListener('change',e=>{if(e.target.closest('.book'))bookLink()});
function openP(id){
 const x=ALL.find(y=>y.id===id);if(!x)return;
 const NG=nPics(x),NS=NG;const EMB=/kr-sp\.com$/.test(location.hostname)||location.hostname==='localhost';
 const a=agentOf(x);const f=FURN[x.f];
 const am=x.am.map(i=>typeof i==='string'?i:DB.amen[i]).filter(Boolean);
 $('#pdbody').innerHTML=`
  <div class="dgw"><div class="dgal" tabindex="0" aria-label="Photos">${Array.from({length:NG},(_,i)=>`<img data-pk="g:${esc(x.id)}:${i}" alt="Photo ${i+1}">`).join('')}</div>${NS>1?`<button type="button" class="garr gl" data-g="-1" aria-label="Previous photo">‹</button><button type="button" class="garr gr" data-g="1" aria-label="Next photo">›</button><span class="gcnt">1 / ${NS}</span>`:''}</div>
  ${x.v?(EMB?`<div class="dvid"><iframe src="https://www.youtube-nocookie.com/embed/${esc(x.v)}?rel=0&modestbranding=1&playsinline=1" title="Video tour" loading="lazy" allow="accelerometer; autoplay; encrypted-media; gyroscope; picture-in-picture; fullscreen" allowfullscreen></iframe></div>`:`<a class="dvid out" href="https://youtu.be/${esc(x.v)}" target="_blank" rel="noopener">${ic.play}${both('Play the video tour','شغّل جولة الفيديو')}</a>`):''}
  <div class="dgrid">
   <div>
    <p class="dcat">${both(...CAT[x.c])} · ${both(esc(x.t),esc(TYPE_AR[x.t]||x.t))} · ${both('Ref','رقم')} <span dir="ltr">${esc(x.id)}</span></p>
    <h2 id="pdtitle">${both(esc(x.ti),esc(arTitle(x)))}</h2>
    <p class="dloc">${LFB(x.lf)}</p>
    <div class="pprice big">${priceHTML(x)}</div>
    <div class="pfacts big"><span>${ic.bed}${bedsTxt(x)}</span><span>${ic.bath}${esc(x.ba)} ${both('bath','حمام')}</span><span>${ic.area}${esc(x.sz)} m²</span>${f?`<span>${both(...f)}</span>`:''}${x.u==='inclusive'?`<span>${both('Bills included','شامل الفواتير')}</span>`:''}</div>
    <div class="ddet" id="ddet"></div>
    <button type="button" class="btn o dfav pfav${FAV.includes(x.id)?' on':''}" data-fav="${esc(x.id)}">${HEART}${both('Save to my shortlist','أضف إلى قائمتي')}</button>
    <div class="book"><h3>${both('Book a viewing','احجز موعد معاينة')}</h3>
     <div class="brow"><label>${both('Day','اليوم')}<input type="date" id="bkd" min="${new Date().toLocaleDateString('en-CA')}"></label>
     <label>${both('Time','الوقت')}<select id="bkt">${['10:00 AM','12:00 PM','2:00 PM','4:00 PM','6:00 PM','8:00 PM'].map(t=>`<option>${t}</option>`).join('')}</select></label></div>
     <a class="btn wa" id="bkgo" href="#" data-ag="${esc(awa(x))}" data-ref="${esc(x.id)}">${ic.wa}${both('Request this viewing on WhatsApp','اطلب المعاينة عبر واتساب')}</a></div>
    ${!isRent(x)&&x.pr>0&&!isOffplan(x)?`<div class="mort"><h3>${both('Mortgage estimate','تقدير التمويل العقاري')}</h3>
     <div class="brow"><label>${both('Down payment %','الدفعة الأولى %')}<input type="number" id="mdp" value="20" min="0" max="90"></label><label>${both('Years','السنوات')}<input type="number" id="myr" value="25" min="1" max="30"></label><label>${both('Interest %','الفائدة %')}<input type="number" id="mrt" value="5.5" step="0.1" min="0" max="15"></label></div>
     <p class="mout" id="mout" data-pr="${x.pr}"></p><p class="mdeed">${both('Note: you can apply for a mortgage only when the property\'s title deed is available.','ملاحظة: لا يمكن التقدّم بطلب تمويل عقاري إلا عند توفر سند ملكية العقار.')}</p><small class="mnote">${both('A rough guide only. Your bank sets the final rate and terms.','تقدير تقريبي فقط، والبنك يحدد النسبة والشروط النهائية.')}</small></div>`:''}
    ${x.de||x.dea?`<h3>${both('About this property','عن هذا العقار')}</h3><p class="pdesc">${both(esc(x.de||x.dea),esc(x.dea||x.de))}</p>`:''}
    ${am.length?`<h3>${both('Amenities','المرافق')}</h3><div class="specs">${am.map(m=>`<span>${esc(m)}</span>`).join('')}</div>`:''}
   </div>
   <aside class="dagent">
    ${a.img?`<img src="${esc(a.img)}" alt="">`:''}
    <b>${esc(a.n)}</b>
    ${a.ti?`<small class="ati">${both(a.ti,a.tia||a.ti)}</small>`:''}
    <small>${a.sa?both('SuperAgent','وسيط مميز')+' · ':''}${a.exp?both('Since '+a.exp,'منذ '+a.exp):''}</small>
    ${a.lang?`<small>${both('Speaks '+a.lang,'تتحدث الإنجليزية')}</small>`:''}${a.lic?`<small>${both('RERA licence','ترخيص ريرا')} <span dir="ltr">${esc(a.lic)}</span></small>`:''}
    <a class="btn wa" href="https://wa.me/${awa(x)}?text=${encodeURIComponent(waMsg(x))}">${ic.wa}${both('WhatsApp','واتساب')}</a>
    <a class="btn o" href="tel:+${awa(x)}">${ic.phone}${both('Call','اتصال')} <span dir="ltr">+${awa(x).slice(0,3)} ${awa(x).slice(3,7)} ${awa(x).slice(7)}</span></a>
    ${a.em?`<a class="elink" href="mailto:${esc(a.em)}?subject=${encodeURIComponent('Enquiry: '+x.ti+' (Ref '+x.id+')')}&body=${encodeURIComponent(waMsg(x))}">✉ ${esc(a.em)}</a>`:''}
    ${a.ig?`<a class="btn o" href="${igUrl(a.ig)}" target="_blank" rel="noopener">${ic.ig}@${esc(a.ig)}</a>`:''}
    ${a.tt?`<a class="btn o" href="${ttUrl(a.tt)}" target="_blank" rel="noopener">${ic.tt}@${esc(a.tt)}</a>`:''}
    ${a.qr?`<figure class="dqr"><img src="${esc(a.qr)}" alt="RERA QR"><figcaption>${both('Scan to verify licence','امسح للتحقق من الترخيص')}</figcaption></figure>`:''}
    <p class="dshare">${both('Share this property','شارك هذا العقار')}</p>
    <div class="dsh"><a class="shbig" target="_blank" rel="noopener" href="${shareWa(x)}">${ic.wa}<span>${both('Share on WhatsApp','مشاركة عبر واتساب')}</span></a><button type="button" class="shbig o" data-copy="${esc(x.id)}">${ic.link}<span>${both('Copy link','نسخ الرابط')}</span></button>${navigator.share?`<button type="button" class="shbig o" data-native="${esc(x.id)}" data-force="1">${ic.share}<span>${both('Share (Instagram & more)','مشاركة (إنستغرام والمزيد)')}</span></button>`:''}</div>
    <p class="dlink"><input readonly value="${esc(shareUrl(x))}" aria-label="Share link" id="pdlink"></p>
    <a class="dmore" href="#agent-${esc(x.ag)}">${both('More from '+esc(a.n),'المزيد من '+esc(a.n))}</a>
   </aside>
  </div>
  <h3 class="simh">${both('Similar options','خيارات مشابهة')}</h3>
  <div class="psim">${similar(x).map(card).join('')}</div>`;
 fillDet(x);
 if(!dlg.open){dlg.showModal()}dlg.scrollTop=0;mortCalc();bookLink();
}
/* back button: each pop-up opened by a link is one history step; × or Esc go back to where the client was */
let pDepth=0,pWasP=/^#p-/.test(location.hash),pFrom=null;
addEventListener('hashchange',e=>{const isP=/^#p-/.test(location.hash);if(isP&&!pWasP)pFrom={h:new URL(e.oldURL).hash,y:scrollY};else if(!isP&&pFrom){const f=pFrom;pFrom=null;if(location.hash===f.h)[0,80].forEach(ms=>setTimeout(()=>scrollTo({top:f.y,behavior:'instant'}),ms))}if(!isP)pDepth=0;else if(history.state&&history.state.pd)pDepth=history.state.pd;else{pDepth=(pWasP?pDepth:0)+1;history.replaceState({pd:pDepth},'')}pWasP=isP},true);
dlg.addEventListener('close',()=>{if(!/^#p-/.test(location.hash))return;if(pDepth>0){const n=pDepth;pDepth=0;history.go(-n)}else{const s=document.body.dataset.solo;history.replaceState(null,'',s?'#'+s:location.pathname+location.search);pWasP=false}});
$('#pdclose').addEventListener('click',()=>dlg.close());
function gGo(d){const s=dlg.querySelector('.dgal');if(!s)return;const n=s.children.length;if(n<2)return;const rtl=document.documentElement.dir==='rtl';const cur=Math.round(Math.abs(s.scrollLeft)/s.clientWidth);const nx=(cur+d+n)%n;s.scrollTo({left:(rtl?-1:1)*nx*s.clientWidth,behavior:Math.abs(nx-cur)>1?'instant':'smooth'})}
dlg.addEventListener('click',e=>{if(e.target===dlg)return dlg.close();const g=e.target.closest('[data-g]');if(g)return gGo(+g.dataset.g);
 const im=!e.target.closest('.vslide')&&e.target.closest('.dgal img');if(im){const r=im.getBoundingClientRect();const left=(e.clientX-r.left)<r.width/3;const rtl=document.documentElement.dir==='rtl';gGo((left!==rtl)?-1:1)}});
dlg.addEventListener('scroll',e=>{const s=e.target;if(!s.classList||!s.classList.contains('dgal'))return;const c=dlg.querySelector('.gcnt');if(c)c.textContent=(Math.round(Math.abs(s.scrollLeft)/s.clientWidth)+1)+' / '+s.children.length},true);
dlg.addEventListener('keydown',e=>{if(e.key==='ArrowRight'||e.key==='ArrowLeft'){const rtl=document.documentElement.dir==='rtl';gGo(((e.key==='ArrowRight')!==rtl)?1:-1);e.preventDefault()}});

/* share + copy */
function toast(t){const el=$('#ptoast');el.textContent=t;el.hidden=false;clearTimeout(toast.t);toast.t=setTimeout(()=>el.hidden=true,2200)}
async function copy(text){try{await navigator.clipboard.writeText(text);toast(document.documentElement.lang==='ar'?'تم نسخ الرابط':'Link copied')}catch(_){const i=$('#pdlink');if(i){i.select()}toast(document.documentElement.lang==='ar'?'انسخ الرابط من المربع':'Copy the link from the box')}}
document.addEventListener('click',e=>{
 const sh=e.target.closest('[data-share]');if(sh){e.preventDefault();location.hash='p-'+sh.dataset.share;return}
 const nv=e.target.closest('[data-native]');if(nv&&navigator.share&&(nv.dataset.force||matchMedia('(pointer:coarse)').matches)){e.preventDefault();e.stopPropagation();const x=ALL.find(y=>y.id===nv.dataset.native);navigator.share({title:x.ti,text:x.ti+' – '+x.ln+', BHD '+fmt(x.pr)+(x.per==='monthly'?'/month':''),url:shareUrl(x)}).catch(()=>{});return}
 const cp=e.target.closest('[data-copy]');if(cp){copy(shareUrl({id:cp.dataset.copy}));return}
 if(e.target.closest('#pagentx')){location.hash='listings';st.agent='';apply();return}
 if(e.target.closest('#pagentsh')){copy(`${SITE}#agent-${st.agent}`);return}
});

/* filters */
document.addEventListener('click',e=>{
 const f=e.target.closest('[data-fav]');if(f){e.preventDefault();e.stopPropagation();const id=f.dataset.fav;const i=FAV.indexOf(id);if(i<0)FAV.push(id);else FAV.splice(i,1);saveFav();
  document.querySelectorAll(`[data-fav="${id}"]`).forEach(b=>b.classList.toggle('on',FAV.includes(id)));favBar();if(st.fav)apply();return}
 const fv=e.target.closest('[data-favview]');if(fv){st.fav=fv.dataset.favview==='1';apply();$('#listings').scrollIntoView();return}
 if(e.target.closest('[data-favclear]')){FAV=[];saveFav();st.fav=false;apply();return}
 const ar=e.target.closest('[data-area]');if(ar){st.area=st.area===ar.dataset.area?'':ar.dataset.area;$('#farea').value=st.area;apply();return}
},true);
$('#pcat').addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;st.cat=b.dataset.c;st.fav=false;st.area=st.type=st.max='';fillSelects();apply()});
document.addEventListener('click',e=>{const b=e.target.closest('[data-cs]');if(!b)return;e.preventDefault();e.stopPropagation();
 const w=b.closest('.pimgw'),card=b.closest('.pcard'),id=card.dataset.id,x=ALL.find(y=>y.id===id);if(!x)return;const n=cn(x);
 const rtl=document.documentElement.dir==='rtl';const i=((+(w.dataset.i||0))+(+b.dataset.cs)*(rtl?-1:1)+n)%n;w.dataset.i=i;
 const im=w.querySelector('.pimg img');im.dataset.pk=i?`g:${id}:${i}`:`t:${id}`;hyd(im);
 w.querySelectorAll('.cdots i').forEach((d,k)=>d.classList.toggle('on',k===i))},true);
/* Featured row: it rolls slowly by itself, like a train without an end, so every agent's ads pass by in turn.
   It waits while someone points at it, touches it or reads an ad. Left and right are the real left and right in both languages.
   The ad in front when the page opens changes every minute, by the clock. */
const fl=$('#pfeatlist'),calm=matchMedia('(prefers-reduced-motion:reduce)'),SPEED=30;let fSlot=0,fHtml='',fN=0,fSet=0,fW=0,fPos=null,fLast=0,fHold=0,fMouse=false,fDown=false,fSeen=true,fTo=null;
const fStep=()=>fl.children.length>1?fl.children[1].getBoundingClientRect().left-fl.children[0].getBoundingClientRect().left:0,fJump=x=>fl.scrollTo({left:x,behavior:'instant'}),fWait=ms=>{fHold=Math.max(fHold,Date.now()+ms);fPos=null};
function featOrder(){fSlot=Math.floor(Date.now()/6e4);const by={};FEAT.map(id=>ALL.find(x=>String(x.id)===id)).filter(Boolean).forEach(x=>(by[x.ag]=by[x.ag]||[]).push(x));
 const g=Object.keys(by).sort(),n=g.length;if(!n)return[];const t=fSlot%n,round=Math.floor(fSlot/n),out=[];
 for(let k=0;k<Math.max(...g.map(a=>by[a].length));k++)for(let i=0;i<n;i++){const l=by[g[(t+i)%n]];if(k<l.length)out.push(l[(k+round)%l.length])}
 return out}
/* three equal sets of the ads stand side by side: the row stays in the middle one, and goes back one set without anyone seeing it */
function featBuild(html,n){if(html!=null){fHtml=html;fN=n}fl.innerHTML=fHtml;fW=fl.clientWidth;const w=fStep();fSet=fN*w;fPos=fTo=null;
 const roll=fN>1&&w>0&&fSet>=fW-28;$('#pfeat').classList.toggle('all',!roll);fl.classList.toggle('roll',roll);if(!roll){fSet=0;return}
 fl.insertAdjacentHTML('beforeend',fHtml+fHtml);[...fl.children].forEach((c,i)=>{if(i<fN||i>=2*fN){c.setAttribute('aria-hidden','true');c.querySelectorAll('a,button').forEach(b=>b.tabIndex=-1)}});fJump(fSet)}
const fMid=x=>x<fSet?x+fSet:x>=2*fSet?x-fSet:x;
function featGo(d){if(!fSet)return;const w=fSet/fN;let x=fl.scrollLeft,to=fTo!=null?fTo+d*w:(d>0?Math.floor(x/w+.15)+1:Math.ceil(x/w-.15)-1)*w;
 if(to<w||to>2*fSet+w){const s=to<w?fSet:-fSet;x+=s;to+=s;fJump(x)}
 fTo=to;fWait(4000);fl.scrollTo({left:to,behavior:calm.matches?'instant':'smooth'});clearTimeout(featGo.t);featGo.t=setTimeout(()=>{fTo=null},700)}
function featRoll(t){requestAnimationFrame(featRoll);const dt=Math.min(50,t-fLast);fLast=t;
 if(!fSet||calm.matches||!fSeen||fMouse||fDown||dlg.open||Date.now()<fHold){fPos=null;return}
 if(fPos==null)fPos=fl.scrollLeft;fPos=fMid(fPos+SPEED*dt/1000);fl.scrollLeft=fPos}
requestAnimationFrame(featRoll);
fl.addEventListener('pointerenter',e=>{if(e.pointerType==='mouse'){fMouse=true;fPos=null}});fl.addEventListener('pointerleave',e=>{if(e.pointerType==='mouse'){fMouse=false;fWait(500)}});
fl.addEventListener('touchstart',()=>{fDown=true;fPos=null},{passive:true});['touchend','touchcancel'].forEach(n=>fl.addEventListener(n,e=>{fDown=e.touches.length>0;fWait(2500)},{passive:true}));
fl.addEventListener('scroll',()=>{if(fPos==null&&Date.now()<fHold&&fTo==null)fWait(1500)},{passive:true});fl.addEventListener('wheel',()=>fWait(1500),{passive:true});fl.addEventListener('keyup',e=>{if(/^(Tab|Arrow)/.test(e.key))fWait(8000)});fl.addEventListener('click',()=>fWait(2500));
new IntersectionObserver(e=>{fSeen=e[e.length-1].isIntersecting}).observe(fl);new ResizeObserver(()=>{if(fl.clientWidth&&fl.clientWidth!==fW&&fHtml)featBuild()}).observe(fl);
document.querySelectorAll('[data-fgo]').forEach(b=>b.addEventListener('click',()=>featGo(+b.dataset.fgo)));
/* with the mouse on a photo, the picture itself comes out larger, like the work pictures on the Designat page */
let zEl=null,zT=0;const zOff=()=>{clearTimeout(zT);zT=0;if(zEl){const e=zEl;zEl=null;e.classList.remove('on');setTimeout(()=>e.remove(),260)}};
function zOn(w){const a=w.querySelector('.pimg'),im=a.querySelector('img'),r=a.getBoundingClientRect(),W=Math.min(r.width*1.85,640,innerWidth-24),H=W*433/640,id=w.closest('.pcard').dataset.id;zOff();
 const e=document.createElement('div');e.className='pzoom';e.setAttribute('aria-hidden','true');const x=Math.max(12,Math.min(innerWidth-W-12,r.left+r.width/2-W/2)),y=Math.max(12,Math.min(innerHeight-H-12,r.top+r.height/2-H/2));
 e.style.cssText=`left:${x}px;top:${y}px;width:${W}px;height:${H}px;--s:${r.width/W}`;e.innerHTML=`<img src="${im.src}" alt=""><img data-pk="g:${esc(id)}:${+w.dataset.i||0}" alt="">`;e.w=w;document.body.append(e);e.offsetWidth;e.classList.add('on');zEl=e}
if(matchMedia('(hover:hover)').matches){fl.addEventListener('mousemove',e=>{const w=e.target.closest('.pimgw');if(!w||e.target.closest('button'))return zOff();if(zEl&&zEl.w===w||zT)return;zT=setTimeout(()=>{zT=0;zOn(w)},140)});
 fl.addEventListener('mouseleave',zOff);['scroll','wheel'].forEach(n=>addEventListener(n,zOff,{passive:true,capture:true}));fl.addEventListener('mousedown',zOff)}
/* a press makes the card grow for a moment, then the full ad opens with all its photos */
fl.addEventListener('click',e=>{const c=e.target.closest('.pcard');if(!c||e.defaultPrevented||e.ctrlKey||e.metaKey||e.shiftKey||e.target.closest('button,.pacts'))return;e.preventDefault();
 c.classList.add('pop');setTimeout(()=>{c.classList.remove('pop');const h='#p-'+c.dataset.id;if(location.hash===h)route();else location.hash=h},calm.matches?0:240)});
$('#fagent').addEventListener('change',e=>{st.agent=e.target.value;apply()});
[['#farea','area'],['#ftype','type'],['#fbeds','beds'],['#fmax','max'],['#ffurn','furn'],['#fsort','sort']].forEach(([s,k])=>$(s).addEventListener('change',e=>{st[k]=e.target.value;apply()}));
let qt;$('#fq').addEventListener('input',e=>{clearTimeout(qt);qt=setTimeout(()=>{st.q=e.target.value;apply()},180)});
$('#pmore').addEventListener('click',more);
$('#lang').addEventListener('click',()=>setTimeout(fillSelects,0));
$('#freset').addEventListener('click',()=>{Object.assign(st,{q:'',area:'',type:'',beds:'',max:'',furn:'',sort:'new',agent:''});$('#fq').value='';$('#fbeds').value='';$('#fsort').value='new';fillSelects();apply()});

/* routing: #p-<id> opens a property, #agent-<id> filters by agent */
function route(){
 const h=location.hash.slice(1);
 if(/^p-[\w-]+$/.test(h)){const x=ALL.find(y=>y.id===h.slice(2));if(x){if(!inC(x,st.cat)){st.cat=String(x.c);fillSelects();apply()}openP(x.id)}return}
 if(dlg.open)dlg.close();
 const m=h.match(/^agent-(\d+)$/);
 if(m&&DB.agents[m[1]]){st.agent=m[1];const cats=[...new Set(ALL.filter(x=>x.ag===m[1]).map(x=>String(x.c)))];if(!cats.includes(st.cat))st.cat=cats.includes('2')?'2':cats[0];fillSelects();apply();$('#listings').scrollIntoView()}
}
addEventListener('hashchange',route);

Promise.all([fetch('data/listings.json').then(r=>r.json()),fetch('data/packs.json').then(r=>r.json()).catch(()=>({})),fetch('data/featured.json',{cache:'no-store'}).then(r=>r.json()).catch(()=>({ids:[]})),fetch('data/urls.json').then(r=>r.ok?r.json():{}).catch(()=>({})),fetch('data/offplan.json').then(r=>r.ok?r.json():[]).catch(()=>[])]).then(async([d,pk,fe,ur,op])=>{URLS=ur||{};
 PK=pk;DB=d;FEAT=(fe.ids||[]).map(String);ALL=d.rows.map(toObj);const OP=new Set((op||[]).map(String));ALL.forEach(x=>{if(OP.has(String(x.id)))x.op=true});
 $('#pupd').innerHTML=both('Listings updated '+esc(d.updated),'آخر تحديث للعقارات '+esc(d.updated));
 const draw=()=>{const fx=featOrder();$('#pfeat').hidden=!fx.length;featBuild(fx.map(card).join(''),fx.length);agentsBar();fillSelects();apply()};
 const first=await Promise.race([teamFeed,new Promise(r=>setTimeout(r,1500,'late'))]);
 if(first&&first!=='late')addTeam(first);draw();route();
 if(first==='late'){const t=await teamFeed;if(t){addTeam(t);draw();if(!dlg.open)route()}}
}).catch(()=>{$('#plist').innerHTML=`<p class="pnone">${both('Listings could not load. Please refresh.','تعذر تحميل العقارات. حدّث الصفحة.')}</p>`});

addEventListener('claude:export',e=>e.detail.setRows('#plist',view.map(x=>({Ref:x.id,Title:x.ti,Type:x.t,Area:x.lf,Price:'BHD '+fmt(x.pr)+(x.per==='monthly'?'/month':''),Beds:x.b,Baths:x.ba,'Size m²':x.sz,Agent:agentOf(x).n,Link:shareUrl(x)}))));

// Area-only map: one circle per area, never the building.
const AREA_LL={"Al Juffair":[26.214,50.604],"Seef":[26.235,50.545],"The Lagoon":[26.290,50.660],"Amwaj Avenue":[26.293,50.657],"Amwaj Marina":[26.288,50.664],"Amwaj Islands":[26.290,50.660],"Amwaj Homes":[26.295,50.663],"Amwaj Beachfront":[26.297,50.660],"Al Marsa Floating City":[26.286,50.668],"Bahrain Bay":[26.244,50.585],"Reef Island":[26.244,50.565],"Hidd":[26.245,50.650],"Marassi Al Bahrain":[26.267,50.643],"Marassi Residences":[26.267,50.643],"Adliya":[26.211,50.590],"Water Garden City":[26.228,50.595],"Sanabis":[26.224,50.544],"Busaiteen":[26.265,50.610],"Breeze of Dilmunia":[26.258,50.625],"Essence of Dilmunia":[26.258,50.625],"Canal View":[26.256,50.627],"The Treasure":[26.260,50.623],"Mahooz":[26.212,50.580],"Manama Sea Front":[26.235,50.572],"Al Naseem":[26.205,50.560],"Arad":[26.250,50.630],"Karbabad":[26.230,50.530],"Muharraq":[26.257,50.611],"Riffa Al Sharqi":[26.120,50.565]};
let MAP=null,MLAYER=null;
function mapOK(){return /kr-sp\.com$|localhost$/.test(location.hostname)}
function loadLeaflet(){return new Promise(res=>{if(window.L)return res();const c=document.createElement('link');c.rel='stylesheet';c.href='/vendor/leaflet/leaflet.css';document.head.appendChild(c);const j=document.createElement('script');j.src='/vendor/leaflet/leaflet.js';j.onload=res;document.head.appendChild(j)})}
async function drawMap(){const box=$('#pmap');if(box.hidden)return;
 if(!mapOK()){box.innerHTML=`<p class="pmapmsg">${T('The map opens on kr-sp.com.','الخريطة متاحة على kr-sp.com.')}</p>`;return}
 await loadLeaflet();
 if(!MAP){MAP=L.map(box,{scrollWheelZoom:false}).setView([26.24,50.6],11);L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:14,attribution:'&copy; OpenStreetMap'}).addTo(MAP)}
 MAP.setMaxZoom(14);if(MLAYER)MLAYER.remove();MLAYER=L.layerGroup().addTo(MAP);
 const by={};view.forEach(x=>{(by[x.ln]=by[x.ln]||[]).push(x)});
 Object.entries(by).forEach(([a,xs])=>{const ll=AREA_LL[a];if(!ll)return;const lo=Math.min(...xs.map(x=>x.pr));
  L.circle(ll,{radius:500+Math.sqrt(xs.length)*180,color:'#1f2a5c',fillColor:'#c2ab7e',fillOpacity:.55,weight:2}).addTo(MLAYER)
   .bindTooltip(`<b>${esc(AA(a))}</b><br>${xs.length} ${T('listings','عقار')} · ${T('from','من')} BHD ${fmt(lo)}`,{direction:'top'})
   .on('click',()=>{st.area=a;$('#pmap').hidden=true;$('#pmapbtn').classList.remove('on');fillSelects();apply();$('#listings').scrollIntoView()})});
 setTimeout(()=>MAP.invalidateSize(),50)}
$('#pmapbtn').addEventListener('click',()=>{const b=$('#pmap');b.hidden=!b.hidden;$('#pmapbtn').classList.toggle('on',!b.hidden);document.querySelector('.pmapnote').hidden=b.hidden;drawMap()});

}
