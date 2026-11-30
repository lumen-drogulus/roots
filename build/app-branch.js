/* =====================================================================
 * A whole family, as a list (Jonny, 2026-11-29). One family at a time, in one column you scroll: a person, a line
 * for each partner ("With John Borders, divorced"), that couple's children under it, and each child's own household
 * inside theirs. It only ever grows downward, so a big branch reads on a phone without dragging a tree sideways.
 * Built in the page from the tree the API already sends for this viewer, so privacy is the server's, as everywhere.
 * Open it from the Show menu, or from "See Beverly's whole family" on a card.
 * ===================================================================== */
const branchEl = document.createElement('div');
branchEl.id = 'branch'; branchEl.hidden = true;
document.body.appendChild(branchEl);
const BR = { root: null, folded: new Set(), prev: 'tree', q: '' };

const brKids = id => childrenOf(id).filter(k => G.people.has(k)).map((k, i) => [k, i])
  .sort((a, b) => (parseInt(String(P(a[0]).born || '').replace(/\D/g, '')) || 9999) - (parseInt(String(P(b[0]).born || '').replace(/\D/g, '')) || 9999) || a[1] - b[1]).map(x => x[0]);
const brHasFamily = id => partnersOf(id).length > 0 || childrenOf(id).length > 0;
function brCount(id, seen = new Set([id])) {
  let n = 0;
  partnersOf(id).forEach(pt => { if (!seen.has(pt.id)) { seen.add(pt.id); n++; } });
  childrenOf(id).forEach(k => { if (!seen.has(k)) { seen.add(k); n += 1 + brCount(k, seen); } });
  return n;
}
// The tops of families: people with no parents on the tree (or only Unknowns) who have children, biggest first.
function brHeads() {
  const out = [];
  for (const p of G.people.values()) {
    if (p.placeholder || !childrenOf(p.id).length) continue;
    if (treeParents(p.id).some(x => !P(x).placeholder)) continue;
    // a couple counts once: skip the partner who is also a head and shares the children
    const mate = partnersOf(p.id).map(x => x.id).find(x => out.some(o => o.id === x) && childrenOf(x).some(k => childrenOf(p.id).includes(k)));
    if (mate) continue;
    out.push({ id: p.id, n: brCount(p.id) });
  }
  // biggest first, and leave out a family already inside a bigger one (John Borders' children are all in the Elliotts')
  out.sort((a, b) => b.n - a.n);
  const covered = new Set();
  return out.filter(h => { const d = brDesc(h.id); const fresh = [...d].some(x => !covered.has(x)); d.forEach(x => covered.add(x)); return fresh; });
}
function brDesc(id, s = new Set()) { childrenOf(id).forEach(k => { if (!s.has(k)) { s.add(k); brDesc(k, s); } }); return s; }
const poss = n => /s$/i.test(n) ? n + "'" : n + "'s";
function brTitle(id) {
  const p = P(id);
  const mate = partnersOf(id).map(x => x.id).find(x => !P(x).placeholder && P(x).first && P(x).first !== 'Unknown' && !treeParents(x).some(y => !P(y).placeholder) && childrenOf(x).some(k => childrenOf(id).includes(k)));
  if (mate && p.first && p.first !== 'Unknown' && !treeParents(id).some(y => !P(y).placeholder)) {
    const m = P(mate), [a, b] = m.sex === 'male' && p.sex !== 'male' ? [m, p] : [p, m], last = a.last || b.last;
    return poss(`${a.first} & ${b.first}${last ? ' ' + last : ''}`) + ' family';
  }
  return poss(cardName(p)) + ' family';
}
// The default branch: the family the person in the middle belongs to that reaches furthest.
function brDefault() {
  const heads = brHeads(), mine = new Set([STATE.focus, ...ancestorsSet(STATE.focus, 12)]);
  const fam = heads.find(h => mine.has(h.id) || partnersOf(h.id).some(x => mine.has(x.id)));
  return (fam || heads[0] || {}).id || STATE.focus;
}
const PT_WORD = { married: 'married', divorced: 'divorced', former: 'former partners', widowed: 'widowed', partner: 'partners' };
const PT_LEAD = { married: 'Married to', divorced: 'Divorced from', former: 'Former partner of', widowed: 'Widowed; married to', partner: 'Partner of' };

function brCard(id, extra = '') {
  const p = P(id), living = isLiving(p);
  const sub = [STATE.viewer ? relation(id) : '', years(p)].filter(Boolean).join(' · ');
  return `<button class="bcard${p.placeholder ? ' ph' : ''}${p.pending || p.edits ? ' pend' : ''}" data-bp="${esc(id)}">
    <span class="av${living || p.placeholder ? '' : ' dec'}">${esc(initials(p))}</span>
    <span class="bt"><b>${esc(cardName(p))}</b>${sub ? `<small>${esc(sub)}</small>` : ''}${extra}</span></button>`;
}
function renderBranch(toTop) {
  if (STATE.view !== 'branch') return;
  if (!BR.root || !G.people.has(BR.root)) BR.root = brDefault();
  branchEl.style.paddingTop = (photosTop() + 12) + 'px';
  const shown = new Set(); let maxD = 0;
  const house = (id, d) => {
    shown.add(id); maxD = Math.max(maxD, d);
    const folded = BR.folded.has(id);
    const count = brCount(id);
    let h = `<section class="bhouse d${d % 2}"><div class="brow">${brCard(id)}${count ? `<button class="bfold" data-fold="${esc(id)}" aria-expanded="${!folded}">${folded ? 'Show ' + count : 'Fold'}</button>` : ''}</div>`;
    if (folded) return h + '</section>';
    const kids = brKids(id), groups = new Map();
    const pts = [...partnersOf(id)].sort((a, b) => isFormer(a.sub) - isFormer(b.sub));
    pts.forEach(pt => groups.set(pt.id, []));
    kids.forEach(k => { const o = treeParents(k).find(x => x !== id); const key = o === undefined ? '' : o; if (!groups.has(key)) groups.set(key, []); groups.get(key).push(k); });
    // couples with children first, in partner order; partnerships with no children after
    for (const [o, list] of [...groups].sort((a, b) => !a[1].length - !b[1].length)) {
      const pt = pts.find(x => x.id === o), kind = pt ? pt.sub : '';
      if (o) shown.add(o);
      const who = o ? `<button class="bname" data-bp="${esc(o)}">${esc(cardName(P(o)))}</button>` : '';
      h += `<div class="bunion"><span class="rings" aria-hidden="true"></span><span>${
        !o ? 'Other parent not on the tree yet'
        : !list.length ? `${PT_LEAD[kind] || 'With'} ${who}`
        : `With ${who}${PT_WORD[kind] ? ' · ' + PT_WORD[kind] : ''}`}</span></div>`;
      // a direct step link to this couple's other children (Jerry Leon to Debby, Rhonda and Barbara)
      const steps = o ? kids.filter(k => !list.includes(k) && pcKind(o, k) === 'step') : [];
      if (steps.length) {
        const s = P(o).sex, word = s === 'male' ? 'stepfather' : s === 'female' ? 'stepmother' : 'step-parent';
        const names = steps.map(k => (P(k).nicknames || '').split(',')[0].trim() || P(k).first || 'Unknown');
        h += `<p class="bnote">Also ${word} to ${names.length > 1 ? names.slice(0, -1).join(', ') + ' and ' + names[names.length - 1] : names[0]}</p>`;
      }
      for (const k of list) {
        if (shown.has(k)) { h += `<div class="brow leaf">${brCard(k, '<em>Also shown above</em>')}</div>`; continue; }
        if (brHasFamily(k)) h += house(k, d + 1);
        else { shown.add(k); maxD = Math.max(maxD, d + 1); h += `<div class="brow leaf">${brCard(k)}</div>`; }
      }
    }
    return h + '</section>';
  };
  const tree = house(BR.root, 0);
  const heads = brHeads().slice(0, 8);
  if (!heads.some(h => h.id === BR.root)) heads.push({ id: BR.root, n: brCount(BR.root) });
  const q = BR.q.trim().toLowerCase();
  const found = q.length >= 2 ? [...G.people.values()].filter(p => !p.placeholder && childrenOf(p.id).length && nameMatches(p, q)).slice(0, 6) : [];
  branchEl.innerHTML = `<div class="bwrap">
    <div class="bhead">
      <button class="bback" id="brBack">${ICON_BACK}<span>Back to the ${BR.prev === 'wheel' ? 'wheel' : 'tree'}</span></button>
      <h1>${esc(brTitle(BR.root))}</h1>
      <p class="sub">${shown.size} ${shown.size === 1 ? 'person' : 'people'} across ${maxD + 1} ${maxD ? 'generations' : 'generation'}. Tap anyone for their story. <b>Fold</b> closes a household.</p>
    </div>
    <div class="bpick"><span class="lab">Whose family?</span>
      <div class="chips">${heads.map(h => `<button class="chip${h.id === BR.root ? ' on' : ''}" data-broot="${esc(h.id)}" aria-pressed="${h.id === BR.root}">${esc(brTitle(h.id).replace(/'s? family$/, ''))}</button>`).join('')}</div>
      <input id="brQ" type="search" placeholder="Or find someone: type a name" value="${esc(BR.q)}" autocomplete="off">
      ${found.length ? `<div class="bfound">${found.map(p => `<button class="pick" data-broot="${esc(p.id)}">${listName(p)}</button>`).join('')}</div>` : q.length >= 2 ? '<p class="bnote">No one by that name with children on the tree.</p>' : ''}
    </div>
    <div class="btree">${tree}</div>
  </div>`;
  if (toTop) branchEl.scrollTop = 0;
  const qi = $('#brQ');
  qi.oninput = () => { const pos = qi.selectionStart; BR.q = qi.value; renderBranch(); const n = $('#brQ'); n.focus(); try { n.setSelectionRange(pos, pos); } catch (e) {} };
  $('#brBack').onclick = () => setView(BR.prev === 'wheel' ? 'wheel' : 'tree');
}
branchEl.addEventListener('click', e => {
  const f = e.target.closest('[data-fold]');
  if (f) { const id = f.dataset.fold; if (BR.folded.has(id)) BR.folded.delete(id); else BR.folded.add(id); renderBranch(); return; }
  const r = e.target.closest('[data-broot]');
  if (r) { BR.root = r.dataset.broot; BR.folded.clear(); BR.q = ''; renderBranch(true); return; }
  const p = e.target.closest('[data-bp]');
  if (p && G.people.has(p.dataset.bp)) openPerson(p.dataset.bp);
});
function openBranch(root) {
  closePanel();
  BR.root = root && G.people.has(root) ? root : brDefault();
  BR.folded.clear(); BR.q = '';
  if (STATE.view === 'branch') return renderBranch(true);
  setView('branch');
}

// The view: a fourth page beside Tree, Wheel and Photos, reached from the Show menu or a card.
const renderBeforeBranch = render;
render = function (opts = {}) { return STATE.view === 'branch' ? renderBranch() : renderBeforeBranch(opts); };
const setViewBeforeBranch = setView;
setView = function (v) {
  if (v === STATE.view) return;
  if (v === 'branch') {
    BR.prev = STATE.view === 'wheel' ? 'wheel' : 'tree';
    if (STATE.view === 'tree') clearTree();
    wheelEl.hidden = true; photosEl.hidden = true;
    STATE.view = 'branch';
    document.body.classList.remove('wheelmode', 'photomode');
    document.body.classList.add('branchmode');
    ['#btnViewTree', '#btnViewWheel', '#btnViewPhotos'].forEach(s => $(s).setAttribute('aria-pressed', 'false'));
    branchEl.hidden = false;
    return renderBranch(true);
  }
  if (STATE.view === 'branch') { branchEl.hidden = true; document.body.classList.remove('branchmode'); }
  setViewBeforeBranch(v);
};
addEventListener('resize', () => { if (STATE.view === 'branch') branchEl.style.paddingTop = (photosTop() + 12) + 'px'; });

// The card's way in, under How are we related?, for anyone with children.
function branchButtonHTML(id) {
  if (!G.people.has(id) || P(id).placeholder || !childrenOf(id).length) return '';
  const n = brCount(id) + 1, first = P(id).first || 'their';
  return `<button class="relbtn" id="pBranch" data-id="${esc(id)}"><span class="ic">${ICON_LIST}</span><span class="tx"><b>See ${esc(first)}'s whole family</b><small>${n} ${n === 1 ? 'person' : 'people'}, as a list you scroll</small></span>${ICON_CHEV}</button>`;
}
const ICON_LIST = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><rect x="3" y="4" width="18" height="5" rx="1.5"/><rect x="7" y="11" width="14" height="4" rx="1.5"/><rect x="7" y="17" width="14" height="4" rx="1.5"/></svg>';
panel.addEventListener('click', e => { const b = e.target.closest('#pBranch'); if (b) openBranch(b.dataset.id); });

// The Show menu's way in, under the four levels.
const renderLevelMenuBeforeBranch = renderLevelMenu;
renderLevelMenu = function () {
  renderLevelMenuBeforeBranch();
  levelMenu.insertAdjacentHTML('beforeend', `<div class="lmsep" role="separator"></div><button type="button" role="menuitem" data-branchmenu>${ICON_LIST}A whole family, as a list</button>`);
};
levelMenu.addEventListener('click', e => { if (e.target.closest('[data-branchmenu]')) { closeLevelMenu(); openBranch(null); } });
