"""Make the Rooms & Resources test page: python3 tests/make_rooms_test.py out/index.html out/rooms-test.html
Live calendar data plus made-up bookings, a Staff / Visitor switch, and saving turned off (nothing leaves the browser)."""
import sys
s=open(sys.argv[1],encoding='utf-8').read()
def rep(a,b):
    global s
    assert s.count(a)==1,(s.count(a),a[:80]); s=s.replace(a,b)
rep('  if(CF){\n    const st=new URLSearchParams','''  { /* TEST PAGE: no sign-in, no saving */
    const K="rhbc-rooms-test2",V=K+"-view";let d=null;try{d=JSON.parse(sessionStorage.getItem(K))}catch(e){}
    if(!d){d=await load();if(d){
      const next=(dow,wk)=>{const x=new Date();x.setHours(12,0,0,0);x.setDate(x.getDate()+((dow-x.getDay()+7)%7||7)+7*(wk||0));return x.getFullYear()+"-"+String(x.getMonth()+1).padStart(2,"0")+"-"+String(x.getDate()).padStart(2,"0")};
      const r=(i,title,date,start,end,rooms,desc)=>({id:"smp-r"+i,title,date,start,end,rooms,desc:desc||""}),e=(i,title,date,start,end,loc,rooms)=>({id:"smp-e"+i,title,date,start,end,loc,rooms,desc:"",url:"",cats:["fellowship"],auds:["adults"],cat:"fellowship"});
      d.reserved=[r(1,"Sample Family Reunion",next(6),"11:00","15:00",["sfr"],"Sample note, seen only by staff."),r(2,"Sample Wedding",next(6),"14:00","17:00",["sanctuary"]),r(3,"Sample Birthday Party",next(5),"17:00","20:00",["gym"]),r(4,"Sample Funeral Visitation",next(4),"17:00","19:00",["mpb"]),r(5,"Sample Youth Trip",next(6),"09:00","16:00",["bus15"]),r(6,"Sample Hospital Visits",next(2),"13:00","15:00",["van12"]),r(7,"Sample Family Reunion",next(6,1),"10:00","14:00",["mpb"])];
      const g=d.events.find(x=>/Elizabethan Gardens/.test(x.loc||""));if(g){g.rooms=["bus15"];g.place=g.loc}
      d.events.push(e(1,"Pickleball (Sample)",next(1),"09:00","11:00","Gym",["gym"]),e(2,"Pickleball (Sample)",next(4),"09:00","11:00","Gym",["gym"]),e(3,"Senior Adult Trip (Sample)",next(2),"09:00","12:00","Elizabethan Gardens, Manteo, NC",["bus15"]));}}
    let staff=true;try{staff=localStorage.getItem(V)!=="visitor"}catch(e){}
    GH.mode="cf";GH.ok=staff;GH.notice="";GH.commit=async()=>{};
    const flip=()=>{try{const s=window.__rhbcState&&window.__rhbcState();if(s)sessionStorage.setItem(K,JSON.stringify(s));localStorage.setItem(V,staff?"visitor":"staff")}catch(e){}location.reload()};
    GH.signIn=GH.signOut=flip;
    const a=document.getElementById("rtStaff"),b=document.getElementById("rtVis");a.setAttribute("aria-pressed",staff);b.setAttribute("aria-pressed",!staff);a.onclick=()=>{if(!staff)flip()};b.onclick=()=>{if(staff)flip()};
    document.getElementById("rtReset").onclick=()=>{try{sessionStorage.removeItem(K);localStorage.removeItem(V)}catch(e){}location.reload()};
    if(!location.hash)history.replaceState(null,"","#rooms");
    if(d)d.events.forEach(x=>{if(x.id==="smp-e3"&&!x.place)x.place=x.loc});
    return start(d);
  }
  if(CF){
    const st=new URLSearchParams''')
rep('renderAll();show();\n','window.__rhbcState=()=>state;\nrenderAll();show();\n')
rep('  if(!GH.ok||!dirty||saving)return;\n','  toast("This is the test page, so nothing is saved to the website.");return;\n')
rep('<header class="top','''<div id="testBanner" style="background:#D4A017;color:#1d1b1f;font:14px/1.45 system-ui,sans-serif;padding:10px 14px;text-align:center"><b>TEST SITE · Rooms &amp; Resources</b> · Sample bookings are made up. Saving is turned off.
<span style="display:flex;flex-wrap:wrap;gap:8px;justify-content:center;margin-top:8px"><button id="rtStaff" type="button">View as Staff</button><button id="rtVis" type="button">View as Visitor</button><button id="rtReset" type="button">Start Over</button></span></div>
<style>@media print{#testBanner{display:none!important}}#testBanner button{font:600 14px system-ui,sans-serif;padding:8px 14px;border-radius:6px;border:1px solid #1d1b1f;background:transparent;color:#1d1b1f;cursor:pointer}#testBanner button[aria-pressed="true"]{background:#1d1b1f;color:#fff}</style>
<header class="top''')
open(sys.argv[2],'w',encoding='utf-8').write(s)
