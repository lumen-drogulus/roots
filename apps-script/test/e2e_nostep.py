"""Not their step-parent (2026-11-29, v1.36). The tree counts a parent's partner as a step-parent; Chris Ogle's tree
called John Borders his stepfather, but John died before Chris was born. A made-up family with the same shape:
"Not right?" on the card, the label going at once on their own screen, the waiting box and Take back, the approvals
page, the Edit form's Step-parents section both ways, the date rule, and that a real step-parent still reads as one.
Needs a fresh apps-script/test/server.js and the site (see e2e.py). Ports from API_PORT / SITE_PORT, default 8787 / 8000.
Run: python3 apps-script/test/e2e_nostep.py"""
import asyncio, json, os, urllib.request
from playwright.async_api import async_playwright
API = 'http://localhost:' + os.environ.get('API_PORT', '8787'); SITE = 'http://127.0.0.1:' + os.environ.get('SITE_PORT', '8000')
def post(body):
    r = urllib.request.Request(API, data=json.dumps(body).encode(), headers={'Content-Type': 'text/plain'}); return json.loads(urllib.request.urlopen(r).read())
def rows(tab):
    d = json.loads(urllib.request.urlopen(API + '/__sheet').read())[tab]; h = d[0]; return [dict(zip(h, r)) for r in d[1:]]
KEY = urllib.request.urlopen(API + '/__key').read().decode()
OWNER, KID = 'ownertokenownertokenowner', 'chrisTokenChrisToken00001'
r = post({'action': 'submit', 'token': OWNER, 'key': KEY, 'items': [
    {'kind': 'person', 'ref': 'new:me', 'data': {'first_name': 'Jonny', 'birth_surname': 'Ruzicka', 'living': 'living', 'sex': 'male'}},
    {'kind': 'person', 'ref': 'new:deb', 'data': {'first_name': 'Debby', 'birth_surname': 'Borders', 'living': 'deceased', 'sex': 'female'}},
    {'kind': 'person', 'ref': 'new:dan', 'data': {'first_name': 'Dan', 'birth_surname': 'Torres', 'living': 'living', 'sex': 'male'}},
    {'kind': 'person', 'ref': 'new:bev', 'data': {'first_name': 'Beverly', 'birth_surname': 'Elliott', 'married_names': ['Ogle'], 'living': 'deceased', 'sex': 'female'}},
    {'kind': 'person', 'ref': 'new:john', 'data': {'first_name': 'John', 'birth_surname': 'Borders', 'living': 'deceased', 'sex': 'male'}},
    {'kind': 'person', 'ref': 'new:jerry', 'data': {'first_name': 'Jerry', 'birth_surname': 'Ogle', 'living': 'deceased', 'sex': 'male'}},
    {'kind': 'person', 'ref': 'new:walt', 'data': {'first_name': 'Walt', 'birth_surname': 'Early', 'living': 'deceased', 'sex': 'male', 'death_date': 'exact:1950'}},
    {'kind': 'person', 'ref': 'new:chris', 'data': {'first_name': 'Chris', 'birth_surname': 'Ogle', 'living': 'living', 'sex': 'male', 'birth_date': 'exact:1962'}},
    {'kind': 'relationship', 'type': 'parent_child', 'a': 'new:deb', 'b': 'new:me'},
    {'kind': 'relationship', 'type': 'partner', 'a': 'new:deb', 'b': 'new:dan', 'subtype': 'married'},
    {'kind': 'relationship', 'type': 'parent_child', 'a': 'new:bev', 'b': 'new:deb'},
    {'kind': 'relationship', 'type': 'parent_child', 'a': 'new:john', 'b': 'new:deb'},
    {'kind': 'relationship', 'type': 'partner', 'a': 'new:bev', 'b': 'new:john', 'subtype': 'divorced'},
    {'kind': 'relationship', 'type': 'partner', 'a': 'new:bev', 'b': 'new:jerry', 'subtype': 'divorced'},
    {'kind': 'relationship', 'type': 'partner', 'a': 'new:bev', 'b': 'new:walt', 'subtype': 'married'},
    {'kind': 'relationship', 'type': 'parent_child', 'a': 'new:bev', 'b': 'new:chris'},
    {'kind': 'relationship', 'type': 'parent_child', 'a': 'new:jerry', 'b': 'new:chris'},
    {'kind': 'claim', 'person': 'new:me'}]})
assert r['ok'], r
I = r['ids']; JOHN, WALT, CHRIS, DAN, ME = I['new:john'], I['new:walt'], I['new:chris'], I['new:dan'], I['new:me']
post({'action': 'submit', 'token': KID, 'display_name': 'Chris Ogle', 'items': [{'kind': 'claim', 'person': CHRIS}]})
q = post({'action': 'admin_queue', 'key': KEY})
post({'action': 'admin_approve', 'key': KEY, 'items': [{'kind': i['kind'], 'id': i['row']['id']} for bt in q['batches'] for i in bt['items']]})
fails = []
def check(n, ok, info=''):
    print(('  ok  ' if ok else '  FAIL ') + n + ('' if ok else '  ' + str(info)))
    if not ok: fails.append(n)
def nostep(): return [x for x in rows('Relationships') if x['type'] == 'no_step']

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
        async def ctx(tok, w=390, owner=False):
            c = await b.new_context(viewport={'width': w, 'height': 800})
            init = f"if (!localStorage.getItem('roots_token')) localStorage.setItem('roots_token','{tok}');localStorage.setItem('roots_intro_seen','1');"
            if owner: init += f"localStorage.setItem('roots_admin_key',{json.dumps(KEY)});"
            await c.add_init_script(init)
            pg = await c.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); return pg, errs
        async def load(pg):
            await pg.goto(f'{SITE}/index.html?api={API}&nointro'); await pg.wait_for_timeout(2500)
        rel = lambda pg, x: pg.evaluate(f"relation('{x}')")

        pg, errs = await ctx(KID)
        await load(pg)
        check('Chris is the viewer', await pg.evaluate('STATE.viewer') == CHRIS)
        check('before: John reads Stepfather on Chris\'s tree', await rel(pg, JOHN) == 'Stepfather', await rel(pg, JOHN))
        check('dates: Walt died (1950) before Chris was born (1962), so not a stepfather', await rel(pg, WALT) == "Beverly's husband", await rel(pg, WALT))
        await pg.evaluate(f"openPerson('{JOHN}')"); await pg.wait_for_timeout(400)
        line = await pg.inner_text('#stepRow') if await pg.locator('#stepRow').count() else ''
        check('John\'s card says why: "John is your stepfather through Beverly."', 'John is your stepfather through Beverly.' in line, line)
        await pg.screenshot(path='/tmp/nostep_card.png')
        await pg.click('#stepNo'); await pg.wait_for_timeout(200)
        ask = await pg.inner_text('#stepAsk')
        check('the ask names Jonny and says the marriage stays', 'Tell Jonny Ruzicka that John was never your stepfather?' in ask and 'marriage stays' in ask, ask)
        check('the reason box is 16 px', await pg.evaluate("getComputedStyle(document.querySelector('#stepWhy')).fontSize") == '16px')
        await pg.screenshot(path='/tmp/nostep_ask.png')
        await pg.click('#stepKeep'); await pg.wait_for_timeout(300)
        check('Cancel puts the card back, nothing sent', await pg.locator('#stepRow').count() == 1 and not nostep())
        await pg.click('#stepNo'); await pg.fill('#stepWhy', 'He died before I was born'); await pg.click('#stepYes'); await pg.wait_for_timeout(2500)
        ns = nostep()
        check('a pending no_step row: John, Chris, the reason', len(ns) == 1 and ns[0]['status'] == 'pending' and ns[0]['person_a'] == JOHN and ns[0]['person_b'] == CHRIS and ns[0]['source'] == 'He died before I was born', ns)
        check('on Chris\'s screen at once: "Beverly\'s ex-husband"', await rel(pg, JOHN) == "Beverly's ex-husband", await rel(pg, JOHN))
        await pg.evaluate(f"openPerson('{JOHN}')"); await pg.wait_for_timeout(400)
        body = await pg.inner_text('#panel')
        check('no "Not right?" once said', await pg.locator('#stepRow').count() == 0)
        check('waiting box: "You said John Borders was never Chris Ogle\'s stepfather."', "You said John Borders was never Chris Ogle's stepfather." in body, body[:500])
        pub = post({'action': 'tree'})
        check('nobody else sees it yet', pub['no_step'] == [])
        check('never sent among relationships (older pages would draw it as a parent)', not any(x['type'] == 'no_step' for x in pub['relationships'] + post({'action': 'tree', 'token': KID})['own']['relationships']))

        # Take back from the waiting box, then send it again
        await pg.click('[data-tb]'); await pg.wait_for_timeout(200); await pg.click('[data-go]'); await pg.wait_for_timeout(2500)
        check('Take back: row withdrawn, Stepfather again', nostep()[0]['status'] == 'withdrawn' and await rel(pg, JOHN) == 'Stepfather', (nostep(), await rel(pg, JOHN)))
        await pg.evaluate(f"openPerson('{JOHN}')"); await pg.wait_for_timeout(400)
        await pg.click('#stepNo'); await pg.fill('#stepWhy', 'Grandma told me'); await pg.click('#stepYes'); await pg.wait_for_timeout(2500)
        check('sent again', len([x for x in nostep() if x['status'] == 'pending']) == 1)
        check('no page errors (Chris, card)', not errs, errs)

        # ---- the owner: a real stepfather still reads as one; the approvals page ----
        po, erro = await ctx(OWNER, 1280, owner=True)
        await load(po)
        check('owner: Dan still reads Stepfather', await rel(po, DAN) == 'Stepfather', await rel(po, DAN))
        await po.evaluate(f"openPerson('{DAN}')"); await po.wait_for_timeout(400)
        check('owner: Dan\'s card explains it, with Not right?', 'Dan is your stepfather through Debby.' in (await po.inner_text('#stepRow') if await po.locator('#stepRow').count() else ''))
        await po.goto(f'{SITE}/admin.html?api={API}'); await po.wait_for_selector('.batch', timeout=20000)
        qt = await po.inner_text('body')
        check('approvals: "Not a step-parent: John Borders was never Chris Ogle\'s step-parent"', 'not a step-parent' in qt.lower() and "John Borders was never Chris Ogle's step-parent" in qt, qt[:600])
        check('approvals: the reason shows', 'Source: Grandma told me' in qt, qt[:600])
        q = post({'action': 'admin_queue', 'key': KEY})
        post({'action': 'admin_approve', 'key': KEY, 'items': [{'kind': i['kind'], 'id': i['row']['id']} for bt in q['batches'] for i in bt['items']]})
        check('approved: public no_step list has it', [(x['a'], x['b']) for x in post({'action': 'tree'})['no_step']] == [(JOHN, CHRIS)])
        await po.click('text=Everyone'); await po.wait_for_timeout(1500)
        check('no page errors (owner)', not erro, erro)

        # ---- Edit on Chris: Step-parents section, both ways ----
        await load(pg)
        check('after approval: still "Beverly\'s ex-husband", no waiting row', await rel(pg, JOHN) == "Beverly's ex-husband")
        await pg.evaluate(f"openPerson('{CHRIS}')"); await pg.wait_for_timeout(400)
        await pg.click('#pEdit'); await pg.wait_for_timeout(400)
        sels = await pg.evaluate("[...document.querySelectorAll('select[data-step]')].map(s => [s.dataset.step, s.value, [...s.options].map(o => o.textContent)])")
        check('Edit lists John as "Not their stepfather"; Walt (ruled out by dates) isn\'t listed', sels == [[JOHN, 'no', ['Stepfather', 'Not their stepfather']]], sels)
        await pg.screenshot(path='/tmp/nostep_edit.png', full_page=True)
        await pg.select_option(f'#fSp_{JOHN}', 'yes'); await pg.click('#pSave'); await pg.wait_for_timeout(2500)
        sg = [x for x in rows('Suggestions') if x['field'] == 'remove']
        check('changing it back sends a take-back of the approved note', len(sg) == 1 and sg[0]['status'] == 'pending' and sg[0]['target_id'] == nostep()[-1]['id'], sg)
        await load(pg)
        check('their screen: Stepfather again', await rel(pg, JOHN) == 'Stepfather', await rel(pg, JOHN))
        await pg.evaluate(f"openPerson('{CHRIS}')"); await pg.wait_for_timeout(400)
        check('waiting box: "...is Chris Ogle\'s stepfather after all."', "You said John Borders is Chris Ogle's stepfather after all." in await pg.inner_text('#panel'))
        # Changing their mind in Edit withdraws that take-back instead of stacking another
        await pg.click('#pEdit'); await pg.wait_for_timeout(400)
        check('Edit shows their pending change (Stepfather)', await pg.input_value(f'#fSp_{JOHN}') == 'yes')
        await pg.select_option(f'#fSp_{JOHN}', 'no'); await pg.click('#pSave'); await pg.wait_for_timeout(2500)
        sg = [x for x in rows('Suggestions') if x['field'] == 'remove']
        check('changing their mind withdraws it; nothing new queued', len(sg) == 1 and sg[0]['status'] == 'withdrawn' and len(nostep()) == 2, (sg, nostep()))
        await load(pg)
        check('back to "Beverly\'s ex-husband"', await rel(pg, JOHN) == "Beverly's ex-husband")
        # The Sibling > Step list only offers real step-parents
        await pg.evaluate(f"openPerson('{CHRIS}')"); await pg.wait_for_timeout(300)
        await pg.click('#pAdd'); await pg.wait_for_timeout(300); await pg.click('#fRel [data-v="sibling"]'); await pg.wait_for_timeout(200)
        btn = pg.locator('#fSib [data-v="step"]')
        if await btn.count(): await btn.click(); await pg.wait_for_timeout(200)
        opts = await pg.evaluate("[...document.querySelectorAll('#fSibPar option')].map(o => o.value)")
        check('Sibling > Step offers neither John nor Walt', JOHN not in opts and WALT not in opts, opts)
        await pg.set_viewport_size({'width': 360, 'height': 740})
        await pg.evaluate("closePanel && closePanel()"); await pg.wait_for_timeout(300)
        check('no page errors (Chris)', not errs, errs)
        await b.close()
    print(f"\n{'ALL PASSED' if not fails else str(len(fails)) + ' FAILED'}")
    if fails: raise SystemExit(1)
asyncio.run(main())
