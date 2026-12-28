"""Rooms & Resources: booking rules, Private by default, the public pop-up, conflicts and what visitors see.
Run make_rooms_test.py first (see its first lines)."""
import asyncio,os,sys
from playwright.async_api import async_playwright
SITE=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'out','');SHOT=os.environ.get('SHOTS','')
fails=0
def ok(c,n,x=''):
    global fails; fails+=(not c); print('PASS' if c else 'FAIL',n,'' if c else x)
async def handler(route):
    u=route.request.url
    if u.startswith('http://rhbc.test/'):
        fp=SITE+(u[17:].split('?')[0].split('#')[0] or 'index.html')
        if os.path.isfile(fp): return await route.fulfill(path=fp)
        return await route.fulfill(status=404,body='nf')
    await route.abort()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch()
    for name,vp,dark in [('computer',(1280,900),0),('phone',(390,844),0),('dark',(390,844),1)]:
      print('==',name);ctx=await b.new_context(viewport={'width':vp[0],'height':vp[1]},color_scheme='dark' if dark else 'light',timezone_id='America/New_York');await ctx.route('**/*',handler)
      pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m:errs.append(m.text) if '[RHBC]' in m.text else None)
      await pg.goto('http://rhbc.test/rooms-test.html');await pg.wait_for_timeout(900)
      await pg.click('#rmBody .seg button:nth-child(3)')
      T=lambda s='#rmBody':pg.evaluate('s=>document.querySelector(s).innerText',s)
      S=lambda js:pg.evaluate('()=>{const s=window.__rhbcState();return '+js+'}')
      async def day(k):
        await pg.fill('#rmBody input[type=date]',k);await pg.dispatch_event('#rmBody input[type=date]','change');await pg.wait_for_timeout(120)
      async def shot(n,full=False):
        if SHOT: await pg.screenshot(path=f'{SHOT}/{name}-{n}.png',full_page=full)
      wed=await S('s.reserved.find(r=>r.title=="Sample Wedding").date');fun=await S('s.reserved.find(r=>/Funeral/.test(r.title)).date')
      await day(wed);t=await T();ok('Sample Wedding' in t and 'Sample Family Reunion' in t,'staff see names',t);await shot('staff-day',True)
      await day(fun);t=await T();ok(t.count('Sample Funeral Visitation')==3,'whole building books both rooms inside',t)
      await day('2027-01-10');t=await T();ok(t.count('Sunday School & Morning Worship')==10 and t.count('Sunday Evening Activities')==10,'all ten rooms held on Sunday, vehicles free',t)
      await day('2027-01-06');t=await T();ok(t.count('Wednesday Night Activities')==10,'Wednesday held',t)
      await day('2027-01-03');t=await T();ok(t.count('A Special Night of Prayer')==10 and 'Sunday Evening Activities' not in t,'replacing event takes over the hold',t)
      await day('2027-01-25');t=await T();ok("Deacon's Meeting" in t,'monthly meeting in Conference Room',t)
      await pg.click('#rmBody .seg button:nth-child(2)');await day(wed);await shot('staff-week',True);await pg.click('#rmBody .seg button:nth-child(3)')
      # add form
      await day(wed);await pg.click('.rm-add');await pg.wait_for_timeout(150)
      ok(await pg.is_checked('#f-priv'),'Private is on by default');ok(await pg.input_value('#f-date')==wed,'date carried over')
      await pg.fill('#f-title','Jones Wedding');await pg.fill('#f-start','14:30');await pg.fill('#f-end','16:00');await pg.dispatch_event('#f-end','change')
      await pg.click('#f-apply');ok('at least one room' in await T('#f-err'),'needs a room')
      await pg.check('#f-rooms input[value=sanctuary]');ok('Sample Wedding' in await T('#f-conf'),'conflict shown');ok(await T('#f-apply')=='Save Anyway','Save Anyway');await shot('form')
      await pg.uncheck('#f-rooms input[value=sanctuary]');await pg.check('#f-rooms input[value=mpb]');ok('Special Function Room: Sample Family Reunion' in await T('#f-conf'),'building conflicts with a room inside',await T('#f-conf'))
      await pg.click('#f-priv');await pg.wait_for_timeout(100);ok(await pg.is_visible('#overlay18'),'pop-up for a wedding');await shot('popup')
      await pg.click('#pubNo');ok(await pg.is_checked('#f-priv'),'Keep It Private')
      await pg.click('#f-apply');await pg.wait_for_timeout(200);ok(await S('s.reserved.some(r=>r.title=="Jones Wedding")&&!s.events.some(r=>r.title=="Jones Wedding")'),'saved as private')
      # public weekly pickleball, no pop-up
      await pg.click('.rm-add');await pg.fill('#f-title','Morning Pickleball');await pg.click('#f-priv');await pg.wait_for_timeout(80);ok(await pg.is_visible('#overlay18'),'pop-up every time');await pg.click('#pubYes');ok(not await pg.is_checked('#f-priv'),'public')
      await pg.fill('#f-date','2027-02-02');await pg.fill('#f-start','09:00');await pg.fill('#f-end','11:00');await pg.select_option('#f-rep','7');await pg.fill('#f-until','2027-02-23');await pg.dispatch_event('#f-until','change')
      await pg.check('#f-rooms input[value=gym]');await pg.click('#f-apply');await pg.wait_for_timeout(200)
      ok(await S('s.events.filter(r=>r.title=="Morning Pickleball").length')==4,'repeats weekly, 4 dates');ok(await S('s.events.find(r=>r.title=="Morning Pickleball").loc')=='Gym','checked room becomes the Location')
      # typing a personal name after unchecking still asks
      await pg.click('.rm-add');await pg.click('#f-priv');await pg.click('#pubYes');await pg.fill('#f-title','Smith Family Reunion');await pg.click('#f-apply');await pg.wait_for_timeout(120);ok(await pg.is_visible('#overlay18'),'asks again on Apply');await pg.click('#pubYes');await pg.wait_for_timeout(250)
      ok(await S('s.events.some(r=>r.title=="Smith Family Reunion")'),'Make It Public saves')
      # off campus with the bus
      await pg.click('.rm-add');await pg.fill('#f-title','Smith Gathering');await pg.click('#f-priv');await pg.wait_for_timeout(80);ok(await pg.is_visible('#overlay18'),'pop-up for Smith Gathering');await shot('popup2');await pg.click('#pubYes')
      await pg.fill('#f-title','Garden Trip');await pg.fill('#f-date','2027-03-06');await pg.fill('#f-start','09:00');await pg.fill('#f-end','15:00');await pg.check('#f-else');await pg.fill('#f-loc','Elizabethan Gardens, Manteo, NC');await pg.check('#f-res input[value=bus15]');await pg.locator('#f-rmlab').scroll_into_view_if_needed();await shot('trip');await pg.click('#f-apply');await pg.wait_for_timeout(200)
      ok(await S('(e=>e.loc=="Elizabethan Gardens, Manteo, NC"&&e.rooms.join()=="bus15")(s.events.find(r=>r.title=="Garden Trip"))'),'off campus, bus booked');t=await T();ok(t.count('Garden Trip')==1,'only the bus is booked',t)
      await pg.locator('#rmBody button:has-text("Garden Trip")').click();ok(await pg.is_checked('#f-else') and await pg.input_value('#f-loc')=='Elizabethan Gardens, Manteo, NC' and await pg.is_checked('#f-res input[value=bus15]'),'opens again the same');await pg.click('#cancelBtn')
      await day('2026-12-21');ok('Christmas Lights Outing' in await T(),'lights outing used the bus')
      # existing public event edits freely; private series
      eid=await S('s.events.find(r=>r.title=="Church Office Closed").title');ok(bool(eid),'live events present')
      # building and rooms inside it
      async def book(t,room,d,a='10:00',z='12:00'):
        await pg.click('.rm-add');await pg.fill('#f-title',t);await pg.fill('#f-date',d);await pg.fill('#f-start',a);await pg.fill('#f-end',z);await pg.check(f'#f-rooms input[value={room}]')
        c=await T('#f-conf') if await pg.is_visible('#f-conf') else '';return c
      ok(await book('Gym Booking','gym','2027-03-05')=='','open day');await pg.click('#f-apply');await pg.wait_for_timeout(150)
      ok(await book('Function Room Booking','sfr','2027-03-05')=='','Gym booked: Special Function Room still open');await pg.click('#cancelBtn')
      ok('Gym' in await book('x','mpb','2027-03-05'),'Gym booked: whole building warns');await pg.click('#cancelBtn')
      await book('Whole Building','mpb','2027-03-04');await pg.click('#f-apply');await pg.wait_for_timeout(150)
      ok('Special Function Room' in await book('x','sfr','2027-03-04'),'building booked: Special Function Room warns');await pg.click('#cancelBtn')
      # manage
      await pg.click('.rm-manage');await pg.wait_for_timeout(150);await shot('manage');await pg.click('text=+ Add a Room or Resource');await pg.wait_for_timeout(80)
      await pg.locator('#g-body .rm-man input[maxlength="50"]').last.fill('Library');await pg.locator('#g-body button[type=submit]').click();await pg.wait_for_timeout(200)
      ok('Library' in await T(),'added a room')
      lib=await S('s.resources.find(r=>r.name=="Library").id');await pg.click('.rm-manage');await pg.wait_for_timeout(120);await pg.locator('#g-body .rm-man').filter(has=pg.locator('select')).last.locator('select').nth(1).select_option('mpb');await pg.locator('#g-body button[type=submit]').click();await pg.wait_for_timeout(150)
      ok('Library' in await book('x',lib,'2027-03-04'),'a room added inside the building later is booked with it');await pg.click('#cancelBtn')
      # month
      await pg.click('#rmBody .seg button:nth-child(1)');await day('2027-01-02');t=await T();ok('January 2027' in t,'month view',t[:80]);await shot('staff-month',True)
      if name=='computer':
        ok('Sample Wedding' not in t and 'Sanctuary' in t and '2:00 PM' in t,'boxes show time and room, not the event',t)
        await pg.locator('#rmBody .rm-li:has-text("Sanctuary")').first.hover();await pg.wait_for_timeout(80);ok('Sample Wedding' in await T('#rmPop'),'hover shows the event to staff');await shot('hover')
        await pg.mouse.move(2,2);ok(await pg.locator('#rmPop').count()==0,'hover closes')
      else: ok('Sample Wedding' in t,'tapped day lists the event',t)
      await pg.click('#rmBody button[aria-label=Next]');ok('February 2027' in await T(),'next month')
      sw=await pg.evaluate('document.documentElement.scrollWidth-innerWidth');ok(sw<=0,'no sideways scroll',sw)
      # staff calendar shows private with a lock; print doesn't
      await pg.goto('http://rhbc.test/rooms-test.html#calendar');await pg.wait_for_timeout(400);ok('Sample' in await T('#upList'),'staff calendar shows private');await shot('staff-cal')
      # visitor
      await pg.evaluate('scrollTo(0,0)');await pg.click('#rtVis');await pg.wait_for_timeout(1200)
      body=await pg.evaluate('()=>[...document.querySelectorAll("body *")].filter(n=>!n.closest("script,style,#testBanner")).map(n=>[n.title||"",n.getAttribute("aria-label")||"",...[...n.childNodes].filter(c=>c.nodeType==3).map(c=>c.data)].join(" ")).join(" ")')
      ok('Sample Wedding' not in body and 'Jones Wedding' not in body and 'Family Reunion' not in body.replace('Smith Family Reunion',''),'no private names on the visitor calendar')
      await pg.goto('http://rhbc.test/rooms-test.html#rooms');await pg.wait_for_timeout(300);await pg.click('#rmBody .seg button:nth-child(3)');await day(wed);t=await T();html=await pg.inner_html('#rmBody')
      ok('Reserved' in t and 'Sample' not in html and 'Jones' not in html,'visitors see only Reserved',t);await shot('visitor-day',True)
      await day('2027-02-09');ok('Morning Pickleball' in await T(),'visitors see Pickleball')
      await pg.click('#rmBody .seg button:nth-child(2)');await day(wed);await shot('visitor-week',True);html=await pg.inner_html('#rmBody');ok('Sample Wed' not in html and 'Jones' not in html,'week view too')
      await pg.click('#rmBody .seg button:nth-child(1)');await pg.wait_for_timeout(80);await shot('visitor-month',True)
      if name=='computer':
        n=pg.locator('#rmBody .dc:has(button[aria-label*="January 2"]) .rm-li:has-text("Sanctuary")').first;await n.hover();await pg.wait_for_timeout(80);h=await T('#rmPop');ok('Reserved' in h and 'Sample' not in h,'visitor hover shows only Reserved',h);await shot('visitor-hover')
      html=await pg.inner_html('body');ok('Sample Wed' not in html.split('<script')[0],'no names in month view')
      ok(not await pg.is_visible('.rm-add'),'no staff buttons');ok(not errs,'no errors',errs)
      await ctx.close()
    await b.close();print('FAILS',fails);sys.exit(fails>0)
asyncio.run(main())
