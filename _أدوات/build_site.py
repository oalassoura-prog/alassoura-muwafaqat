# -*- coding: utf-8 -*-
"""
يبني الموقع المستقل (GitHub Pages من جذر المستودع) في المجلد الأعلى من «_أدوات»:
  index.html            الصفحة الرئيسية وفهرس الأجزاء
  p097-101.html ...     أجزاء «كتاب الحواشي» مع شريط تنقّل وملاحظات وتظليل
  pdf/p097-101.pdf ...  نسخ الطباعة
الاستعمال:  python3 build_site.py
لا يُنشر مجلد «مراجع» (نصوص كتب حديثة محمية وتفريغات دروس)، ولا يُرفع إلى المستودع.
"""
import html
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "_المصادر"
OUT_PDF_LOCAL = HERE.parent             # ملفات PDF المبنية بـ build_book.py (إن وُجدت) تُنسخ إلى الموقع
SITE = HERE.parent                      # جذر المستودع: يُنشر على GitHub Pages من الفرع main

sys.path.insert(0, str(HERE))
import build_book as bb  # noqa: E402

AR = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")


def ar(s):
    return str(s).translate(AR)


def merged(parts, ids):
    """يدمج الأجزاء في كتاب واحد متصل، ويعيد ترقيم الحواشي ترقيماً واحداً متسلسلاً."""
    from types import SimpleNamespace
    pages, notes, refs, audio = [], {}, {}, []
    n = 0
    for p, did in zip(parts, ids):
        c = bb.load(str(p))
        sub = c.SUBTITLE.split("·", 1)[-1].strip()
        for pg in c.PAGES:
            matn = []
            for para in pg["matn"]:
                def rn(m):
                    nonlocal n
                    old = m.group(1)
                    n += 1
                    new = ar(n)
                    note = dict(c.NOTES[old])
                    note["r"] = [(f"{k}@{did}", com) for k, com in (note.get("r") or [])]
                    notes[new] = note
                    return f"[[{new}]]"
                matn.append(re.sub(r"\[\[(.+?)\]\]", rn, para))
            pages.append(dict(pg, matn=matn, sub=sub))
        for k, v in c.REFS.items():
            refs[f"{k}@{did}"] = v
        a, b = did.split("-")
        audio.append(f"ص {ar(int(a))}–{ar(int(b))}: " + c.AUDIO_NOTE)
    first, last = ids[0].split("-")[0], ids[-1].split("-")[1]
    return SimpleNamespace(
        TITLE=f"الموافقات · الصفحات {ar(int(first))}–{ar(int(last))}",
        SUBTITLE="كتاب الأحكام · من مرتبة العفو إلى أسباب خطاب الوضع",
        EDITION="المتن مطابق لطبعة دار الكتب العلمية، بيروت، ١٤٢٥هـ/٢٠٠٤م، بتعليق عبد الله دراز، صفحةً بصفحة. اضغط «المزيد» تحت كل حاشية لتفتح التفصيل واللغة والأمثلة والمراجع.",
        REFS=refs, PAGES=pages, NOTES=notes, AUDIO_NOTE=" ".join(audio)), len(notes)


def main():
    SITE.mkdir(exist_ok=True)
    (SITE / "pdf").mkdir(exist_ok=True)
    for old in SITE.glob("p*-*.html"):
        old.unlink()
    parts = sorted(SRC.glob("ص*.py"))
    ids = [re.search(r"(\d{3}-\d{3})", p.name).group(1) for p in parts]
    book, nnotes = merged(parts, ids)
    bb.build(book, str(SITE / "book"), doc_id="book", nav={"home": "index.html"}, pdf=False)
    pdfs, jumps = [], []
    for did in ids:
        local_pdf = OUT_PDF_LOCAL / f"الموافقات - حواشي ص {did}.pdf"
        a, b = did.split("-")
        if local_pdf.exists():
            shutil.copy(local_pdf, SITE / "pdf" / f"p{did}.pdf")
        if (SITE / "pdf" / f"p{did}.pdf").exists():
            pdfs.append(f'<a href="pdf/p{did}.pdf">ص {ar(int(a))}–{ar(int(b))} <bdi>PDF</bdi></a>')
    for pg in book.PAGES:
        jumps.append(f'<a href="book.html#p-{pg["page"]}">{pg["page"]}</a>')
    cards = [f'<a class="card start" href="book.html"><span class="rng">ابدأ القراءة</span>'
             f'<span class="sub">الصفحات {ar(int(ids[0][:3]))}–{ar(int(ids[-1][-3:]))} — {ar(nnotes)} حاشية في صفحة واحدة متصلة</span></a>']
    index = f"""<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>الموافقات · كتاب الحواشي</title>
<meta name="description" content="قراءة في موافقات الشاطبي: المتن مطابق لطبعة دراز، وحواشي شرح ولغة وأمثلة وتخريج.">
<style>
@import url('https://fonts.googleapis.com/css2?family=Amiri:wght@400;700&family=Noto+Naskh+Arabic:wght@400;700&family=Reem+Kufi:wght@500;700&display=swap');
:root{{--navy:#1a3a5c;--gold:#d4a574;--cream:#f5efe6;--coral:#c97064;--ink:#1f1f1f;--muted:#6b6257;--paper:#fffdf8}}
*{{box-sizing:border-box}} html,body{{margin:0;background:#e9e3d8;color:var(--ink)}}
body{{font-family:'Noto Naskh Arabic',serif;direction:rtl;line-height:1.9}}
.wrap{{max-width:980px;margin:0 auto;padding:28px 16px 60px}}
header{{background:var(--paper);border:1px solid #d9ccb6;outline:3px double var(--gold);outline-offset:4px;padding:34px 24px;text-align:center;margin-bottom:30px}}
h1{{font-family:'Reem Kufi',sans-serif;color:var(--navy);font-size:40px;margin:0 0 6px}}
.lead{{font-family:'Amiri',serif;font-size:20px;color:#3a3a3a;margin:0}}
.ed{{font-size:14px;color:var(--muted);margin-top:10px}}
h2{{font-family:'Reem Kufi',sans-serif;color:var(--navy);border-bottom:1.5px solid var(--gold);padding-bottom:6px;margin-top:34px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:14px}}
.card{{display:flex;flex-direction:column;gap:4px;background:var(--paper);border:1px solid #d9ccb6;border-right:4px solid var(--gold);border-radius:8px;
  padding:14px 16px;text-decoration:none;color:inherit;transition:transform .15s,box-shadow .15s}}
.card:hover{{transform:translateY(-2px);box-shadow:0 6px 18px rgba(26,58,92,.15);border-right-color:var(--coral)}}
.rng{{font-family:'Reem Kufi',sans-serif;color:var(--navy);font-size:22px;font-weight:700}}
.sub{{font-size:14px;color:#3d3d3d}} .cnt{{font-size:13px;color:var(--coral)}}
.grid.one{{grid-template-columns:1fr}} .start .rng{{font-size:28px}} .jumps{{display:flex;flex-wrap:wrap;gap:8px}} .jumps a{{background:var(--paper);border:1px solid #d9ccb6;border-radius:6px;padding:4px 12px;text-decoration:none;color:var(--navy);font-family:"Reem Kufi",sans-serif}} .jumps a:hover{{border-color:var(--coral)}}
.how{{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:12px}}
.how div{{background:#fff;border:1px solid #e1d6c3;border-radius:8px;padding:12px 14px;font-size:15px}}
.how b{{display:block;font-family:'Reem Kufi',sans-serif;color:var(--navy)}}
footer{{margin-top:40px;font-size:13px;color:var(--muted);border-top:1px solid #d9ccb6;padding-top:12px}}
@media (max-width:600px){{h1{{font-size:28px}} .lead{{font-size:17px}}}}
</style></head><body><div class="wrap">
<header><h1>الموافقات · كتاب الحواشي</h1>
<p class="lead">قراءةٌ في «الموافقات» للشاطبي، صفحةً بصفحة، والشرح يحيط بالمتن</p>
<p class="ed">المتن مطابق لطبعة دار الكتب العلمية، بيروت، ١٤٢٥هـ/٢٠٠٤م، بتعليق عبد الله دراز</p></header>
<div class="grid one">{"".join(cards)}</div><h2>انتقل إلى صفحة</h2><div class="jumps">{"".join(jumps)}</div><h2>نسخ الطباعة</h2><div class="jumps pdfs">{"".join(pdfs)}</div>
<h2>كيف تقرأ</h2><div class="how">
<div><b>الدائرة الكحلية</b>اضغطها في المتن تبرز حاشيتها في مكانها، واضغطها ثانية تلغي الإبراز.</div>
<div><b>المزيد / أقل</b>تحت كل حاشية خلاصة قصيرة، والتفصيل واللغة والأمثلة والمراجع تُفتح بزر «المزيد».</div>
<div><b>ملاحظتي</b>تحت كل حاشية سطر تكتب فيه ملاحظتك، ويُحفظ تلقائياً.</div>
<div><b>التظليل</b>حدّد كلمات في المتن أو الحواشي واختر لوناً. اضغط على التظليل لإزالته.</div>
<div><b>تصدير واستيراد</b>ملاحظاتك محفوظة في هذا المتصفح وحده. «تصدير ملاحظاتي» ينزّلها ملفاً، و«استيراد» ينقلها إلى جهاز آخر.</div>
<div><b>الطباعة</b>لكل خمس صفحات نسخة PDF مفتوحة الحواشي كلها، في قسم «نسخ الطباعة» أعلاه.</div>
</div>
<footer>المتن ونص الشاطبي وحواشي دراز من الطبعة المذكورة. الشرح والحواشي عمل شخصي للدراسة، وما نُقل فيها عن الكتب الحديثة (تحقيق مشهور آل سلمان، شرح السريري) ملخّص بتصرّف مع الإحالة إلى موضعه.</footer>
</div></body></html>"""
    (SITE / "index.html").write_text(index, encoding="utf-8")
    (SITE / ".nojekyll").write_text("", encoding="utf-8")
    print("site:", SITE, "book.html", nnotes, "notes")


if __name__ == "__main__":
    main()
