
(()=>{
  const R=CONFIG.reserve; if(!R||!R.on) return;
  const $=id=>document.getElementById(id), dlg=$('rsv'), form=$('rsvForm');
  if(!dlg||typeof dlg.showModal!=='function') return;
  const num=t=>Number(String(t).replace(/[^0-9]/g,''))||0, ft=n=>String(n).replace(/\B(?=(\d{3})+(?!\d))/g,' ')+' Ft';
  document.querySelectorAll('[data-rsv-price]').forEach(e=>e.textContent=R.price.replace(/ /g,' '));
  document.querySelectorAll('[data-rsv-full]').forEach(e=>e.textContent=CONFIG.price.replace(/ /g,' '));
  document.querySelectorAll('[data-rsv-limit]').forEach(e=>e.textContent=R.limit);
  document.querySelectorAll('[data-rsv-days]').forEach(e=>e.textContent=R.payDays);
  document.querySelectorAll('[data-rsv-launch]').forEach(e=>e.textContent=R.launch);
  let left=null;
  const paintLeft=()=>{ const el=$('rsvLeft'); if(left==null){ el.innerHTML=''; return; }
    if(left<=0){ el.innerHTML='<b>A kedvezményes helyek elfogytak.</b> Feliratkozhatsz a várólistára: ha valaki nem fizet, sorban szólunk.'; $('rsvBtn').textContent='Feliratkozom a várólistára'; return; }
    el.innerHTML=`Még <b>${left}</b> doboz foglalható ezen az áron.<span class="bar"><i style="width:${Math.min(100,(R.limit-left)/R.limit*100)}%"></i></span>`; };
  if(CONFIG.endpoint){ fetch(CONFIG.endpoint+'?count=1').then(r=>r.json()).then(d=>{ if(typeof d.reserved==='number'){ left=Math.max(0,(d.limit||R.limit)-d.reserved); paintLeft(); } }).catch(()=>{}); }
  const strip=$('rsvStrip'); if(strip){ strip.hidden=false; strip.addEventListener('click',()=>open('strip')); }
  let shown=false; try{ shown=sessionStorage.getItem('nm_rsv')==='1'; }catch(e){}
  function open(src){ if(dlg.open) return; try{ sessionStorage.setItem('nm_rsv','1'); }catch(e){} shown=true;
    dlg.showModal(); track('reserve_open',src||'',false); }
  dlg.addEventListener('click',e=>{ if(e.target===dlg||e.target.closest('[data-rsv-close]')) dlg.close(); });
  dlg.addEventListener('close',()=>track('reserve_close','',true));
  /* automatikus megnyitás: hirdetésből (?foglalas / #foglalas) azonnal, egyébként egyszer munkamenetenként, várakozás után,
     de csak ha nincs nyitva a sütisáv, és a látogató nem éppen az előrendelő űrlapot tölti */
  const q=new URLSearchParams(location.search);
  if(q.get('foglalas')==='megerositve'){ const t=document.createElement('div'); t.className='rsv-toast'; t.setAttribute('role','status');
      t.innerHTML='<span><b>Megerősítetted a foglalásodat.</b> Induláskor e-mailben küldjük a fizetési linket. Köszönjük!</span><button type="button" aria-label="Bezárás">×</button>';
      document.body.appendChild(t); t.querySelector('button').onclick=()=>t.remove(); setTimeout(()=>t.remove(),12000);
      try{ pixel('track','CompleteRegistration',{content_name:'foglalas_30'}); }catch(e){} track('reserve_confirmed_view','',true); shown=true; }
  const wantNow=q.has('foglalas')&&q.get('foglalas')!=='megerositve' || location.hash==='#foglalas';
  const tryAuto=src=>{ if(shown||dlg.open) return; if(src!=='link'&&document.querySelector('.consent')) { setTimeout(()=>tryAuto(src),3000); return; }
    const a=document.activeElement; if(a&&a.closest&&a.closest('#orderForm')) return; open(src); };
  if(wantNow) setTimeout(()=>tryAuto('link'),600);
  else if(!shown){ setTimeout(()=>tryAuto('timer'),R.delay||20000);
    document.addEventListener('mouseout',e=>{ if(!e.relatedTarget&&e.clientY<=0) tryAuto('exit'); }); }
  form.addEventListener('submit',async e=>{ e.preventDefault(); const err=$('rsvErr'); err.textContent='';
    const f=Object.fromEntries(new FormData(form).entries());
    if(f.website) return;
    if(!f.name.trim()||!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(f.email.trim())){ err.textContent='Add meg a neved és egy érvényes e-mail-címet.'; return; }
    if(String(f.phone).replace(/\D/g,'').length<9){ err.textContent='Add meg a telefonszámodat, hogy induláskor elérjünk.'; return; }
    if(!/^\d{4}$/.test(f.zip)||!f.city.trim()||!f.street.trim()){ err.textContent='Add meg a szállítási címet (irányítószám, település, utca).'; return; }
    if(!form.commit.checked){ err.textContent='A kedvezményes árhoz pipáld be a fizetési vállalást.'; return; }
    if(!form.consent.checked){ err.textContent='A foglaláshoz fogadd el az adatkezelést.'; return; }
    const qty=Number(f.qty)||1, ref='F-'+Date.now().toString(36).toUpperCase().slice(-6);
    const payload={kind:'reserve',session:SESSION,ref,name:f.name.trim(),email:f.email.trim(),phone:f.phone.trim(),zip:f.zip,city:f.city.trim(),street:f.street.trim(),
      color:f.color,qty,unit:R.price,total:ft(num(R.price)*qty),utm:(typeof UTM!=='undefined'?UTM:''),waitlist:left===0,website:f.website||''};
    const btn=$('rsvBtn'); btn.disabled=true; btn.textContent='Küldés…';
    const ok=await send(payload);
    if(!ok&&CONFIG.endpoint){ btn.disabled=false; btn.textContent='Lefoglalom 30%-kal olcsóbban'; err.textContent='Nem sikerült elküldeni. Ellenőrizd az internetkapcsolatot, és próbáld újra.'; return; }
    try{ pixel('track','Lead',{content_name:'Nagyi meséi doboz',content_category:'foglalas_30',value:num(R.price)*qty,currency:'HUF'}); }catch(e){}
    track('reserve_submit',qty+' db',false);
    $('rsvMail').textContent=payload.email; $('rsvMain').hidden=true; $('rsvDone').hidden=false; });
})();
