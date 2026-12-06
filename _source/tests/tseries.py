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
      i=vals.index('Pastor Trey Rogers');after=[o[0] for o in opts[i+1:i+5]]
      chk(all(a.startswith('series:') for a in after),f'Trey Rogers followed by his 4 series {after}')
      i=vals.index('Dr. Rusty Womack');after=[o[0] for o in opts[i+1:i+4]]
      chk(all(a.startswith('series:') for a in after),f'Rusty Womack followed by his 3 series {after}')
      chk(vals.index('series:Jonah')<vals.index('series:Nehemiah'),'newest series first under a speaker')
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
      # a title that starts with the series name gets "See the Whole Series"
      await pg.select_option('#svcBy','series:Nehemiah');await pg.wait_for_timeout(200)
      await pg.click('#svcList .svc-hit[aria-label*="May 24"]');await pg.wait_for_timeout(400)
      chk(await pg.evaluate('(document.querySelector("#lpSermon .ser-link")||{}).textContent==="See the Whole Series"'),'See the Whole Series when the title is the series name')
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
      chk(not r['back'] and r['head']=='MOST RECENT SERVICE' and 'autoplay=1' in r['auto'] and r['cur'] and r['ser']=='series:Heaven or Hell?',f'Next onto the newest part: no Back button, still plays {r}')
      await pg.click('#svcCount button');await pg.wait_for_timeout(200)
      # 2. Current Series box
      r=await pg.evaluate('({h:document.getElementById("svcNow").hidden,t:document.getElementById("svcNow").textContent})')
      chk(not r['h'] and 'Heaven or Hell' in r['t'] and 'Current Series' in r['t'],f'current series box {r}')
      await pg.evaluate('document.getElementById("svcHead").scrollIntoView()');await pg.wait_for_timeout(200)
      await pg.screenshot(path=f'{SHOTS}/series_{tag}_now.png')
      await pg.click('#svcNow .btn.ghost');await pg.wait_for_timeout(400)
      chk(await pg.evaluate('document.getElementById("svcBy").value==="series:Heaven or Hell?"&&document.getElementById("svcNow").hidden'),'See All Parts lists the series and hides the box')
      await pg.click('#svcCount button');await pg.wait_for_timeout(200)
      await pg.click('#svcNow .btn:not(.ghost)');await pg.wait_for_timeout(500)
      chk(await pg.evaluate('document.querySelector("#lpHead b").textContent==="EARLIER SERVICE"&&document.getElementById("svcBy").value.startsWith("series:")'),'Watch From the Beginning plays part 1')
      await pg.click('#svcCount button');await pg.wait_for_timeout(200)
      # 3. By Series view
      await pg.click('#svcViewSer');await pg.wait_for_timeout(300)
      r=await pg.evaluate('({n:document.querySelectorAll("#svcSers .ser-card").length,list:document.getElementById("svcList").hidden,first:(document.querySelector("#svcSers .ser-card")||{}).textContent})')
      chk(r['n']==7 and r['list'],f'By Series shows 7 cards {r}')
      await pg.evaluate('document.getElementById("svcHead").scrollIntoView()');await pg.wait_for_timeout(200)
      await pg.screenshot(path=f'{SHOTS}/series_{tag}_cards.png')
      await pg.click('#svcSers .ser-card:nth-child(2)');await pg.wait_for_timeout(400)
      chk(await pg.evaluate('!document.getElementById("svcList").hidden&&document.getElementById("svcBy").value==="series:Jonah"'),'a card opens its series in the list')
      await pg.click('#svcCount button');await pg.wait_for_timeout(200)
      # 4. Search
      await pg.click('#srchBtn');await pg.fill('#srchQ','jonah');await pg.wait_for_timeout(300)
      heads=await pg.evaluate('[...document.querySelectorAll("#srchBody .srch-grp h3")].map(h=>h.firstChild.nodeValue)')
      chk('Sermon Series' in heads and heads.index('Sermon Series')<heads.index('Worship Services'),f'search shows Sermon Series {heads}')
      await pg.screenshot(path=f'{SHOTS}/series_{tag}_search.png')
      await pg.evaluate('[...document.querySelectorAll(".srch-grp")].find(g=>g.querySelector("h3").firstChild.nodeValue==="Sermon Series").querySelector(".srch-res").click()');await pg.wait_for_timeout(600)
      chk(await pg.evaluate('location.hash==="#worship"&&document.getElementById("svcBy").value==="series:Jonah"'),'search result opens the series')
      chk(await pg.evaluate('document.documentElement.scrollWidth<=innerWidth'),f'{tag} no sideways scroll')
      chk(not errs,f'{tag} no page errors {errs}')
      await c.close()
    await b.close();print('FAILED',bad) if bad else print('ALL OK')
asyncio.run(main())
