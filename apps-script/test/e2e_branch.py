"""A whole family, as a list (Jonny, 2026-11-29, v1.37): the Show menu's way in and the card's, the default family,
the Whose family? chips and search, each household inside its parent's with its partner lines, a direct step link's
note, Fold and Show N, a card opening from the list, See them on the tree, Back, a phone with nothing wider than the
screen, and no page errors. Made-up family only.
Needs a fresh apps-script/test/server.js and the site (see e2e.py). Ports from API_PORT / SITE_PORT, default 8787 / 8000.
Run: python3 apps-script/test/e2e_branch.py"""
import asyncio, json, os, urllib.request
from playwright.async_api import async_playwright
API = 'http://localhost:' + os.environ.get('API_PORT', '8787'); SITE = 'http://127.0.0.1:' + os.environ.get('SITE_PORT', '8000')
def post(body):
    r = urllib.request.Request(API, data=json.dumps(body).encode(), headers={'Content-Type': 'text/plain'}); return json.loads(urllib.request.urlopen(r).read())
KEY = urllib.request.urlopen(API + '/__key').read().decode()
OWNER = 'ownertokenownertokenowner'
def person(ref, first, last, living='living', sex=''):
    return {'kind': 'person', 'ref': 'new:' + ref, 'data': {'first_name': first, 'birth_surname': last, 'living': living, 'sex': sex}}
def pc(a, b, sub='biological'): return {'kind': 'relationship', 'type': 'parent_child', 'a': 'new:' + a, 'b': 'new:' + b, 'subtype': sub}
def pt(a, b, sub='married'): return {'kind': 'relationship', 'type': 'partner', 'a': 'new:' + a, 'b': 'new:' + b, 'subtype': sub}
items = [
  person('me', 'Vic', 'Viewer', sex='male'), person('mom', 'Dot', 'Viewer', 'deceased', 'female'), person('dad', 'Al', 'Viewer', sex='male'),
  person('gm', 'Bev', 'Root', 'deceased', 'female'), person('gf', 'Joe', 'Root', 'deceased', 'male'), person('sg', 'Jed', 'Step', 'deceased', 'male'),
  person('aunt', 'Barb', 'Root', 'deceased', 'female'), person('unc', 'Tom', 'Wed', 'deceased', 'male'), person('cz', 'Ty', 'Wed'),
  person('half', 'Cal', 'Step', sex='male'), person('sd', 'Dan', 'Second', sex='male'),
  pc('mom', 'me'), pc('dad', 'me'), pt('mom', 'dad', 'divorced'), pt('mom', 'sd'),
  pc('gm', 'mom'), pc('gf', 'mom'), pc('gm', 'aunt'), pc('gf', 'aunt'), pt('gm', 'gf', 'divorced'), pt('gm', 'sg', 'divorced'),
  pc('gm', 'half'), pc('sg', 'half'), pc('sg', 'mom', 'step'), pc('sg', 'aunt', 'step'),
  pt('aunt', 'unc'), pc('aunt', 'cz'), pc('unc', 'cz'),
  {'kind': 'claim', 'person': 'new:me'}]
r = post({'action': 'submit', 'token': OWNER, 'key': KEY, 'items': items})
assert r['ok'], r
I = r['ids']; ME, MOM, GM, GF, AUNT, HALF = (I['new:' + k] for k in ('me', 'mom', 'gm', 'gf', 'aunt', 'half'))
fails = []
def check(n, ok, info=''):
    print(('  ok  ' if ok else '  FAIL ') + n + ('' if ok else '  ' + str(info)))
    if not ok: fails.append(n)

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
        for w, h, tag in [(390, 800, 'phone'), (1280, 860, 'desktop')]:
            c = await b.new_context(viewport={'width': w, 'height': h})
            await c.add_init_script(f"if (!localStorage.getItem('roots_token')) localStorage.setItem('roots_token','{OWNER}');localStorage.setItem('roots_intro_seen','1');localStorage.setItem('roots_notrack','1');")
            pg = await c.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto(f'{SITE}/index.html?api={API}'); await pg.wait_for_timeout(2500)
            await pg.click('#btnAll'); await pg.wait_for_timeout(200)
            check(f'{tag}: the Show menu has the list', await pg.locator('[data-branchmenu]').count() == 1)
            await pg.click('[data-branchmenu]'); await pg.wait_for_timeout(400)
            check(f'{tag}: the list opens', await pg.evaluate("STATE.view === 'branch' && !document.querySelector('#branch').hidden && document.querySelector('#stage').offsetParent === null"))
            t = await pg.inner_text('.bhead h1')
            check(f'{tag}: opens on the viewer\'s biggest family, a couple named together', t == "Joe & Bev Root's family", t)
            sub = await pg.inner_text('.bhead .sub')
            check(f'{tag}: counts people and generations', sub.startswith('11 people across 3 generations'), sub)
            body = await pg.inner_text('.btree')
            check(f'{tag}: a divorced couple with children', 'With Joe Root · divorced' in body, body[:300])
            check(f'{tag}: the second marriage and its child', 'With Jed Step · divorced' in body and 'Cal Step' in body)
            check(f'{tag}: a direct step link reads as a note', 'Also stepfather to Dot and Barb' in body, body)
            check(f'{tag}: a marriage with no children', 'Married to Dan Second' in body)
            check(f'{tag}: households nest', await pg.evaluate(f"!!document.querySelector('.bhouse .bhouse [data-bp=\"{ME}\"]') && !!document.querySelector('.bhouse .bhouse [data-bp=\"{I['new:cz']}\"]')"))
            check(f'{tag}: relationship words on the cards', 'Grandmother' in body and 'Aunt' in body and 'You' in body)
            await pg.click(f'[data-fold="{MOM}"]'); await pg.wait_for_timeout(150)
            ft = await pg.inner_text(f'[data-fold="{MOM}"]')
            check(f'{tag}: Fold closes a household and says how many', ft == 'Show 3' and await pg.locator(f'.bcard[data-bp="{ME}"]').count() == 0, ft)
            await pg.click(f'[data-fold="{MOM}"]'); await pg.wait_for_timeout(150)
            check(f'{tag}: Show opens it again', await pg.locator(f'.bcard[data-bp="{ME}"]').count() == 1)
            if tag == 'phone':
                check('phone: nothing wider than the screen', await pg.evaluate("document.querySelector('#branch').scrollWidth <= innerWidth + 1"), await pg.evaluate("document.querySelector('#branch').scrollWidth"))
                check('phone: Fold is a 44 px target', await pg.evaluate("document.querySelector('.bfold').getBoundingClientRect().height >= 44"))
            await pg.fill('#brQ', 'barb'); await pg.wait_for_timeout(200)
            await pg.click(f'.bfound [data-broot="{AUNT}"]'); await pg.wait_for_timeout(200)
            t = await pg.inner_text('.bhead h1')
            check(f'{tag}: search picks anyone with children', t == "Barb Root's family", t)
            chips = await pg.eval_on_selector_all('.bpick .chip', 'els => els.map(e => e.textContent)')
            check(f'{tag}: a family inside a bigger one is not its own chip', chips == ['Joe & Bev Root', 'Barb Root'], chips)
            await pg.click(f'.bcard[data-bp="{AUNT}"]'); await pg.wait_for_timeout(400)
            check(f'{tag}: a card opens from the list', await pg.evaluate("document.querySelector('#panel').classList.contains('on')"))
            ct = await pg.inner_text('#pCenter')
            check(f'{tag}: its button says See on the tree', ct == 'See Barb on the tree', ct)
            await pg.click('#pCenter'); await pg.wait_for_timeout(1200)
            check(f'{tag}: and goes there', await pg.evaluate(f"STATE.view === 'tree' && STATE.focus === '{AUNT}' && document.querySelector('#branch').hidden && document.querySelectorAll('#nodes .card').length > 3"))
            await pg.evaluate(f"openPerson('{GM}')"); await pg.wait_for_timeout(300)
            bt = await pg.inner_text('#pBranch')
            check(f'{tag}: a card offers her whole family', bt.startswith("See Bev's whole family") and '11 people' in bt, bt)
            await pg.click('#pBranch'); await pg.wait_for_timeout(400)
            check(f'{tag}: which opens on her', await pg.evaluate(f"BR.root === '{GM}'"))
            await pg.click('#brBack'); await pg.wait_for_timeout(900)
            check(f'{tag}: Back returns to the tree', await pg.evaluate("STATE.view === 'tree' && document.querySelectorAll('#nodes .card').length > 3"))
            await pg.click('#btnViewWheel'); await pg.wait_for_timeout(500)
            await pg.evaluate(f"openPerson('{GM}')"); await pg.wait_for_timeout(300); await pg.click('#pBranch'); await pg.wait_for_timeout(300)
            await pg.click('#brBack'); await pg.wait_for_timeout(600)
            check(f'{tag}: from the wheel, Back returns to the wheel', await pg.evaluate("STATE.view === 'wheel'"))
            await pg.click('#btnViewTree'); await pg.wait_for_timeout(500)
            check(f'{tag}: no page errors', not errs, errs[:3])
            await c.close()
        await b.close()
asyncio.run(main())
print('ALL PASSED' if not fails else f'{len(fails)} FAILED: ' + ', '.join(fails)); raise SystemExit(1 if fails else 0)
