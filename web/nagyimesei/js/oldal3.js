
(()=>{
  const G=CONFIG.giftBox, NG=window.nmGift; if(!G||!G.on||!NG||!NG.percent) return;
  const expired=G.until&&new Date()>new Date(G.until); if(expired&&!NG.claimed()) return;   // határidő után már csak a korábban kinyitott kedvezmény marad
  const $=id=>document.getElementById(id), dlg=$('gbx'); if(!dlg||typeof dlg.showModal!=='function') return;
  const eb=CONFIG.earlyBird&&CONFIG.earlyBird.on, base=eb?CONFIG.earlyBird.price:CONFIG.price;
  dlg.querySelectorAll('[data-gbx-pct]').forEach((e,i)=>e.textContent=(i?'':'−')+NG.percent+'%');
  $('gbxOld').textContent=base; $('gbxNew').textContent=NG.apply(base);
  /* konfetti */
  const conf=dlg.querySelector('.gbx-conf'), cols=['#e8c35a','#b5603a','#466650','#9cc4a4','#f0cd66','#a4532a'];
  for(let i=0;i<34;i++){ const c=document.createElement('i'), a=Math.random()*Math.PI*2, d=110+Math.random()*130;
    c.style.cssText=`background:${cols[i%cols.length]};--dx:${Math.cos(a)*d}px;--dy:${Math.sin(a)*d-40}px;--r:${Math.random()*720-360}deg;animation-delay:${.2+Math.random()*.15}s`;
    conf.appendChild(c); }
  /* már megnyitott kedvezmény: kis jelzés az ár alatt */
  const chip=()=>{ if(!NG.claimed()||$('giftChip')) return; const pp=$('planPrice'); if(!pp) return;
    const s=document.createElement('span'); s.id='giftChip'; s.className='gift-chip'; s.textContent='🎁 '+NG.percent+'% ajándékkedvezmény beállítva';
    (pp.closest('label')||pp).insertAdjacentElement('afterend',s); };
  /* akciós sáv felül: amíg nincs kinyitva, innen bármikor újra elő lehet hozni a dobozt */
  const bar=$('giftBar');
  const paintBar=()=>{ if(!bar) return; bar.hidden=false; document.body.classList.add('has-gb');
    if(NG.claimed()){ bar.classList.add('on');
      bar.innerHTML=`<span>🎁 <b><span class="lg">${NG.percent}% ajándékkedvezményed aktív:</span><span class="sh">−${NG.percent}% aktív:</span></b> ${NG.apply(base)} <s>${base}</s></span><a href="#elorendeles">Előrendelés</a>`; }
    else { bar.classList.remove('on');
      bar.innerHTML=`<span>🎁 <b>Ajándék vár rád:</b> <span class="lg">${NG.percent}% kedvezmény az előrendelésre, december 24-ig</span><span class="sh">−${NG.percent}% kedvezmény</span></span><button type="button" id="giftBarBtn">Kinyitom</button>`;
      $('giftBarBtn').addEventListener('click',()=>{ if(!dlg.open){ dlg.showModal(); track('giftbox_show','sav',false); } }); } };
  paintBar();
  if(NG.claimed()){ chip(); return; }
  const openBox=()=>{ if(dlg.classList.contains('open')) return; dlg.classList.add('open'); NG.claim();
    if(window.nmRepaint) window.nmRepaint(); chip(); paintBar(); track('giftbox_open',NG.percent+'%',true); setTimeout(()=>$('gbxGo').focus(),900); };
  $('gbxOpen').addEventListener('click',openBox);
  $('gbxGo').addEventListener('click',()=>{ dlg.close(); });
  dlg.addEventListener('click',e=>{ if(e.target===dlg||e.target.closest('[data-gbx-close]')) dlg.close(); });
  dlg.addEventListener('close',()=>track('giftbox_close',dlg.classList.contains('open')?'kinyitva':'bezarva',true));
  let shown=false; try{ shown=sessionStorage.getItem('nm_gbx')==='1'; }catch(e){}
  let waits=0;
  const tryAuto=()=>{ if(shown||dlg.open||document.querySelector('dialog[open]')) return;
    if(document.querySelector('.consent')&&waits++<6){ setTimeout(tryAuto,2500); return; }   // előbb a sütisáv (legfeljebb ~15 mp-ig várunk rá)
    const a=document.activeElement; if(a&&a.closest&&a.closest('#orderForm')) return;     // ne zavarjuk az űrlapkitöltést
    shown=true; try{ sessionStorage.setItem('nm_gbx','1'); }catch(e){}
    dlg.showModal(); track('giftbox_show',why||'',true); };
  /* nem időzítve: csak (1) az előrendelő résznél, vagy (2) amikor távozni készül */
  let why=''; const fire=r=>{ if(shown) return; why=r; tryAuto(); };
  const t0=Date.now(), el=$('elorendeles');
  if(el&&'IntersectionObserver' in window){ const io=new IntersectionObserver(es=>{ if(es.some(e=>e.isIntersecting)){ io.disconnect(); setTimeout(()=>fire('urlap'),1200); } },{rootMargin:'0px 0px -45% 0px'}); io.observe(el); }
  document.addEventListener('mouseout',e=>{ if(!e.relatedTarget&&e.clientY<=0&&Date.now()-t0>8000) fire('kilepes'); });
  let maxY=0, hist=[];
  addEventListener('scroll',()=>{ const y=scrollY, now=Date.now(); maxY=Math.max(maxY,y); hist.push([now,y]); while(hist.length&&now-hist[0][0]>800) hist.shift();
    const h=document.documentElement.scrollHeight-innerHeight; if(h<=0||Date.now()-t0<10000||maxY/h<.3) return;
    if(hist.length>1&&hist[0][1]-y>innerHeight*1.2) fire('visszagorget'); },{passive:true});
})();
