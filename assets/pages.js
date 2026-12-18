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
