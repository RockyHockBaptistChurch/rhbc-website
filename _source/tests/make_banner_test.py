import sys
src,dst=sys.argv[1],sys.argv[2]
s=open(src,encoding='utf-8').read()
bar='''<div id="testBanner" style="background:#D4A017;color:#1d1b1f;font:14px/1.45 system-ui,sans-serif;padding:10px 14px;text-align:center"><b>TEST SITE · Special Service Banner</b> · Saving here updates the real site, so please don’t press Save Changes.
<div style="display:flex;flex-wrap:wrap;gap:8px 14px;justify-content:center;align-items:center;margin-top:8px">
<label style="display:inline-flex;gap:6px;align-items:center">Preview Time <select id="tbWhen" style="font:inherit;padding:4px 6px;border-radius:5px;border:1px solid #8a6a0a">
<option value="">Right Now (Real Time)</option>
<option value="2026-12-16T17:00" selected>Wed, Dec 16 · 5:00 PM (Before)</option>
<option value="2026-12-16T19:30">Wed, Dec 16 · 7:30 PM (Happening Now)</option>
<option value="2026-12-20T15:00">Sun, Dec 20 · 3:00 PM (Before)</option>
<option value="2026-12-20T18:30">Sun, Dec 20 · 6:30 PM (Happening Now)</option>
</select></label>
<label style="display:inline-flex;gap:6px;align-items:center">Wording <select id="tbWord" style="font:inherit;padding:4px 6px;border-radius:5px;border:1px solid #8a6a0a">
<option value="all">A · Replaces all regular Wednesday evening activities</option>
<option value="services">B · In place of Wednesday evening services</option>
<option value="time">C · Replaces 6:45 PM Wednesday evening services</option>
<option value="list">D · Lists each activity (today)</option>
</select></label>
<label style="display:inline-flex;gap:6px;align-items:center"><input type="checkbox" id="tbLive"> Pretend the Sanctuary Choir Program Is Live Streamed</label>
</div></div><style>@media print{#testBanner{display:none!important}}</style>
'''
i=s.index('<header class="top">');s=s[:i]+bar+s[i:]
js='''<script>
(function(){var w=document.getElementById("tbWhen"),c=document.getElementById("tbWord"),lv=document.getElementById("tbLive");
function apply(){var T=window.__spbTest;var e=(T.events()||[]).find(function(x){return x.date==="2026-12-20"&&/Sanctuary Choir Program/.test(x.title)});
 T.set({now:w.value||null,word:c.value,live:{id:e?e.id:"",on:lv.checked}});}
w.onchange=c.onchange=lv.onchange=apply;
var t=setInterval(function(){if(window.__spbTest&&(window.__spbTest.events()||[]).length>5){clearInterval(t);apply()}},200);})();
</script>
'''
i=s.rindex('</body>');s=s[:i]+js+s[i:]
open(dst,'w',encoding='utf-8').write(s)
