import asyncio,datetime,json,json,base64,os
from playwright.async_api import async_playwright
D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'')
SITE=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'out','')
puts=[];blobs=[];trees=[];commits=[];refs=[]
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch()
    async def handler(route):
      req=route.request;u=req.url
      if u.startswith('https://api.github.com/repos/RockyHockBaptistChurch/rhbc-website'):
        auth=req.headers.get('authorization','')
        if auth!='Bearer GOODKEY': return await route.fulfill(status=401,body='{}',content_type='application/json')
        path=u.split('rhbc-website',1)[1]
        if req.method=='GET' and path=='': return await route.fulfill(body=json.dumps({'permissions':{'push':True}}),content_type='application/json')
        if req.method=='GET' and path.startswith('/git/ref/heads/main'): return await route.fulfill(body=json.dumps({'object':{'sha':'head1'}}),content_type='application/json')
        if req.method=='GET' and path.startswith('/git/commits/'): return await route.fulfill(body=json.dumps({'tree':{'sha':'tree1'}}),content_type='application/json')
        if req.method=='GET' and path.startswith('/contents/') and not path.startswith('/contents/data/site.json'): return await route.fulfill(status=404,body='{}',content_type='application/json')
        if req.method=='POST' and path=='/git/blobs':
          bd=json.loads(req.post_data);blobs.append(bd);return await route.fulfill(status=201,body=json.dumps({'sha':'b%d'%len(blobs)}),content_type='application/json')
        if req.method=='POST' and path=='/git/trees':
          bd=json.loads(req.post_data);trees.append(bd);return await route.fulfill(status=201,body=json.dumps({'sha':'tree2'}),content_type='application/json')
        if req.method=='POST' and path=='/git/commits':
          bd=json.loads(req.post_data);commits.append(bd);return await route.fulfill(status=201,body=json.dumps({'sha':'c2'}),content_type='application/json')
        if req.method=='PATCH':
          refs.append(json.loads(req.post_data));return await route.fulfill(body='{}',content_type='application/json')
        if req.method=='GET' and path.startswith('/contents/data/site.json'):
          c=base64.b64encode(open(SITE+'data/site.json','rb').read()).decode()
          return await route.fulfill(body=json.dumps({'content':c,'sha':'sha1'}),content_type='application/json')
        if req.method=='PUT':
          bd=json.loads(req.post_data);puts.append((path,bd.get('sha'),bd['message'],len(bd['content'])))
          if path.endswith('site.json'):
            open(D+'shots/saved-site.json','wb').write(base64.b64decode(bd['content']))
          return await route.fulfill(status=201,body=json.dumps({'content':{'sha':'sha2','path':path}}),content_type='application/json')
        return await route.fulfill(status=404,body='{}')
      if u.startswith('http://rhbc.test/'):
        rel=u[len('http://rhbc.test/'):].split('?')[0].split('#')[0] or 'index.html'
        fp=SITE+rel
        if os.path.isfile(fp):
          ct={'html':'text/html','json':'application/json','png':'image/png','jpg':'image/jpeg'}.get(rel.rsplit('.',1)[-1],'application/octet-stream')
          return await route.fulfill(path=fp,content_type=ct)
        return await route.fulfill(status=404,body='nf')
      if u.startswith('https://cdn.jsdelivr.net/npm/pdfjs-dist@4.10.38/legacy/build/'):
        return await route.fulfill(path=D+'pj/node_modules/pdfjs-dist/legacy/build/'+u.rsplit('/',1)[1],content_type='text/javascript',headers={'access-control-allow-origin':'*'})
      if 'vimeo.com' in u: return await route.fulfill(body='<body style="background:#222;color:#fff;font:20px sans-serif;display:grid;place-items:center;height:100vh;margin:0">Vimeo live player</body>',content_type='text/html')
      return await route.abort()
    ctx=await b.new_context(viewport={'width':1280,'height':900});await ctx.route('**/*',handler);pg=await ctx.new_page()
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    ok=lambda c,m:print(('PASS ' if c else 'FAIL ')+m)
    await pg.goto('http://rhbc.test/banner-test.html',wait_until='domcontentloaded');await pg.wait_for_timeout(1500)
    bn=lambda:pg.evaluate('document.getElementById("spBanner").hidden?"":document.getElementById("spBanner").innerText.replace(/\\s+/g," ")')
    # times
    for when,exp in (('2026-12-16T17:00','Special Event Tonight'),('2026-12-16T19:30','Happening Now'),('2026-12-20T15:00','Special Service Tonight'),('2026-12-20T18:30','Happening Now')):
      await pg.select_option('#tbWhen',when);await pg.wait_for_timeout(200);t=await bn();ok(exp.lower() in t.lower(),when+' -> '+t[:90])
    await pg.evaluate('window.__spbTest.set({now:"2026-12-16T20:31"})');ok(await bn()=='','gone after 8:30 PM end')
    await pg.evaluate('window.__spbTest.set({now:"2026-12-21T12:00"})');ok(await bn()=='','no banner Dec 21 (outing replaces nothing)')
    await pg.evaluate('window.__spbTest.set({now:"2026-12-20T20:01"})');ok(await bn()=='','Sunday program gone 2 hours after start (no end time)')
    for w,exp in (('all','Replaces all regular Wednesday evening activities'),('services','In place of Wednesday evening services'),('time','Replaces 6:45 PM Wednesday evening services'),('list','Replaces Vertical Student Ministry, GAs & RAs, Worship Seeds & Mission Friends')):
      await pg.select_option('#tbWhen','2026-12-16T17:00');await pg.select_option('#tbWord',w);await pg.wait_for_timeout(200);t=await bn();ok(exp in t,'wording '+w+': '+exp)
    await pg.select_option('#tbWord','all')
    # staff
    await pg.click('#staffLink');await pg.fill('#gh-key','GOODKEY');await pg.click('#gh-go');await pg.wait_for_timeout(1500)
    await pg.select_option('#tbWhen','2026-12-16T17:00');await pg.wait_for_timeout(200)
    await pg.click('#spBanner button:has-text("Edit Event")');await pg.wait_for_timeout(300)
    ok(await pg.is_visible('#overlay'),'Edit Event opens the event dialog')
    await pg.evaluate('document.getElementById("f-spb").scrollIntoView({block:"center"})');await pg.screenshot(path=D+'shots/ban-dialog-live-nativity.png')
    await pg.click('#cancelBtn')
    # new event on Wed Dec 23 7 PM with Cancel All Evening Activities
    await pg.evaluate('location.hash="#calendar"');await pg.wait_for_timeout(800)
    await pg.evaluate('window.__spbTest.set({now:"2026-12-16T17:00"})')
    await pg.evaluate('document.querySelector(".hero-add").click()');await pg.wait_for_timeout(300)
    print('chooser',await pg.evaluate('[...document.querySelectorAll(".overlay:not([hidden]) button")].map(b=>b.textContent.trim()).slice(0,12)'))
    # chooser: pick one-time event
    btn=pg.locator('.overlay:not([hidden]) button:has-text("A One-Time Event")').first
    if await btn.count(): await btn.click();await pg.wait_for_timeout(300)
    await pg.fill('#f-title','Test Program');await pg.fill('#f-date','2026-12-23');await pg.fill('#f-start','19:00')
    await pg.evaluate('document.getElementById("f-date").dispatchEvent(new Event("change"));document.getElementById("f-start").dispatchEvent(new Event("input"))')
    await pg.wait_for_timeout(200)
    labs=await pg.evaluate('[...document.querySelectorAll("#overlay .cx-rd span")].map(s=>s.textContent)');print('radios',labs)
    ok('Cancel All Evening Activities' in labs,'Cancel All names the part of day')
    await pg.click('#overlay .cx-rd:has-text("Cancel All Evening Activities")');await pg.wait_for_timeout(200)
    note=await pg.evaluate('document.querySelector("#overlay .cx-main").innerText');print('note',note)
    ok('Sanctuary Choir Practice' not in note and 'Worship Seeds' in note,'choir practice kept, main canceled')
    also=await pg.evaluate('[...document.querySelectorAll("#overlay .cx-list:not([hidden]) .cx-it span:last-child")].map(s=>s.textContent)');ok(also==['Sanctuary Choir Practice'],'Also Cancel lists '+str(also))
    hint=await pg.evaluate('document.getElementById("f-bhint").textContent');ok(hint.startswith('Will show'),'banner hint: '+hint)
    await pg.evaluate('document.getElementById("f-cx")||document.querySelector("#overlay .cx-pick").scrollIntoView({block:"start"})');await pg.screenshot(path=D+'shots/ban-dialog-new.png')
    await pg.click('#evForm button[type=submit]');await pg.wait_for_timeout(300)
    ev=await pg.evaluate('window.__spbTest.events().find(e=>e.title==="Test Program")');print('saved',ev.get('cancels'))
    ok(ev.get('cancels')=={'mode':'main','part':'evening'},'stored as main evening')
    await pg.evaluate('window.__spbTest.set({now:"2026-12-23T17:00"})');t=await bn();ok('Replaces all regular Wednesday evening activities' in t,'banner on Dec 23: '+t[:80])
    # sunday evening event with Cancel All must keep morning
    ids=await pg.evaluate('(()=>{const e=window.__spbTest.events().find(e=>e.title==="Test Program");e.date="2026-12-27";e.start="18:00";window.__spbTest.set({});return null})()')
    sun=await pg.evaluate('window.__spbTest.set({now:"2026-12-27T08:00"})') 
    t=await bn();ok('Replaces all regular Sunday evening activities' in t,'Sunday evening wording: '+t[:90])
    await pg.evaluate('(()=>{const e=window.__spbTest.events().find(e=>e.title==="Test Program");e.date="2026-12-23";e.start="19:00";e.cancels={mode:"some",ids:["seeds"]};window.__spbTest.set({now:"2026-12-23T17:00"})})()')
    t=await bn();ok('Replaces Worship Seeds' in t and 'all regular' not in t,'only Worship Seeds: '+t[:90])
    await pg.evaluate('(()=>{const e=window.__spbTest.events().find(e=>e.title==="Test Program");e.banner="off";window.__spbTest.set({})})()')
    ok(await bn()=='','Don\'t Show hides the banner')
    print('errors',errs)
    await b.close()
asyncio.run(main())
