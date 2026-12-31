"""Make the Ministry Wording test page (from _source):
python3 tests/make_ministry_test.py out/index.html ../index.html out/ministry-test.html
First file: the build with the suggested wording. Second: the live index.html (Today's Site).
A Show dropdown switches Suggested / As the Team Wrote It / Today's Site. Sign-in and saving are turned off."""
import sys, re, json
s=open(sys.argv[1],encoding='utf-8').read(); live=open(sys.argv[2],encoding='utf-8').read()
def rep(a,b):
    global s
    assert s.count(a)==1,(s.count(a),a[:80]); s=s.replace(a,b)
R=['creative','kids-ga','childrens-choirs']
def view(t,r):
    m=re.findall(r'<div class="view" data-route="'+r+r'"[^>]*>\n(.*?)\n</div>\n',t,re.S); assert len(m)==1,r; return m[0]
today={r:view(live,r) for r in R}
def sub(h1,eyebrow,body): return ('  <section class="phero"><div class="wrap"><p class="eyebrow">'+eyebrow+'</p><h1>'+h1+'</h1></div></section>\n  <div class="wrap pbody"><div class="prose">\n'+body+'\n  </div><aside class="side"></aside></div>')
ga=view(s,'kids-ga'); facts=re.search(r'    <div class="facts">.*?\n    </div>\n',ga,re.S).group(0); rest=ga[ga.index('    <blockquote>'):ga.rindex('\n  </div><aside')]
submitted={
'creative':sub('Creative Ministries','Our ministries','<p>The Creative Ministry Team works behind the scenes to bring meaningful and engaging worship experiences to life. Through creativity, planning, and teamwork, we assist with Christmas Eve services, the Live Nativity, Christmas decorating throughout the church, Easter dramas, and other special events. Our goal is to use our God-given talents to create welcoming and impactful experiences that share the love of Christ and glorify God.</p>'),
'kids-ga':sub('Girls in Action','Foundations Kids',facts+'<p>Girls in Action is a missions-focused ministry that helps girls grow in their faith while learning about missionaries and their work around the world. Through hands-on mission projects, girls have opportunities to serve others in our local community by visiting shut-ins and widows, delivering goody bags, Christmas caroling, making flower arrangements, and participating in other outreach activities. Our goal is to encourage girls to develop a heart for missions, serve others, and share the love of Jesus through their words and actions.</p>\n'+rest),
'childrens-choirs':sub('Children’s Choir','Music','<p>The Children’s Choir provides an opportunity for children to worship God through music while developing their singing skills and sharing their faith. The choir meets on Sunday evenings during October and November to prepare for the annual Christmas program.</p>')}
notes={
'creative':['Creative Ministries Team',['Do you still offer puppets, signing, interpretive movement, blacklight, or the community dinner theater? Today’s page lists them. Your new wording doesn’t, so they were left off.','Is “Creative Ministries” the right name? Today’s site says “Creative Ministry.”','Is the team open to new people? The page invites them to call the church office.']],
'kids-ga':['Girls in Action Team',['Is this list of mission projects complete?','“Shut-ins” now reads “homebound neighbors.” Does that sound right to you?','Are the day, time, grades, and place in the boxes still correct?']],
'childrens-choirs':['Children’s Choir Team',['Are the names Angel Chorus and Live Wires still used? Today’s page lists them. Your new wording doesn’t, so they were left off.','What ages or grades may join, and what time and where does the choir meet?','You wrote “Christmas program.” Is “Children’s Christmas Musical,” the name on the church calendar, all right?']]}
J=lambda o:json.dumps(o,ensure_ascii=False).replace('</','<\\/')
bar='''<div id="testBanner"><b>TEST SITE · Ministry Wording</b> · Not live yet. Nothing here changes the real website.
<div class="tbr"><a href="#creative">Creative Ministries</a><a href="#kids-ga">Girls in Action</a><a href="#childrens-choirs">Children’s Choir</a></div>
<div class="tbr"><label>Show <select id="mwSel"><option value="new">Suggested Wording</option><option value="team">As the Team Wrote It</option><option value="today">Today’s Site</option></select></label></div></div>
<style>#testBanner{background:#D4A017;color:#1d1b1f;font:14px/1.45 system-ui,sans-serif;padding:10px 14px;text-align:center}#testBanner .tbr{display:flex;flex-wrap:wrap;gap:8px;justify-content:center;margin-top:8px}#testBanner a{color:#1d1b1f;border:1px solid #1d1b1f;border-radius:6px;padding:6px 11px;font-weight:600;text-decoration:none}#testBanner a[aria-current]{background:#1d1b1f;color:#fff}#testBanner select{font:inherit;padding:6px 8px;border-radius:6px;border:1px solid #1d1b1f;background:#fff;color:#1d1b1f}
.mw-note{border:2px dashed #D4A017;border-radius:10px;padding:14px 18px;margin-top:14px;display:grid;gap:8px;font-size:.95rem}.mw-note ol{margin:0;padding-left:22px;display:grid;gap:6px}@media print{#testBanner{display:none!important}}</style>
'''
rep('<header class="top','\n'+bar+'<header class="top')
# swap wording before the site starts, so menus, verses and times all work normally
js='''<script>
(function(){var V={today:'''+J(today)+''',team:'''+J(submitted)+'''},N='''+J(notes)+''',K="rhbc-mw",sel=document.getElementById("mwSel"),v="new";
try{v=sessionStorage.getItem(K)||"new"}catch(e){}if(v!=="team"&&v!=="today")v="new";sel.value=v;
window.__mw={creative:v==="today"?"Creative Ministry":"Creative Ministries",choir:v==="today"?"Children’s Choirs":"Children’s Choir"};
var q=function(x){return document.querySelector(x)},pg=function(r){return q('.view[data-route="'+r+'"]')};
if(V[v])Object.keys(V[v]).forEach(function(r){pg(r).innerHTML=V[v][r]});
if(v==="today"){document.querySelectorAll('header a[href="#creative"]').forEach(function(a){a.textContent=__mw.creative});document.querySelectorAll('header a[href="#childrens-choirs"]').forEach(function(a){a.textContent=__mw.choir});
 pg("creative").dataset.title=__mw.creative;pg("childrens-choirs").dataset.title=__mw.choir;
 q('.card[href="#creative"]').innerHTML="<b>Creative Ministry</b><span>Worship through drama and the arts.</span>";q('.card[href="#childrens-choirs"]').innerHTML="<b>Children’s Choirs</b><span>Angel Chorus and Live Wires</span>";
 document.querySelectorAll(".min-sub").forEach(function(m){m.textContent=m.textContent.replace("Children’s Choir","Children’s Choirs")})}
if(v==="new")window.addEventListener("rhbc-loaded",function(){Object.keys(N).forEach(function(r){var d=document.createElement("div");d.className="mw-note";d.innerHTML="<b>For the "+N[r][0]+": Please Confirm</b><ol>"+N[r][1].map(function(t){return "<li>"+t+"</li>"}).join("")+"</ol><span>This box is only on the test site.</span>";pg(r).querySelector(".prose").append(d)})});
sel.onchange=function(){try{sessionStorage.setItem(K,sel.value)}catch(e){}location.reload()};
var mark=function(){document.querySelectorAll("#testBanner a").forEach(function(a){a.getAttribute("href")===location.hash?a.setAttribute("aria-current","page"):a.removeAttribute("aria-current")})};
if(!location.hash)history.replaceState(null,"","#creative");mark();window.addEventListener("hashchange",mark)})();
</script>
'''
i=s.index('window.__rhbcMain=function(){'); i=s.rindex('<script',0,i); s=s[:i]+js+s[i:]
rep('["creative","Creative Ministries"]','["creative",window.__mw.creative]')
rep('["childrens-choirs","Children’s Choir"]','["childrens-choirs",window.__mw.choir]')
# no sign-in, no saving
rep('  if(CF){\n    const st=new URLSearchParams','  {GH.ok=false;GH.commit=async()=>{};GH.signIn=()=>alert("This is the test site, so staff sign-in is turned off.");return start(await load())}\n  if(CF){\n    const st=new URLSearchParams')
open(sys.argv[3],'w',encoding='utf-8').write(s)
