"""Where the tree opens (Jonny, 2026-11-29, v1.36): on the viewer every time, once they've said who they are, even
through a link someone else sent (?from=) and even while the saved tree paints before the server answers. A newcomer
still opens on whoever sent the link. A center picked by hand survives a reload.
Needs a fresh apps-script/test/server.js and the site (see e2e.py). Ports from API_PORT / SITE_PORT, default 8787 / 8000.
Run: python3 apps-script/test/e2e_center.py"""
import asyncio, json, os, urllib.request
from playwright.async_api import async_playwright
API = 'http://localhost:' + os.environ.get('API_PORT', '8787'); SITE = 'http://127.0.0.1:' + os.environ.get('SITE_PORT', '8000')
def post(body):
    r = urllib.request.Request(API, data=json.dumps(body).encode(), headers={'Content-Type': 'text/plain'}); return json.loads(urllib.request.urlopen(r).read())
KEY = urllib.request.urlopen(API + '/__key').read().decode()
OWNER, KID, NEW = 'ownertokenownertokenowner', 'chrisTokenChrisToken00001', 'newcomerTokenNewcomer0001'
r = post({'action': 'submit', 'token': OWNER, 'key': KEY, 'items': [
    {'kind': 'person', 'ref': 'new:me', 'data': {'first_name': 'Jonny', 'birth_surname': 'Ruzicka', 'living': 'living'}},
    {'kind': 'person', 'ref': 'new:deb', 'data': {'first_name': 'Debby', 'birth_surname': 'Borders', 'living': 'deceased'}},
    {'kind': 'person', 'ref': 'new:bev', 'data': {'first_name': 'Beverly', 'birth_surname': 'Elliott', 'living': 'deceased'}},
    {'kind': 'person', 'ref': 'new:chris', 'data': {'first_name': 'Chris', 'birth_surname': 'Ogle', 'living': 'living'}},
    {'kind': 'relationship', 'type': 'parent_child', 'a': 'new:deb', 'b': 'new:me'},
    {'kind': 'relationship', 'type': 'parent_child', 'a': 'new:bev', 'b': 'new:deb'},
    {'kind': 'relationship', 'type': 'parent_child', 'a': 'new:bev', 'b': 'new:chris'},
    {'kind': 'claim', 'person': 'new:me'}]})
assert r['ok'], r
I = r['ids']; ME, DEB, BEV, CHRIS = I['new:me'], I['new:deb'], I['new:bev'], I['new:chris']
post({'action': 'submit', 'token': KID, 'display_name': 'Chris Ogle', 'items': [{'kind': 'claim', 'person': CHRIS}]})
q = post({'action': 'admin_queue', 'key': KEY})
post({'action': 'admin_approve', 'key': KEY, 'items': [{'kind': i['kind'], 'id': i['row']['id']} for bt in q['batches'] for i in bt['items']]})
fails = []
def check(n, ok, info=''):
    print(('  ok  ' if ok else '  FAIL ') + n + ('' if ok else '  ' + str(info)))
    if not ok: fails.append(n)

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
        async def ctx(tok):
            c = await b.new_context(viewport={'width': 390, 'height': 800})
            await c.add_init_script(f"if (!localStorage.getItem('roots_token')) localStorage.setItem('roots_token','{tok}');localStorage.setItem('roots_intro_seen','1');")
            pg = await c.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); return pg, errs
        focus = lambda pg: pg.evaluate('STATE.focus')

        pg, errs = await ctx(KID)
        link = f'{SITE}/index.html?api={API}&nointro&from={ME}'
        await pg.goto(link); await pg.wait_for_timeout(2500)
        check('Chris opens Jonny\'s link: centered on Chris, not Jonny', await focus(pg) == CHRIS, await focus(pg))
        # Saved tree from here on: before the server answers (it waits 250 ms) the page already knows who he is
        await pg.goto(link); await pg.wait_for_timeout(60)
        early = await pg.evaluate("[STATE.focus, document.querySelector('#loading').hidden]")
        check('saved tree paints on Chris before the server answers', early == [CHRIS, True], early)
        await pg.wait_for_timeout(2500)
        check('and stays on Chris after it answers', await focus(pg) == CHRIS, await focus(pg))
        # A device saved before this version: the saved tree but no remembered person (first open after the update)
        await pg.evaluate("localStorage.removeItem('roots_viewer')")
        await pg.goto(link); await pg.wait_for_timeout(60)
        check('old device: saved tree paints somewhere first', await focus(pg) in (ME, CHRIS), await focus(pg))
        await pg.wait_for_timeout(2500)
        check('old device: moves to Chris once the server says who he is', await focus(pg) == CHRIS, await focus(pg))
        # A center picked by hand survives a reload (after a save, say)
        await pg.evaluate(f"STATE.focus = '{BEV}'; render();"); await pg.evaluate('reload()'); await pg.wait_for_timeout(1500)
        check('centered on Beverly by hand: a reload keeps Beverly', await focus(pg) == BEV, await focus(pg))
        await pg.click('#btnHome'); await pg.wait_for_timeout(500)
        check('Back to you: Chris', await focus(pg) == CHRIS)
        check('no page errors (Chris)', not errs, errs)

        pn, errn = await ctx(NEW)
        await pn.goto(f'{SITE}/index.html?api={API}&nointro&from={DEB}'); await pn.wait_for_timeout(2500)
        check('a newcomer still opens on whoever sent the link', await focus(pn) == DEB, await focus(pn))
        await pn.goto(f'{SITE}/index.html?api={API}&nointro'); await pn.wait_for_timeout(2500)
        check('a newcomer with a plain link opens on Jonny', await focus(pn) == ME, await focus(pn))
        check('no page errors (newcomer)', not errn, errn)
        await b.close()
    print(f"\n{'ALL PASSED' if not fails else str(len(fails)) + ' FAILED'}")
    if fails: raise SystemExit(1)
asyncio.run(main())
