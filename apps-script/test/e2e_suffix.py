"""Suffix (Jonny, 2026-11-29): Jr., Sr., II, III on the Add and Edit forms, public for living people, written after the
last name on cards, the details card, lists, the review after saving and the approvals page.
Needs a fresh apps-script/test/server.js and the site (see e2e.py). Ports from API_PORT / SITE_PORT, default 8787 / 8000.
Run: python3 apps-script/test/e2e_suffix.py"""
import asyncio, json, os, urllib.request
from playwright.async_api import async_playwright
API = 'http://localhost:' + os.environ.get('API_PORT', '8787'); SITE = 'http://127.0.0.1:' + os.environ.get('SITE_PORT', '8000')
def post(body):
    r = urllib.request.Request(API, data=json.dumps(body).encode(), headers={'Content-Type': 'text/plain'}); return json.loads(urllib.request.urlopen(r).read())
def rows(tab):
    d = json.loads(urllib.request.urlopen(API + '/__sheet').read())[tab]; h = d[0]; return [dict(zip(h, r)) for r in d[1:]]
KEY = urllib.request.urlopen(API + '/__key').read().decode()
r = post({'action': 'submit', 'token': 'ownertokenownertokenowner', 'key': KEY, 'items': [
    {'kind': 'person', 'ref': 'new:me', 'data': {'first_name': 'Jonny', 'birth_surname': 'Ruzicka', 'living': 'living'}},
    {'kind': 'person', 'ref': 'new:sr', 'data': {'first_name': 'Michael', 'birth_surname': 'Ruzicka', 'suffix': 'sr', 'living': 'living', 'sex': 'male'}},
    {'kind': 'person', 'ref': 'new:jr', 'data': {'first_name': 'Michael', 'birth_surname': 'Ruzicka', 'suffix': 'Jr', 'living': 'living', 'sex': 'male'}},
    {'kind': 'person', 'ref': 'new:b', 'data': {'first_name': 'Barbara', 'birth_surname': 'Hale', 'living': 'living'}},
    {'kind': 'relationship', 'type': 'parent_child', 'a': 'new:sr', 'b': 'new:me'},
    {'kind': 'relationship', 'type': 'parent_child', 'a': 'new:sr', 'b': 'new:jr'},
    {'kind': 'relationship', 'type': 'parent_child', 'a': 'new:b', 'b': 'new:me'},
    {'kind': 'claim', 'person': 'new:me'}]})
assert r['ok'], r
SR, JR, ME = r['ids']['new:sr'], r['ids']['new:jr'], r['ids']['new:me']
fails = []
def check(n, ok, info=''):
    print(('  ok  ' if ok else '  FAIL ') + n + ('' if ok else '  ' + str(info)))
    if not ok: fails.append(n)
def person(first, **kw):
    return [x for x in rows('People') if x['first_name'] == first and all(x.get(k) == v for k, v in kw.items())]

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
        async def ctx(tok, w=390, owner=False):
            c = await b.new_context(viewport={'width': w, 'height': 800})
            init = f"if (!localStorage.getItem('roots_token')) localStorage.setItem('roots_token','{tok}');localStorage.setItem('roots_intro_seen','1');"
            if owner: init += f"localStorage.setItem('roots_admin_key',{json.dumps(KEY)});"
            await c.add_init_script(init)
            pg = await c.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); return pg, errs

        # ---- public view: the suffix is there for living people, after the last name ----
        pub = post({'action': 'tree'})
        check('API: suffix public for a living person', next(x for x in pub['people'] if x['id'] == JR).get('suffix') == 'Jr.')
        check('API: the owner\'s "sr" was tidied to Sr.', next(x for x in pub['people'] if x['id'] == SR).get('suffix') == 'Sr.')
        pg, errs = await ctx('lindaTokenLindaToken0001')
        await pg.goto(f'{SITE}/index.html?api={API}&nointro'); await pg.wait_for_timeout(2500)
        names = await pg.evaluate("[...G.people.values()].map(cardName)")
        check('card names carry the suffix', 'Michael Ruzicka Sr.' in names and 'Michael Ruzicka Jr.' in names, names)
        drawn = await pg.locator('.card .nm').all_inner_texts()
        check('drawn on the tree after the last name', 'Michael Ruzicka Sr.' in drawn, drawn)
        check('a father and son tell apart without middle initials', len(set(n for n in names if n.startswith('Michael'))) == 2, names)
        await pg.evaluate(f"openPerson('{JR}')"); await pg.wait_for_timeout(400)
        check('details card title ends with the suffix', (await pg.inner_text('#panel h2')).strip().endswith('Ruzicka Jr.'), await pg.inner_text('#panel h2'))
        check('typing "jr" finds him', await pg.evaluate(f"nameMatches(P('{JR}'), 'jr.') && !nameMatches(P('{SR}'), 'jr.')"))
        check('whose child line names the father with his suffix', 'Sr.' in await pg.evaluate(f"whoLine(P('{JR}'))"), await pg.evaluate(f"whoLine(P('{JR}'))"))

        # ---- Add: a child of Jr. with III ----
        await pg.click('#pAdd'); await pg.wait_for_timeout(300)
        await pg.click('#fRel [data-v="child"]'); await pg.wait_for_timeout(200)
        check('Suffix dropdown on the Add form', await pg.is_visible('#fSuffix'))
        opts = await pg.locator('#fSuffix option').all_inner_texts()
        check('choices: None, Jr., Sr., II, III, IV, V', opts == ['None', 'Jr.', 'Sr.', 'II', 'III', 'IV', 'V'], opts)
        fs = await pg.evaluate("getComputedStyle(document.querySelector('#fSuffix')).fontSize")
        check('16 px, so iPhones don\'t zoom', fs == '16px', fs)
        await pg.fill('#fFirst', 'Michael'); await pg.fill('#fLast', 'Ruzicka'); await pg.select_option('#fSuffix', 'III')
        await pg.fill('#fBorn', '2010')
        await pg.click('#pSave'); await pg.wait_for_timeout(2000)
        rv = await pg.inner_text('#thanksReview')
        check('review names him with the suffix', 'Michael Ruzicka III' in rv, rv[:200])
        m3 = person('Michael', suffix='III')
        check('saved to the Sheet as III, pending', len(m3) == 1 and m3[0]['status'] == 'pending', m3)
        # Fix it from the review: no suffix after all
        await pg.click('#thanksReview [data-rv="0"]'); await pg.wait_for_timeout(1800)
        check('Edit opens on III', await pg.input_value('#fSuffix') == 'III')
        await pg.select_option('#fSuffix', ''); await pg.click('#pSave'); await pg.wait_for_timeout(2000)
        rows3 = [x for x in rows('People') if x['id'] == m3[0]['id']]
        check('clearing it on Edit clears the cell', rows3 and rows3[0]['suffix'] == '', rows3)
        check('review shows the new name', 'Michael Ruzicka III' not in await pg.inner_text('#thanksReview'))
        await pg.click('#thanksBack') if await pg.locator('#thanksBack').count() else None
        await pg.wait_for_timeout(2500)

        # ---- Edit a confirmed person: a suggestion, shown as "Your edit" ----
        await pg.evaluate(f"openPerson('{SR}')"); await pg.wait_for_timeout(400)
        await pg.click('#pEdit'); await pg.wait_for_timeout(300)
        check('Edit opens on Sr.', await pg.input_value('#fSuffix') == 'Sr.')
        await pg.select_option('#fSuffix', ''); await pg.click('#pSave'); await pg.wait_for_timeout(2500)
        sg = [x for x in rows('Suggestions') if x['target_id'] == SR]
        check('a suffix correction, and only that', len(sg) == 1 and sg[0]['field'] == 'suffix' and json.loads(sg[0]['proposed_value']) == '', sg)
        await pg.goto(f'{SITE}/index.html?api={API}&nointro'); await pg.wait_for_timeout(2500)
        check('their tree shows their change', await pg.evaluate(f"cardName(P('{SR}'))") == 'Michael Ruzicka', await pg.evaluate(f"cardName(P('{SR}'))"))
        check('no page errors (relative)', not errs, errs)

        # ---- Which one is you: "Tim Hale Jr" carries over as first, last and suffix ----
        pg2, errs2 = await ctx('timTokenTimTokenTim00001')
        await pg2.goto(f'{SITE}/index.html?api={API}'); await pg2.wait_for_timeout(2500)
        await pg2.click('#meYes'); await pg2.wait_for_timeout(300)
        await pg2.fill('#iName', 'tim hale jr'); await pg2.wait_for_timeout(300); await pg2.click('#iAdd'); await pg2.wait_for_timeout(400)
        await pg2.fill('#qName', 'Barb'); await pg2.click(f'#qList button[data-id="{r["ids"]["new:b"]}"]'); await pg2.wait_for_timeout(300)
        got = [await pg2.input_value('#fFirst'), await pg2.input_value('#fLast'), await pg2.input_value('#fSuffix')]
        check('typed name splits into first, last and suffix', got == ['Tim', 'Hale', 'Jr.'], got)
        # At 360 px the last name box keeps most of the row
        await pg2.set_viewport_size({'width': 360, 'height': 740}); await pg2.wait_for_timeout(300)
        wl = await pg2.evaluate("document.querySelector('#fLast').getBoundingClientRect().width")
        ws = await pg2.evaluate("document.querySelector('#fSuffix').getBoundingClientRect().width")
        over = await pg2.evaluate("document.querySelector('#panel').scrollWidth > document.querySelector('#panel').clientWidth + 1")
        check('360 px: last name wide, suffix narrow, nothing spills sideways', wl > 170 and 80 < ws < 130 and not over, (wl, ws, over))
        await pg2.screenshot(path='/tmp/suffix_form_360.png')
        check('no page errors (self-add)', not errs2, errs2)

        # ---- approvals page: the queue names and labels the suffix ----
        pg3, errs3 = await ctx('ownertokenownertokenowner', 1280, owner=True)
        await pg3.goto(f'{SITE}/admin.html?api={API}'); await pg3.wait_for_selector('.batch', timeout=20000)
        q = await pg3.inner_text('#queue') if await pg3.locator('#queue').count() else await pg3.inner_text('body')
        check('approvals: the correction reads Suffix', 'Suffix' in q, q[:400])
        await pg3.click('text=Everyone'); await pg3.wait_for_timeout(1500)
        ev = await pg3.inner_text('body')
        check('approvals: Everyone lists Michael Ruzicka Jr.', 'Michael Ruzicka Jr.' in ev)
        check('no page errors (approvals)', not errs3, errs3)
        await b.close()
    print(f"\n{'ALL PASSED' if not fails else str(len(fails)) + ' FAILED'}")
    if fails: raise SystemExit(1)
asyncio.run(main())
