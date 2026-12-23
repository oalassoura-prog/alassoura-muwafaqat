const V='muw-30bdb435d3', CORE=["./", "index.html", "book.html", "manifest.webmanifest", "icon-192.png", "icon-512.png", "fonts/Amiri-400-arabic.woff2", "fonts/Amiri-400-latin.woff2", "fonts/Amiri-700-arabic.woff2", "fonts/Amiri-700-latin.woff2", "fonts/NotoNaskhArabic-400-arabic.woff2", "fonts/NotoNaskhArabic-400-latin.woff2", "fonts/ReemKufi-500-arabic.woff2", "fonts/ReemKufi-500-latin.woff2", "fonts/Tajawal-700-arabic.woff2", "fonts/Tajawal-700-latin.woff2", "fonts/Tajawal-800-arabic.woff2", "fonts/Tajawal-800-latin.woff2"];
self.addEventListener('install',e=>e.waitUntil(caches.open(V).then(c=>c.addAll(CORE.map(u=>new Request(u,{cache:'reload'})))).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k.startsWith('muw-')&&k!==V&&k!=='muw-pdf').map(k=>caches.delete(k)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{
  const r=e.request, u=new URL(r.url);
  if(r.method!=='GET'||u.origin!==location.origin) return;
  const hit=()=>caches.match(r,{ignoreSearch:true});
  if(r.mode==='navigate'&&!u.pathname.endsWith('.pdf')){
    // الشبكة أولاً ليصل التحديث؛ فإن غابت أو تأخرت أربع ثوانٍ فالنسخة المحفوظة
    e.respondWith((async()=>{
      const net=fetch(r).then(x=>{ if(!x.ok) throw 0; return x; });
      const slow=new Promise(ok=>setTimeout(ok,4000));
      try{ const x=await Promise.race([net,slow]); if(x) return x; const c=await hit(); return c||net; }
      catch(_){ return (await hit())||Response.error(); }
    })());
  } else if(u.pathname.endsWith('.pdf')){
    // ملفات PDF كبيرة: تُحفظ بعد أول فتح لها
    e.respondWith(fetch(r).then(x=>{ if(x.status===200){ const c=x.clone(); e.waitUntil(caches.open('muw-pdf').then(k=>k.put(u.pathname,c))); } return x; }).catch(async()=>(await caches.match(u.pathname))||Response.error()));
  } else e.respondWith(hit().then(c=>c||fetch(r)));
});
