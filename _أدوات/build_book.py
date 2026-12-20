# -*- coding: utf-8 -*-
"""
يبني «كتاب الحواشي»: كل صفحة من الموافقات صفحةٌ مستقلة، المتن في الوسط بإطار،
وحواشي الشرح تحيط به يميناً ويساراً ثم أسفله، وطول الصفحة على قدر الحاجة.

الاستعمال:
  python3 build_book.py <ملف-المحتوى.py> <الناتج-بلا-امتداد>
ينتج: <الناتج>.html و<الناتج>.pdf (بطباعة Chrome بلا واجهة).
"""
import html
import importlib.util
import re
import subprocess
import sys
from pathlib import Path

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def load(path):
    spec = importlib.util.spec_from_file_location("content", path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def esc(s):
    return html.escape(s, quote=False)


def inline(s):
    s = esc(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"\[\[(.+?)\]\]", r'<a class="nref" id="r-\1" href="#n-\1">\1</a>', s)
    s = re.sub(r"\(\((.+?)\)\)", r'<sup class="dfn">(\1)</sup>', s)
    s = re.sub(r"(﴿[^﴾]*﴾)", r'<span class="ayah">\1</span>', s)
    s = s.replace("\n\n", '<span class="brk"></span>').replace("\n", "<br>")
    return s


def matn_html(paras):
    out = []
    for p in paras:
        if p.startswith("§"):
            out.append(f'<h3 class="fasl">{esc(p[1:])}</h3>')
        elif p.startswith("@"):
            out.append(f'<p class="item">{inline(p[1:])}</p>')
        else:
            out.append(f"<p>{inline(p)}</p>")
    return "\n".join(out)


def note_html(num, n, refs):
    parts = [f'<div class="note" id="n-{num}" data-num="{num}">',
             f'<div class="nh"><a class="num" href="#r-{num}">{num}</a><span class="nt">{esc(n["t"])}</span></div>']
    if n.get("s"):
        parts.append(f'<p class="ns">{inline(n["s"])}</p>')
    # ما بعد الخلاصة يُطوى في ملف الويب («المزيد / أقل») ويظهر كاملاً في PDF
    has_more = any(n.get(k) for k in ("e", "l", "m", "q", "x", "r"))
    if has_more:
        parts.append('<button class="tog" type="button">المزيد ▾</button><div class="more">')
    if n.get("e"):
        parts.append(f'<p class="ne"><span class="lbl">تفصيل</span>{inline(n["e"])}</p>')
    if n.get("l"):
        parts.append(f'<p class="nl"><span class="lbl">لغة</span>{inline(n["l"])}</p>')
    if n.get("m"):
        parts.append(f'<p class="nm"><span class="lbl">توضيح المثال</span>{inline(n["m"])}</p>')
    if n.get("q"):
        parts.append(f'<p class="nq"><span class="lbl">القصة والشاهد</span>{inline(n["q"])}</p>')
    if n.get("x"):
        parts.append(f'<p class="nx"><span class="lbl">التخريج</span>{inline(n["x"])}</p>')
    rs = n.get("r") or []
    if rs:
        items = []
        for key, comment in rs:
            name, url = refs[key]
            short = re.sub(r"(\D)([٠-٩]+)$", r"\1 \2", key.split("@")[0]).replace("-", " ")
            link = f'<a href="{url}">{esc(short)}</a>' if url else esc(short)
            items.append(f"{link}{(': ' + inline(comment)) if comment else ''}")
        parts.append('<p class="nr"><span class="lbl">مراجع</span>' + " · ".join(items) + "</p>")
    if has_more:
        parts.append("</div>")
    # سطر ملاحظات القارئ: يُحفظ في المتصفح (localStorage)
    parts.append(f'<div class="mynote"><textarea rows="1" data-num="{num}" placeholder="✎ ملاحظتي على هذه الحاشية…"></textarea></div>')
    parts.append("</div>")
    return "\n".join(parts)


CSS = r"""
@import url('https://fonts.googleapis.com/css2?family=Amiri:ital,wght@0,400;0,700;1,400&family=Noto+Naskh+Arabic:wght@400;600;700&family=Reem+Kufi:wght@500;700&family=Tajawal:wght@700;800&display=swap');
html{scroll-behavior:smooth}
:root{--navy:#1a3a5c;--gold:#d4a574;--cream:#f5efe6;--coral:#c97064;--ink:#1f1f1f;--muted:#6b6257;--paper:#fffdf8}
*{box-sizing:border-box}
html,body{margin:0;background:#e9e3d8;color:var(--ink)}
body{font-family:'Noto Naskh Arabic','Geeza Pro',serif;direction:rtl}
a{color:inherit}
.leaf{width:330mm;margin:0 auto 10mm;background:var(--paper);padding:12mm 12mm 10mm;break-after:page;position:relative}
.runhead{display:flex;justify-content:space-between;align-items:baseline;font-family:'Reem Kufi',sans-serif;color:var(--navy);
  border-bottom:1.5px solid var(--gold);padding-bottom:2mm;margin-bottom:5mm;font-size:13pt}
.runhead .pg{font-size:20pt;font-weight:700}
.runhead .sec{font-size:11pt;color:var(--muted)}
.frame{display:grid;grid-template-columns:72mm 1fr 72mm;gap:6mm;align-items:start}
.col{display:flex;flex-direction:column;gap:3mm;min-height:10mm}
.book{background:#fff;border:1px solid #cdbfa8;outline:3px double var(--gold);outline-offset:3px;padding:7mm 7mm 5mm;
  font-family:'Amiri',serif;font-size:14.5pt;line-height:2.05;text-align:justify}
.book p{margin:0 0 2.5mm;text-indent:6mm}
.book p.item{text-indent:0;padding-right:10mm;margin-bottom:1mm}
.book h3.fasl{text-align:center;font-family:'Amiri',serif;font-weight:700;font-size:17pt;margin:3mm 0 2mm;color:#000}
.book .ayah{font-weight:700}
.dfn{font-size:9pt;color:#555;font-family:'Amiri',serif;vertical-align:super;line-height:0}
.nref{display:inline-flex;align-items:center;justify-content:center;min-width:7.4mm;height:7.4mm;padding:0 1.2mm;margin:0 1.2mm;border-radius:3.7mm;
  background:var(--navy);color:#fff;font-family:'Tajawal',sans-serif;font-size:11.5pt;font-weight:800;text-decoration:none;
  vertical-align:middle;line-height:1;padding-top:.5mm;box-shadow:0 0 0 1.5px var(--gold);cursor:pointer;transition:transform .15s,box-shadow .2s}
.nref,.dfn{text-indent:0}
.nref:hover{transform:scale(1.12)}
.nref.active{background:var(--coral);box-shadow:0 0 0 3px var(--gold)}
.note{transition:box-shadow .25s,background .25s,opacity .25s,transform .25s,border-color .25s}
.note.active{background:#fff;border-right:6px solid var(--coral);transform:scale(1.03);opacity:1;
  box-shadow:0 0 0 2.5px var(--coral),0 8px 22px rgba(26,58,92,.28);position:relative;z-index:2}
.note.active .num{background:var(--coral);transform:scale(1.15)}
.note.active .nt{color:var(--coral)}
.note.dim{opacity:.35;filter:grayscale(.6)}
.bookfn{margin-top:4mm;border-top:1px solid #999;padding-top:2.5mm;font-size:10.5pt;line-height:1.75;color:#333;text-indent:0}
.bookfn p{text-indent:0!important;margin:0 0 1.2mm}
.bookfn .cap{font-family:'Reem Kufi',sans-serif;font-size:8.5pt;color:var(--muted);display:block;margin-bottom:1mm}
.note{background:var(--cream);border-right:3px solid var(--gold);border-radius:2mm;padding:2.6mm 3mm;font-size:9.6pt;line-height:1.75;break-inside:avoid}
.note .nh{display:flex;align-items:center;gap:2mm;margin-bottom:1mm}
.note .num{display:inline-flex;align-items:center;justify-content:center;min-width:7mm;height:7mm;padding:0 1mm;padding-top:.5mm;border-radius:3.5mm;
  background:var(--navy);color:#fff;font-family:'Tajawal',sans-serif;font-weight:800;font-size:11pt;line-height:1;text-decoration:none;
  box-shadow:0 0 0 1.5px var(--gold);cursor:pointer}
.note .nt{font-family:'Reem Kufi',sans-serif;color:var(--navy);font-size:10.5pt;font-weight:700}
.note p{margin:0 0 1.2mm}
.note .lbl{display:inline-block;font-family:'Reem Kufi',sans-serif;font-size:8pt;color:#fff;background:var(--coral);border-radius:1.2mm;padding:0 1.5mm;margin-left:1.5mm}
.note .nx .lbl{background:#7a6a55}
.note .nl .lbl{background:#4d7c6f}
.note .nm .lbl{background:#b08442}
.note .nl{border-top:1px dashed #d9ccb6;padding-top:1mm}
.note .brk{display:block;height:1.6mm}
.note .ne .lbl{background:var(--navy)}
.note .more{display:none;margin-top:1mm}
.note.open .more{display:block}
.note .tog{display:block;margin:1mm 0 0 auto;border:0;background:none;color:var(--coral);font-family:'Reem Kufi',sans-serif;
  font-size:9pt;cursor:pointer;padding:.5mm 1mm}
.note .tog:hover{text-decoration:underline}
html.print .note .more{display:block}
html.print .note .tog{display:none}
.note .nr{color:#3d4f63;font-size:9pt}
.note .nr .lbl{background:var(--navy)}
.note .nr a{color:var(--navy);text-decoration:underline;text-decoration-color:var(--gold)}
.bottom{column-count:2;column-gap:6mm;margin-top:5mm}
.bottom .note{margin-bottom:3mm}
.bottom:empty{display:none}
/* صفحة الغلاف والفهرس */
.cover h1{font-family:'Reem Kufi',sans-serif;color:var(--navy);font-size:30pt;text-align:center;margin:6mm 0 2mm}
.cover .sub{text-align:center;color:var(--muted);font-size:13pt;margin-bottom:6mm}
.legend{display:grid;grid-template-columns:repeat(4,1fr);gap:4mm;margin:6mm 0}
.legend div{border:1px solid #d9ccb6;border-radius:2mm;padding:3mm;font-size:10pt;background:#fff}
.legend b{display:block;font-family:'Reem Kufi',sans-serif;color:var(--navy);margin-bottom:1mm}
.toc{column-count:3;column-gap:8mm;font-size:10.5pt;line-height:1.9}
.toc .pgh{font-family:'Reem Kufi',sans-serif;color:var(--coral);break-after:avoid;margin-top:2mm}
.toc a{text-decoration:none}
.toc a .n{display:inline-block;min-width:6mm;text-align:center;background:var(--navy);color:#fff;border-radius:3mm;font-size:8.5pt;margin-left:2mm}
.refs li{margin-bottom:2mm;font-size:11pt}
.refs a{color:var(--navy)}
.warn{background:#fbefec;border-right:3px solid var(--coral);padding:3mm 4mm;border-radius:2mm;font-size:10.5pt;margin-top:5mm}
h2.sec{font-family:'Reem Kufi',sans-serif;color:var(--navy);border-bottom:1.5px solid var(--gold);padding-bottom:2mm}
@media print{html,body{background:var(--paper)} .leaf{margin:0}}
/* ——— طبقة القارئ: الشريط، الملاحظات، التظليل ——— */
.bar{position:sticky;top:0;z-index:50;display:flex;flex-wrap:wrap;align-items:center;gap:2mm 4mm;background:var(--navy);color:#fff;
  padding:2.2mm 5mm;font-family:'Reem Kufi',sans-serif;font-size:11pt;box-shadow:0 2px 8px rgba(0,0,0,.18)}
.bar a,.bar button,.bar label{color:#fff;text-decoration:none;background:none;border:1px solid rgba(212,165,116,.55);border-radius:2mm;
  padding:.8mm 3mm;font:inherit;cursor:pointer}
.bar a:hover,.bar button:hover,.bar label:hover{background:rgba(212,165,116,.22)}
.bar .ttl{font-weight:700;color:var(--gold);border:0;padding:0}
.bar .grow{flex:1}
.bar .cnt{font-size:9.5pt;color:#e8d7c2}
html.print .bar{display:none}
.mynote{margin-top:1.5mm}
.mynote textarea{width:100%;resize:none;overflow:hidden;border:1px dashed #cdb894;border-radius:1.5mm;background:#fffdf6;
  font-family:'Noto Naskh Arabic',serif;font-size:9.5pt;line-height:1.7;padding:1mm 2mm;color:#2b4a6b;min-height:7mm}
.mynote textarea:focus{outline:none;border-style:solid;border-color:var(--gold);background:#fff}
.mynote textarea.has{border-style:solid;border-color:#9fb6cc;background:#f3f7fb}
html.print .mynote{display:none}
html.print .mynote.has{display:block}
html.print .mynote.has textarea{border:0;background:none;padding:0}
mark.hl{border-radius:1mm;padding:0 .3mm;cursor:pointer;color:inherit}
mark.hl.y{background:#fde68a}
mark.hl.g{background:#bbf7d0}
mark.hl.c{background:#fbcfc5}
mark.hl.b{background:#c7dcf5}
.hlpop{position:absolute;z-index:60;display:none;gap:1.5mm;align-items:center;background:var(--navy);padding:1.5mm 2mm;border-radius:2.5mm;
  box-shadow:0 4px 14px rgba(0,0,0,.25);font-family:'Reem Kufi',sans-serif;font-size:9.5pt;color:#fff}
.hlpop button{width:7mm;height:7mm;border-radius:50%;border:2px solid #fff;cursor:pointer;padding:0}
.hlpop button.y{background:#fde68a}.hlpop button.g{background:#bbf7d0}.hlpop button.c{background:#fbcfc5}.hlpop button.b{background:#c7dcf5}
.hlpop button.del{width:auto;height:auto;border-radius:1.5mm;background:var(--coral);color:#fff;border:0;padding:1mm 2.5mm;font:inherit}
/* الشاشات الصغيرة: عمود واحد، المتن ثم الحواشي */
@media screen and (max-width:900px){
  .leaf{width:auto;margin:0 0 4mm;padding:4mm 3.5mm}
  .frame{display:flex;flex-direction:column;gap:3mm}
  .book{order:0;font-size:13pt;padding:4mm 4mm 3mm;line-height:1.95}
  .col.right{order:1}.col.left{order:2}
  .bottom{column-count:1}
  .note{font-size:10.5pt}
  .legend{grid-template-columns:1fr 1fr}
  .toc{column-count:1}
  .cover h1{font-size:20pt}
  .bar{font-size:10pt;padding:2mm 3mm}
}
"""

PERSONAL_JS = r"""
window.initPersonal=function(){
  const DOC=(document.querySelector('meta[name=doc-id]')||{}).content||'local';
  const K=s=>'muw:'+DOC+':'+s;
  const get=(k,d)=>{try{const v=localStorage.getItem(k);return v==null?d:JSON.parse(v)}catch(e){return d}};
  const put=(k,v)=>{try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}};
  // ——— الملاحظات ———
  function grow(t){t.style.height='auto';t.style.height=t.scrollHeight+'px';t.classList.toggle('has',!!t.value.trim());
    t.parentNode.classList.toggle('has',!!t.value.trim());}
  document.querySelectorAll('.mynote textarea').forEach(t=>{
    t.value=get(K('note:'+t.dataset.num),'')||''; grow(t);
    t.addEventListener('input',()=>{put(K('note:'+t.dataset.num),t.value);grow(t);count();});
  });
  // ——— التظليل ———
  let hls=get(K('hl'),[]);
  const blocks=[...document.querySelectorAll('.leaf .book p, .leaf .book h3, .leaf .note p')];
  blocks.forEach((p,i)=>p.dataset.hid=i);
  function textNodes(el){const w=document.createTreeWalker(el,NodeFilter.SHOW_TEXT);const a=[];let n;while(n=w.nextNode())a.push(n);return a;}
  function wrap(p,s,e,h){
    let pos=0;
    textNodes(p).forEach(n=>{
      const L=n.length, a=Math.max(s,pos), b=Math.min(e,pos+L);
      if(a<b){
        let node=n; if(a-pos>0) node=node.splitText(a-pos); if(b-a<node.length) node.splitText(b-a);
        const m=document.createElement('mark'); m.className='hl '+(h.c||'y'); m.dataset.id=h.id;
        node.parentNode.insertBefore(m,node); m.appendChild(node);
      }
      pos+=L;
    });
  }
  function apply(h){
    const p=document.querySelector('[data-hid="'+h.p+'"]'); if(!p) return;
    let s=h.s, e=h.e; const txt=p.textContent;
    if(txt.slice(s,e)!==h.t){ const i=txt.indexOf(h.t); if(i<0) return; s=i; e=i+h.t.length; }
    wrap(p,s,e,h);
  }
  hls.forEach(apply);
  function unwrap(id){document.querySelectorAll('mark.hl[data-id="'+id+'"]').forEach(m=>{const p=m.parentNode;while(m.firstChild)p.insertBefore(m.firstChild,m);p.removeChild(m);p.normalize();});}
  const pop=document.createElement('div'); pop.className='hlpop';
  pop.innerHTML='<button class="y" data-c="y" title="أصفر"></button><button class="g" data-c="g" title="أخضر"></button><button class="c" data-c="c" title="مرجاني"></button><button class="b" data-c="b" title="أزرق"></button><button class="del" style="display:none">إزالة التظليل</button>';
  document.body.appendChild(pop);
  let pending=null, target=null;
  function show(rect,mode){
    pop.querySelectorAll('[data-c]').forEach(b=>b.style.display=mode==='add'?'':'none');
    pop.querySelector('.del').style.display=mode==='del'?'':'none';
    pop.style.display='flex';
    const top=window.scrollY+rect.bottom+8, left=Math.max(8,Math.min(window.scrollX+rect.left+rect.width/2-pop.offsetWidth/2, document.documentElement.clientWidth-pop.offsetWidth-8));
    pop.style.top=top+'px'; pop.style.left=left+'px';
  }
  function hide(){pop.style.display='none';pending=null;target=null;}
  function onSel(){
    const sel=window.getSelection(); if(!sel||sel.isCollapsed||!sel.rangeCount){return;}
    const r=sel.getRangeAt(0);
    const p1=(r.startContainer.nodeType===1?r.startContainer:r.startContainer.parentNode).closest('[data-hid]');
    const p2=(r.endContainer.nodeType===1?r.endContainer:r.endContainer.parentNode).closest('[data-hid]');
    if(!p1||p1!==p2) return;
    if(r.toString().trim().length<1) return;
    const pre=document.createRange(); pre.setStart(p1,0); pre.setEnd(r.startContainer,r.startOffset);
    const s=pre.toString().length, t=r.toString();
    pending={p:+p1.dataset.hid,s:s,e:s+t.length,t:t};
    show(r.getBoundingClientRect(),'add');
  }
  document.addEventListener('mouseup',e=>{ if(pop.contains(e.target)) return; setTimeout(onSel,10); });
  document.addEventListener('touchend',e=>{ if(pop.contains(e.target)) return; setTimeout(onSel,350); });
  document.addEventListener('selectionchange',()=>{ const s=window.getSelection(); if(s&&s.isCollapsed&&pop.style.display==='flex'&&!target) setTimeout(()=>{const s2=window.getSelection(); if(s2&&s2.isCollapsed&&!target) hide();},200); });
  pop.addEventListener('mousedown',e=>e.preventDefault());
  pop.addEventListener('click',e=>{
    const b=e.target.closest('button'); if(!b) return;
    if(b.dataset.c && pending){ const h=Object.assign({id:Date.now().toString(36)+Math.random().toString(36).slice(2,6),c:b.dataset.c},pending);
      hls.push(h); put(K('hl'),hls); window.getSelection().removeAllRanges(); apply(h); count(); hide(); }
    else if(b.classList.contains('del') && target){ hls=hls.filter(h=>h.id!==target); put(K('hl'),hls); unwrap(target); count(); hide(); }
  });
  document.addEventListener('click',e=>{
    const m=e.target.closest('mark.hl');
    if(m && window.getSelection().isCollapsed){ e.preventDefault(); e.stopPropagation(); target=m.dataset.id; pending=null; show(m.getBoundingClientRect(),'del'); return; }
    if(!pop.contains(e.target) && window.getSelection().isCollapsed) hide();
  },true);
  // ——— العدّاد والتصدير والاستيراد (لكل أجزاء الموقع معاً) ———
  function count(){
    const c=document.querySelector('.bar .cnt'); if(!c) return;
    const n=[...document.querySelectorAll('.mynote textarea')].filter(t=>t.value.trim()).length;
    const ar=x=>x.toLocaleString('ar-EG'); c.textContent=ar(n)+' ملاحظة · '+ar(hls.length)+' تظليل';
  }
  count();
  const ex=document.getElementById('exportBtn');
  if(ex) ex.addEventListener('click',()=>{
    const data={}; for(let i=0;i<localStorage.length;i++){const k=localStorage.key(i); if(k&&k.startsWith('muw:')) data[k]=localStorage.getItem(k);}
    const blob=new Blob([JSON.stringify({app:'muwafaqat',when:new Date().toISOString(),data},null,1)],{type:'application/json'});
    const a=document.createElement('a'); a.href=URL.createObjectURL(blob);
    a.download='ملاحظات-الموافقات-'+new Date().toISOString().slice(0,10)+'.json'; document.body.appendChild(a); a.click(); a.remove();
  });
  const im=document.getElementById('importFile');
  if(im) im.addEventListener('change',()=>{
    const f=im.files[0]; if(!f) return; const r=new FileReader();
    r.onload=()=>{ try{ const j=JSON.parse(r.result); const d=j.data||j; let n=0;
        Object.keys(d).forEach(k=>{ if(k.startsWith('muw:')){ localStorage.setItem(k,d[k]); n++; } });
        alert('تم استيراد '+n+' عنصراً. ستُعاد الصفحة الآن.'); location.reload();
      }catch(e){ alert('الملف غير صالح.'); } };
    r.readAsText(f);
  });
};
"""


def bar_html(title, nav):
    nav = nav or {}
    links = []
    if nav.get("home"):
        links.append(f'<a href="{nav["home"]}">الرئيسية</a>')
    if nav.get("prev"):
        links.append(f'<a href="{nav["prev"]}">→ السابق</a>')
    if nav.get("next"):
        links.append(f'<a href="{nav["next"]}">التالي ←</a>')
    pdf = f'<a href="{nav["pdf"]}">تنزيل <bdi>PDF</bdi></a>' if nav.get("pdf") else ""
    return (f'<nav class="bar"><span class="ttl">{esc(title)}</span>{"".join(links)}<span class="grow"></span>'
            f'<span class="cnt"></span><button id="exportBtn" type="button">تصدير ملاحظاتي</button>'
            f'<label>استيراد<input id="importFile" type="file" accept=".json,application/json" hidden></label>{pdf}</nav>')

JS = r"""
if(location.hash==='#print') document.documentElement.classList.add('print');
document.addEventListener('click',e=>{
  const b=e.target.closest('.note .tog'); if(!b) return;
  e.stopPropagation(); const n=b.closest('.note'); const o=n.classList.toggle('open');
  b.textContent=o?'أقل ▴':'المزيد ▾';
},true);
function px2mm(px){return px*25.4/96}
async function layout(){
  await document.fonts.ready;
  const rules=[];
  document.querySelectorAll('.leaf').forEach((leaf,i)=>{
    const book=leaf.querySelector('.book');
    const R=leaf.querySelector('.col.right'), L=leaf.querySelector('.col.left'), B=leaf.querySelector('.bottom');
    const notes=[...leaf.querySelectorAll('.pool .note')];
    const limit=()=>book.getBoundingClientRect().height;
    // قياس كل حاشية ثم توزيعها بالترتيب: النصف الأول يميناً والباقي يساراً، وما زاد أسفل المتن
    notes.forEach(n=>R.appendChild(n));
    const hs=notes.map(n=>n.getBoundingClientRect().height+11);
    const total=hs.reduce((a,b)=>a+b,0);
    notes.forEach(n=>n.remove());
    let acc=0, side=R;
    notes.forEach((n,k)=>{
      if(side===R && acc>0 && acc+hs[k]/2>total/2) side=L;
      side.appendChild(n);
      if(side.getBoundingClientRect().height>limit()){
        n.remove();
        if(side===R){ side=L; L.appendChild(n); if(L.getBoundingClientRect().height>limit()){ n.remove(); side=B; B.appendChild(n);} }
        else { side=B; B.appendChild(n); }
      }
      acc+=hs[k];
    });
    const pool=leaf.querySelector('.pool'); if(pool) pool.remove();
    const h=Math.ceil(px2mm(leaf.getBoundingClientRect().height))+2;
    const name='p'+i; leaf.style.page=name;
    rules.push(`@page ${name}{size:330mm ${h}mm;margin:0}`);
  });
  const st=document.createElement('style'); st.textContent=rules.join('\n'); document.head.appendChild(st);
  document.body.setAttribute('data-ready','1');
  if(window.initPersonal) window.initPersonal();
  // بعد إعادة التوزيع: الانتقال إلى الصفحة المطلوبة في الرابط (مثل #p-١٠٨)
  if(location.hash && location.hash.length>2 && location.hash!=='#print'){ const t=document.getElementById(decodeURIComponent(location.hash.slice(1))); if(t) t.scrollIntoView(); }
}
// الربط التفاعلي: الضغط على الدائرة يبرز حاشيتها، والضغط على رقم الحاشية يعيد إلى موضعها في المتن
function clearAll(){
  document.querySelectorAll('.active,.dim').forEach(x=>x.classList.remove('active','dim'));
}
function mark(num){
  const note=document.getElementById('n-'+num), ref=document.getElementById('r-'+num);
  const was=note && note.classList.contains('active');
  clearAll();
  if(!note || was) return false;            // ضغطة ثانية تلغي الإبراز
  note.classList.add('active'); if(ref) ref.classList.add('active');
  note.closest('.leaf').querySelectorAll('.note').forEach(n=>{ if(n!==note) n.classList.add('dim'); });
  return true;
}
document.addEventListener('click',e=>{
  const a=e.target.closest('a.nref, a.num, .toc a');
  if(!a){ if(!e.target.closest('.note')) clearAll(); return; }
  e.preventDefault();
  const num=a.getAttribute('href').replace('#n-','').replace('#r-','');
  const on=mark(num);
  // من الفهرس فقط ننتقل إلى الصفحة؛ أما في الصفحة نفسها فلا انتقال، يتغير شكل الحاشية في مكانها
  if(on && a.closest('.toc')) document.getElementById('n-'+num).scrollIntoView({behavior:'smooth',block:'center'});
  // على الشاشة الضيقة الحواشي تحت المتن، فننتقل إليها ونعود منها
  else if(on && matchMedia('(max-width:900px)').matches){
    const t=a.classList.contains('num')?document.getElementById('r-'+num):document.getElementById('n-'+num);
    if(t) t.scrollIntoView({behavior:'smooth',block:'center'});
  }
});
layout();
"""


def build(content_path, out_base, doc_id=None, nav=None, pdf=True):
    c = load(content_path) if isinstance(content_path, str) else content_path
    if doc_id is None:
        m = re.search(r"(\d{3}-\d{3})", Path(content_path).name)
        doc_id = m.group(1) if m else "local"
    refs = c.REFS
    leaves = []

    # الغلاف والفهرس
    legend = (
        '<div class="legend">'
        '<div><b>المتن</b>نص الموافقات في الإطار الأوسط، مطابق لطبعتك صفحةً بصفحة.</div>'
        '<div><b>حواشي الطبعة</b>تحت خط المتن، بنص دراز كما هي.</div>'
        '<div><b>حواشي الشرح</b>حول المتن، مرقّمة بدوائر كحلية؛ اضغط الرقم للانتقال ذهاباً وإياباً.</div>'
        '<div><b>المراجع</b>داخل كل حاشية، وروابطها تفتح المصدر: الشاملة أو يوتيوب.</div>'
        '</div>'
    )
    toc = ['<div class="toc">']
    for pg in c.PAGES:
        toc.append(f'<div class="pgh">ص {pg["page"]}</div>')
        nums = re.findall(r"\[\[(.+?)\]\]", " ".join(pg["matn"]))
        for num in nums:
            toc.append(f'<div><a href="#n-{num}"><span class="n">{num}</span>{esc(c.NOTES[num]["t"])}</a></div>')
    toc.append("</div>")
    leaves.append(
        f'<section class="leaf cover"><h1>{esc(c.TITLE)}</h1><div class="sub">{esc(c.SUBTITLE)}</div>'
        f'<p style="text-align:center;font-size:11pt">{esc(c.EDITION)}</p>{legend}'
        f'<h2 class="sec">فهرس الحواشي</h2>{"".join(toc)}</section>'
    )

    for pg in c.PAGES:
        nums = re.findall(r"\[\[(.+?)\]\]", " ".join(pg["matn"]))
        pool = "\n".join(note_html(n, c.NOTES[n], refs) for n in nums)
        fns = "".join(f"<p>{inline(f)}</p>" for f in pg["fns"])
        leaves.append(f"""
<section class="leaf" id="p-{pg['page']}">
  <div class="runhead"><span class="sec">القسم الثاني/ كتاب الأحكام · {esc(pg.get('sub') or (c.SUBTITLE.split('·')[1].strip() if '·' in c.SUBTITLE else ''))}</span><span class="pg">{pg['page']}</span></div>
  <div class="frame">
    <aside class="col right"></aside>
    <div class="book">{matn_html(pg['matn'])}
      {('<div class="bookfn"><span class="cap">حواشي الطبعة (دراز)</span>' + fns + '</div>') if fns else ''}
    </div>
    <aside class="col left"></aside>
  </div>
  <div class="bottom"></div>
  <div class="pool" style="display:none">{pool}</div>
</section>""")

    # المراجع
    items = "".join(
        f'<li><b>{esc(k.split("@")[0])}</b>: {esc(v[0])}{(" — <a href=" + chr(34) + v[1] + chr(34) + ">الرابط</a>") if v[1] else ""}</li>'
        for k, v in refs.items())
    leaves.append(f'<section class="leaf"><h2 class="sec">المراجع</h2><ul class="refs">{items}</ul>'
                  f'<div class="warn">{esc(c.AUDIO_NOTE)}</div></section>')

    doc = f"""<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(c.TITLE)}</title>
<meta name="doc-id" content="{doc_id}">
<style>{CSS}</style></head><body>{bar_html(c.TITLE, nav)}{''.join(leaves)}<script>{PERSONAL_JS}</script><script>{JS}</script></body></html>"""
    out_html = Path(out_base + ".html")
    out_html.write_text(doc, encoding="utf-8")
    if not pdf:
        print(out_html); return
    out_pdf = Path(out_base + ".pdf")
    import tempfile
    profile = tempfile.mkdtemp(prefix="muwafaqat-chrome-")
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    f"--user-data-dir={profile}", "--no-first-run",
                    "--virtual-time-budget=20000", "--run-all-compositor-stages-before-draw",
                    f"--print-to-pdf={out_pdf}", out_html.resolve().as_uri() + "#print"],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(out_html, out_pdf)


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2])
