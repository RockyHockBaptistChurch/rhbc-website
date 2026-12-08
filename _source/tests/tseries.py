# Sermon series browsing on Worship Services: series under each speaker in the Speaker & Series dropdown,
# tappable series names (list and above the video), Part numbers, oldest-first series lists. Desktop, phone, phone dark.
# Needs data/services.json in out/data (the build doesn't copy it).
import asyncio,os,sys
from playwright.async_api import async_playwright
SITE=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'out','')
SHOTS=os.path.join(os.path.dirname(os.path.abspath(__file__)),'shots')
PAGE=sys.argv[1] if len(sys.argv)>1 else 'index.html'
async def main():
  os.makedirs(SHOTS,exist_ok=True)
  async with async_playwright() as p:
    b=await p.chromium.launch();bad=0
    async def h(route):
      u=route.request.url
      if u.startswith('http://rhbc.test/'):
        rel=u[17:].split('?')[0].split('#')[0] or PAGE;fp=SITE+rel
        if os.path.isfile(fp):return await route.fulfill(path=fp)
        return await route.fulfill(status=404,body='nf')
      return await route.abort()
    def chk(ok,msg):
      nonlocal bad;bad+=not ok;print('OK ' if ok else 'BAD',msg)
    for vp,dark,tag in [((1280,900),False,'desk'),((390,844),False,'phone'),((390,844),True,'phone_dark')]:
      c=await b.new_context(viewport={'width':vp[0],'height':vp[1]},color_scheme='dark' if dark else 'light');await c.route('**/*',h);pg=await c.new_page()
      errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.goto('http://rhbc.test/'+('' if PAGE=='index.html' else PAGE)+'#worship');await pg.wait_for_timeout(1500)
      opts=await pg.evaluate('[...document.querySelectorAll("#svcBy option")].map(o=>[o.value,o.textContent])')
      vals=[o[0] for o in opts]
      chk(opts[0][1]=='All Speakers & Series','first choice is All Speakers & Series')
      ser=[o for o in opts if o[0].startswith('series:')]
      chk(len(ser)==7,f'7 series in the dropdown: {[o[1].strip() for o in ser]}')
      groups=await pg.evaluate('[...document.querySelectorAll("#svcBy optgroup")].map(g=>[g.label,[...g.children].map(o=>o.textContent)])')
      gd=dict(groups)
      chk(list(gd)==['Pastor Trey Rogers','Dr. Rusty Womack'] and gd['Pastor Trey Rogers'][0].startswith('All Sermons by Pastor Trey Rogers (') and len(gd['Pastor Trey Rogers'])==5 and len(gd['Dr. Rusty Womack'])==4 and all(x.startswith('Series: ') for x in gd['Pastor Trey Rogers'][1:]),f'speaker headings {groups}')
      chk(await pg.evaluate('[...document.querySelectorAll("#svcBy > option")].every(o=>!o.value.startsWith("series:"))'),'every series sits under its speaker heading')
      chk(vals.index('series:Jonah')<vals.index('series:Nehemiah'),'newest series first under a speaker')
      # both dropdowns list the most recent first, choirs included
      import json as _j
      people=[o[0] for o in opts[1:] if not o[0].startswith('series:')]
      days=await pg.evaluate('[...document.querySelectorAll("#svcDay option")].slice(1).map(o=>o.value)')
      chk(people[:3]==["Children's Choir",'Pastor Trey Rogers','Rev. Keith Nuckolls'] and days[:2]==["Children's Choir Christmas Musical",'Advent'],f'most recent first: {people[:5]} | {days[:4]}')
      # the list shows tappable series names with parts
      r=await pg.evaluate('[...document.querySelectorAll("#svcList .ser")].map(s=>s.textContent)')
      chk(any('Part' in x for x in r),f'list shows series parts {r[:3]}')
      await pg.screenshot(path=f'{SHOTS}/series_{tag}_list.png',full_page=False)
      await pg.evaluate('document.getElementById("svcHead").scrollIntoView()');await pg.wait_for_timeout(200)
      await pg.screenshot(path=f'{SHOTS}/series_{tag}_listview.png')
      # choose a series in the dropdown
      await pg.select_option('#svcBy','series:Jonah');await pg.wait_for_timeout(300)
      r=await pg.evaluate('({cnt:document.getElementById("svcCount").textContent,n:document.querySelectorAll("#svcList li").length,parts:[...document.querySelectorAll("#svcList .ser-part")].map(x=>+x.textContent.replace(/\\D/g,"")),more:document.getElementById("svcMore").hidden})')
      chk('Jonah' in r['cnt'] and 'oldest first' in r['cnt'],f'count line {r["cnt"]}')
      chk(r['parts']==sorted(r['parts']) and r['parts'][0]==1 and r['n']>=12 and r['more'],f'Jonah oldest first, all shown, parts {r["parts"]}')
      await pg.evaluate('document.getElementById("svcHead").scrollIntoView()');await pg.wait_for_timeout(200)
      await pg.screenshot(path=f'{SHOTS}/series_{tag}_jonah.png')
      # play part 3; the series stays listed and the box above the video links to the series
      await pg.click('#svcList li:nth-child(3) .svc-hit');await pg.wait_for_timeout(700)
      r=await pg.evaluate('({v:document.getElementById("svcBy").value,cur:!!document.querySelector("#svcList li:nth-child(3) [aria-current]"),lp:(document.querySelector("#lpSermon .series")||{}).textContent||""})')
      chk(r['v']=='series:Jonah' and r['cur'] and 'Part 3' in r['lp'],f'playing part 3 keeps the series {r}')
      await pg.evaluate('scrollTo(0,0)');await pg.wait_for_timeout(200)
      await pg.screenshot(path=f'{SHOTS}/series_{tag}_player.png')
      # Show All Services
      await pg.click('#svcCount button');await pg.wait_for_timeout(300)
      chk(await pg.evaluate('document.getElementById("svcBy").value===""&&!document.getElementById("svcMore").hidden'),'Show All Services clears it')
      # tap a series name in the list (not the row): filters, does not play
      before=await pg.evaluate('(document.querySelector("#lpSermon h3")||{}).textContent')
      await pg.click('.lp-note-btn');await pg.wait_for_timeout(300)
      k=await pg.evaluate('document.querySelector("#svcList .ser-link").getAttribute("aria-label")')
      await pg.click('#svcList .ser-link');await pg.wait_for_timeout(600)
      r=await pg.evaluate('({v:document.getElementById("svcBy").value,picked:!document.querySelector("#svcList [aria-current]")?false:document.querySelector("#lpHead b").textContent})')
      r['picked']=r['picked']=='EARLIER SERVICE'
      chk(r['v'].startswith('series:') and not r['picked'],f'tapping {k} filters without playing {r}')
      # series line above the video is tappable
      await pg.click('#svcCount button');await pg.wait_for_timeout(200)
      await pg.select_option('#svcBy','series:You’ve Got Mail');await pg.wait_for_timeout(200)
      await pg.click('#svcList .svc-hit[aria-label*="March 15"]');await pg.wait_for_timeout(400)
      await pg.click('#svcCount button');await pg.wait_for_timeout(200)
      await pg.click('#lpSermon .ser-link');await pg.wait_for_timeout(500)
      r=await pg.evaluate('({v:document.getElementById("svcBy").value,parts:[...document.querySelectorAll("#svcList .ser-part")].map(x=>x.textContent)})')
      chk(r['v']=='series:You’ve Got Mail' and r['parts'][-1].endswith('7'),f'video box link opens the series; missing recording keeps numbering {r}')
      # every Nehemiah sermon shows "Series: Nehemiah · Part N"; parts follow the titles (no May 17 bulletin), and "– Part N" leaves the title
      await pg.select_option('#svcBy','series:Nehemiah');await pg.wait_for_timeout(300)
      r=await pg.evaluate('[...document.querySelectorAll("#svcList li")].map(li=>({t:li.querySelector(".t").textContent,s:(li.querySelector(".ser")||{}).textContent||""}))')
      parts=[int(x['s'].split('Part ')[-1]) if 'Part ' in x['s'] else 0 for x in r]
      chk(all(x['s'].startswith('Series: Nehemiah · Part') for x in r) and parts[:6]==[1,2,4,5,6,7] and not any('– Part' in x['t'] for x in r),f'Nehemiah lines and parts {parts} {[x["t"][:40] for x in r[:4]]}')
      await pg.evaluate('document.getElementById("svcHead").scrollIntoView()');await pg.wait_for_timeout(200)
      await pg.screenshot(path=f'{SHOTS}/series_{tag}_nehemiah.png')
      await pg.click('#svcList .svc-hit[aria-label*="May 24"]');await pg.wait_for_timeout(400)
      r=await pg.evaluate('({h:document.querySelector("#lpSermon h3").textContent,s:document.querySelector("#lpSermon .series").textContent})')
      chk(r['s'].startswith('Series: Nehemiah: Staying') and r['s'].endswith('Part 4') and '– Part' not in r['h'],f'above the video for May 24 {r}')
      await pg.click('#svcCount button');await pg.wait_for_timeout(200)
      # Jonah: part numbers from the titles, which leave the titles
      await pg.select_option('#svcBy','series:Jonah');await pg.wait_for_timeout(300)
      r=await pg.evaluate('[...document.querySelectorAll("#svcList li")].map(li=>li.querySelector(".t").textContent+" | "+li.querySelector(".ser").textContent)')
      # November 8 (Part 11, "The Great Revival of Nineveh – Part 2") has no recording, so the list goes Part 10, Part 12
      ps=[int(x.split('Part ')[-1]) for x in r]
      chk(ps==[1,2,3,4,5,6,7,8,9,10,12,13] and any('Nineveh' in x and x.endswith('Part 10') for x in r) and not any('– Part' in x.split(' | ')[0] for x in r),f'Jonah parts {ps}')
      await pg.click('#svcCount button');await pg.wait_for_timeout(200)
      # keyboard: rows and series links are both reachable
      chk(await pg.evaluate('document.querySelectorAll("#svcList .svc-hit").length>0&&[...document.querySelectorAll("#svcList .ser-link")].every(b=>getComputedStyle(b).zIndex==="2")'),'row buttons and series links both clickable')
      # 1. Next in Series under the video
      await pg.select_option('#svcBy','series:Jonah');await pg.wait_for_timeout(200)
      await pg.click('#svcList li:nth-child(3) .svc-hit');await pg.wait_for_timeout(500)
      r=await pg.evaluate('({h:document.getElementById("lpSerNav").hidden,t:document.getElementById("lpSerNav").textContent})')
      chk(not r['h'] and 'Part 2' in r['t'] and 'Next: Part 4' in r['t'],f'series nav under video {r}')
      await pg.evaluate('scrollTo(0,0)');await pg.screenshot(path=f'{SHOTS}/series_{tag}_nav.png',full_page=True)
      await pg.click('#lpSerNav .nx');await pg.wait_for_timeout(500)
      chk('Part 4' in await pg.evaluate('document.querySelector("#lpSermon .series").textContent'),'Next plays part 4')
      await pg.click('#lpSerNav .pv');await pg.wait_for_timeout(500)
      chk('Part 3' in await pg.evaluate('document.querySelector("#lpSermon .series").textContent'),'Previous plays part 3')
      await pg.click('#svcCount button');await pg.wait_for_timeout(200)
      # Next onto the most recent service shows it as the Most Recent Service (no Back button)
      await pg.select_option('#svcBy','series:Heaven or Hell?');await pg.wait_for_timeout(200)
      await pg.click('#svcList li:nth-child(1) .svc-hit');await pg.wait_for_timeout(500)
      chk(await pg.evaluate('!!document.querySelector(".lp-note-btn")'),'part 1 shows Back to the Most Recent Service')
      await pg.click('#lpSerNav .nx');await pg.wait_for_timeout(600)
      r=await pg.evaluate('({back:!!document.querySelector(".lp-note-btn"),head:document.querySelector("#lpHead b").textContent,auto:(document.querySelector("#lpFrame iframe")||{}).src||"",cur:!!document.querySelector("#svcList li:nth-child(2) [aria-current]"),ser:document.getElementById("svcBy").value})')
      import json as _j
      vids=[x for x in _j.load(open(SITE+'data/services.json'))['videos'] if x.get('id','').isdigit()]
      latest_is_part=vids[0]['date']=='2026-12-06' and int(vids[0]['time'][:2])<15  # is Heaven or Hell? Part 2 the newest recording?
      if latest_is_part:
        chk(not r['back'] and r['head']=='MOST RECENT SERVICE' and 'autoplay=1' in r['auto'] and r['cur'] and r['ser']=='series:Heaven or Hell?',f'Next onto the newest part: no Back button, still plays {r}')
      else:  # a newer recording (the evening musical) came after it, so Part 2 is an earlier service
        chk(r['back'] and r['head']=='EARLIER SERVICE' and 'autoplay=1' in r['auto'] and r['cur'],f'Next onto Part 2, which is no longer the newest recording: Back button shows {r}')
      await pg.click('#svcCount button');await pg.wait_for_timeout(200)
      # 3. By Series view
      await pg.click('#svcViewSer');await pg.wait_for_timeout(300)
      r=await pg.evaluate('({n:document.querySelectorAll("#svcSers .ser-card").length,list:document.getElementById("svcList").hidden,yrs:[...document.querySelectorAll("#svcYearSel option")].map(o=>o.textContent+(o.selected?"*":"")),filt:document.querySelector("#svcWrap .svc-filters:not(.svc-years)").hidden,tag:(document.querySelector("#svcSers .tag")||{}).textContent})')
      chk(r['n']==4 and r['list'] and r['filt'] and r['yrs']==['2026 (4 Series)*','2022 (3 Series)'] and r['tag']=='Current Series',f'By Series: Year dropdown on 2026 {r}')
      chk(await pg.evaluate('!document.getElementById("svcNow")'),'Current Series box removed')
      await pg.evaluate('document.getElementById("svcHead").scrollIntoView()');await pg.wait_for_timeout(200)
      await pg.screenshot(path=f'{SHOTS}/series_{tag}_cards.png')
      await pg.select_option('#svcYearSel','2022');await pg.wait_for_timeout(300)
      r=await pg.evaluate('[...document.querySelectorAll("#svcSers .ser-card b")].map(b=>b.textContent)')
      chk(sorted(r)==sorted(['New Year’s Revelation','The Church','The Gospel']),f'2022 shows its 3 series {r}')
      await pg.screenshot(path=f'{SHOTS}/series_{tag}_2022.png')
      await pg.click('#svcSers .ser-card:nth-child(2)');await pg.wait_for_timeout(400)
      chk(await pg.evaluate('!document.getElementById("svcList").hidden&&["series:The Church","series:The Gospel","series:New Year’s Revelation"].includes(document.getElementById("svcBy").value)'),'a 2022 card opens its series in the list')
      await pg.click('#svcCount button');await pg.wait_for_timeout(200)
      # 4. Search
      await pg.click('#srchBtn');await pg.fill('#srchQ','jonah');await pg.wait_for_timeout(300)
      heads=await pg.evaluate('[...document.querySelectorAll("#srchBody .srch-grp h3")].map(h=>h.firstChild.nodeValue)')
      chk('Sermon Series' in heads and heads.index('Sermon Series')<heads.index('Worship Services'),f'search shows Sermon Series {heads}')
      await pg.screenshot(path=f'{SHOTS}/series_{tag}_search.png')
      await pg.evaluate('[...document.querySelectorAll(".srch-grp")].find(g=>g.querySelector("h3").firstChild.nodeValue==="Sermon Series").querySelector(".srch-res").click()');await pg.wait_for_timeout(600)
      chk(await pg.evaluate('location.hash==="#worship"&&document.getElementById("svcBy").value==="series:Jonah"'),'search result opens the series')
      # evening and weekday recordings get the event and speaker from that week's bulletin
      r=await pg.evaluate('[...document.querySelectorAll("#svcList .svc-hit")].map(b=>b.getAttribute("aria-label")).length')
      await pg.select_option('#svcBy','Rev. Keith Nuckolls');await pg.wait_for_timeout(300)
      r=await pg.evaluate('[...document.querySelectorAll("#svcList li")].map(li=>li.innerText.replace(/\\s+/g," "))')
      chk(len(r)>=5 and sum('REVIVAL' in x.upper() for x in r)>=5,f'revival nights show Revival and Rev. Keith Nuckolls ({len(r)}): {r[:2]}')
      await pg.evaluate('document.getElementById("svcHead").scrollIntoView()');await pg.wait_for_timeout(200)
      await pg.screenshot(path=f'{SHOTS}/series_{tag}_evening.png')
      await pg.select_option('#svcBy',"Children's Choir");await pg.wait_for_timeout(300)
      r=await pg.evaluate('({rows:[...document.querySelectorAll("#svcList li")].map(li=>li.innerText.replace(/\\s+/g," ")),days:[...document.querySelectorAll("#svcDay option")].map(o=>o.textContent)})')
      chk(len(r['rows'])==3 and all("CHILDREN'S CHOIR CHRISTMAS MUSICAL" in x.upper() for x in r['rows']) and any('Christmas in the Chaos' in x for x in r['rows']) and any('Sunday Evening Service' in x for x in r['rows']) and any(d.startswith("Children's Choir Christmas Musical (3)") for d in r['days']),f'choir program: Special Day, group as Speaker, title kept {r["rows"]}')
      await pg.select_option('#svcBy','');await pg.wait_for_timeout(200)
      chk(await pg.evaluate('document.documentElement.scrollWidth<=innerWidth'),f'{tag} no sideways scroll')
      chk(not errs,f'{tag} no page errors {errs}')
      await c.close()
    # a series running across two years is listed in both: give the last 2025 Sunday sermon the Jonah series
    import json
    site=json.load(open(SITE+'data/site.json'));jn=next(x['s']['series'] for x in site['bulletins'] if (x.get('s') or {}).get('series','').startswith('Jonah'))
    last=max((x for x in site['bulletins'] if x['d'][:4]=='2025' and x.get('s')),key=lambda x:x['d']);last['s']['series']=jn
    patched=json.dumps(site).encode()
    c=await b.new_context(viewport={'width':1280,'height':900})
    async def h2(route):
      if '/data/site.json' in route.request.url:return await route.fulfill(body=patched,content_type='application/json')
      return await h(route)
    await c.route('**/*',h2);pg=await c.new_page();await pg.goto('http://rhbc.test/'+('' if PAGE=='index.html' else PAGE)+'#worship');await pg.wait_for_timeout(1500)
    await pg.click('#svcViewSer');await pg.wait_for_timeout(300)
    yrs=await pg.evaluate('[...document.querySelectorAll("#svcYearSel option")].map(o=>o.value)')
    in26=await pg.evaluate('[...document.querySelectorAll("#svcSers .ser-card b")].map(b=>b.textContent)')
    await pg.select_option('#svcYearSel','2025');await pg.wait_for_timeout(300)
    in25=await pg.evaluate('[...document.querySelectorAll("#svcSers .ser-card b")].map(b=>b.textContent)')
    chk(yrs==['2026','2025','2022'] and 'Jonah' in in26 and in25==['Jonah'],f'two-year series in both years: {yrs} 2026={in26} 2025={in25} ({last["d"][:10]})')
    await c.close()
    await b.close();print('FAILED',bad) if bad else print('ALL OK')
asyncio.run(main())
