/* Lead tracking: counts WhatsApp/call/email clicks per agent and listing. Set GA_ID to switch on. */
(function(){const GA_ID='';if(!GA_ID||!/kr-sp\.com$/.test(location.hostname))return;
const s=document.createElement('script');s.async=1;s.src='https://www.googletagmanager.com/gtag/js?id='+GA_ID;document.head.appendChild(s);
window.dataLayer=window.dataLayer||[];window.gtag=function(){dataLayer.push(arguments)};gtag('js',new Date());gtag('config',GA_ID,{anonymize_ip:true});
document.addEventListener('click',e=>{const a=e.target.closest('a[href^="https://wa.me/"],a[href^="tel:"],a[href^="mailto:"]');if(!a)return;
 const h=a.getAttribute('href'),ch=h.startsWith('tel:')?'call':h.startsWith('mailto:')?'email':(/wa\.me\/\?/.test(h)?'share':'whatsapp');
 const t=decodeURIComponent(h),ref=(t.match(/Ref:? ?(\d{6,})/)||t.match(/الرقم المرجعي: (\d+)/)||[])[1]||'',num=(h.match(/wa\.me\/(\d+)/)||h.match(/tel:\+?(\d+)/)||[])[1]||'';
 gtag('event','lead_'+ch,{agent_number:num,listing_ref:ref,page:location.pathname+location.hash})},true)})()
