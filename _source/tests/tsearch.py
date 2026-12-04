# Site search: header button, panel, results in every group, opening results, keyboard, phone and dark mode.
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
    for vp,dark,tag in [((1280,900),False,'desk'),((1024,800),False,'desk1024'),((390,844),True,'phone_dark'),((390,844),False,'phone')]:
      c=await b.new_context(viewport={'width':vp[0],'height':vp[1]},color_scheme='dark' if dark else 'light');await c.route('**/*',h);pg=await c.new_page()
      errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.goto('http://rhbc.test/'+('' if PAGE=='index.html' else PAGE)+'#home');await pg.wait_for_timeout(900)
      # button fits in the header row
      r=await pg.evaluate('(()=>{const b=document.getElementById("srchBtn").getBoundingClientRect(),h=document.querySelector("header.top .wrap").getBoundingClientRect();return{vis:b.width>0,inside:b.right<=h.right+1&&b.top>=h.top-1&&b.bottom<=h.bottom+1,w:document.documentElement.scrollWidth<=innerWidth}})()')
      chk(r['vis'] and r['inside'] and r['w'],f'{tag} button in header, no sideways scroll {r}')
      await pg.screenshot(path=f'{SHOTS}/search_{tag}_header.png',clip={'x':0,'y':0,'width':vp[0],'height':160})
      await pg.click('#srchBtn');await pg.wait_for_timeout(200)
      chk(await pg.evaluate('!document.getElementById("srch").hidden&&document.activeElement.id==="srchQ"'),f'{tag} opens with typing box focused')
      await pg.screenshot(path=f'{SHOTS}/search_{tag}_empty.png')
      for q,grp in [('nursery','Pages'),('deep dive','Calendar & Events'),('luke','Worship Services'),('advent','Bulletins'),('november 2026','Newsletters'),('trey','Our Staff'),('Multi-Purpose','Pages')]:
        await pg.fill('#srchQ',q);await pg.wait_for_timeout(300)
        heads=await pg.evaluate('[...document.querySelectorAll("#srchBody .srch-grp h3")].map(h=>h.firstChild.nodeValue)')
        chk(grp in heads,f'{tag} "{q}" finds {grp}: {heads}')
      await pg.fill('#srchQ','luke');await pg.wait_for_timeout(300);await pg.screenshot(path=f'{SHOTS}/search_{tag}_luke.png')
      await pg.fill('#srchQ','zzqqxx');await pg.wait_for_timeout(300)
      chk(await pg.evaluate('!!document.querySelector("#srchBody .srch-none")'),f'{tag} nothing found message')
      # open a page result: goes to the page and flashes the words
      await pg.fill('#srchQ','nursery');await pg.wait_for_timeout(300)
      await pg.click('#srchBody .srch-grp:first-child .srch-res');await pg.wait_for_timeout(500)
      r=await pg.evaluate('({h:location.hash,closed:document.getElementById("srch").hidden,flash:!!document.querySelector(".srch-flash")})')
      chk(r['closed'] and r['h']!='#home' and r['flash'],f'{tag} page result opens and flashes {r}')
      # event result → calendar
      await pg.click('#srchBtn');await pg.fill('#srchQ','deep dive');await pg.wait_for_timeout(300)
      await pg.evaluate('[...document.querySelectorAll(".srch-grp")].find(g=>g.querySelector("h3").firstChild.nodeValue==="Calendar & Events").querySelector(".srch-res").click()');await pg.wait_for_timeout(600)
      r=await pg.evaluate('({h:location.hash,day:document.getElementById("dayLabel").textContent})')
      chk(r['h']=='#calendar',f'{tag} event result opens Calendar {r}')
      await pg.screenshot(path=f'{SHOTS}/search_{tag}_event.png')
      # sermon result → worship, plays that service
      await pg.click('#srchBtn');await pg.fill('#srchQ','luke');await pg.wait_for_timeout(300)
      await pg.evaluate('[...document.querySelectorAll(".srch-grp")].find(g=>g.querySelector("h3").firstChild.nodeValue==="Worship Services").querySelector(".srch-res").click()');await pg.wait_for_timeout(700)
      r=await pg.evaluate('({h:location.hash,cur:!!document.querySelector("#svcList [aria-current]")})')
      chk(r['h']=='#worship' and r['cur'],f'{tag} sermon result opens Worship Services {r}')
      # bulletin result is a PDF link in a new tab
      await pg.click('#srchBtn');await pg.fill('#srchQ','advent hope');await pg.wait_for_timeout(300)
      r=await pg.evaluate('(()=>{const a=[...document.querySelectorAll(".srch-grp")].find(g=>g.querySelector("h3").firstChild.nodeValue==="Bulletins").querySelector("a.srch-res");return{href:a.getAttribute("href"),t:a.target}})()')
      chk(r['href'].endswith('.pdf') and r['t']=='_blank',f'{tag} bulletin result links to PDF {r}')
      # keyboard: Esc closes, / opens, Enter opens the first result
      await pg.keyboard.press('Escape');await pg.wait_for_timeout(100)
      chk(await pg.evaluate('document.getElementById("srch").hidden'),f'{tag} Esc closes')
      await pg.keyboard.press('/');await pg.wait_for_timeout(150)
      chk(await pg.evaluate('!document.getElementById("srch").hidden'),f'{tag} / opens')
      await pg.fill('#srchQ','our beliefs');await pg.wait_for_timeout(300);await pg.keyboard.press('ArrowDown');await pg.keyboard.press('Enter');await pg.wait_for_timeout(500)
      chk(await pg.evaluate('location.hash')=='#beliefs',f'{tag} arrow + Enter opens Our Beliefs')
      chk(not errs,f'{tag} no page errors {errs}')
      await c.close()
    await b.close();print('FAILURES',bad)
asyncio.run(main())
