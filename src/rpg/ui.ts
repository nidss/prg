import { JOBS } from './jobs';
import { ASK, CLAIMS, ITEMS, LIFE, MOBS, PEOPLE, QUESTS, HEROES, RARITY, xpFor, type Ask, type Quest } from './data';
import { MobUnit, Npc, type Game, type Save, type Stack } from './game';
import { ARENA, PORTAL, mapPicture, toMap, zone } from './world';
import { ZONES, zoneOf } from './zones';
import { drop, newId, saves, toFile, type Saved } from './saves';
import { choose, lang, other, tr } from './lang';
import { sfx, toggleMute } from '../sfx';
import { parseGithub } from '../state';

const esc = (s: string) => s.replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const $ = <T extends HTMLElement>(q: string, from: ParentNode = document) => from.querySelector<T>(q)!;
const shuffle = <T>(a: T[]) => { for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
const POTIONS = [['potion_hp', '5'], ['potion_mp', '6'], ['warp', '7']];
const icon = (id: string) => `assets/rpg/${ITEMS[id]?.model ?? id}.png`;
/** An item's picture, recoloured the way its model is. */
const pic = (id: string, alt = '') => { const t = ITEMS[id].tint; return `<img src="${icon(id)}" alt="${alt}"${t ? ` style="filter:hue-rotate(${t.hue}deg) saturate(${t.sat}) brightness(${t.light})"` : ''}>`; };

const when = new Intl.DateTimeFormat(lang === 'th' ? 'th-TH' : 'en-GB', { day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' });
/** What to know about a save: whose, how far, where and when. */
export const about = (s: Saved, face: string) => `<img src="${face}" alt=""><span><b>${esc(s.data.name)} <em>${tr('Level {0}', s.data.level)}</em></b><small>${zoneOf(s.data.zone ?? 'golang').name}, ${tr('quests done: {0}', Object.values(s.data.quests).filter((q) => q.done).length)}</small><small>${when.format(s.time)}${s.auto ? `, ${tr('autosave')}` : ''}</small></span>`;

export class UI {
  game!: Game;
  private readonly root = $('#hud');
  private readonly names = $('#names');
  /** Pictures of faces, made by the renderer. */
  face: (who: string) => string = () => '';
  /** Picture of the hero in a save. */
  portrait: (s: Save) => string = () => '';
  private readonly plates = new Map<object, HTMLElement>();
  /** Stands for the bars at the hero's feet among the plates. */
  private readonly vitals = {};
  private open = '';
  private zoom = 1;
  private asked: Ask[] = [];
  private place = '';
  readonly quiet = { sound: false };

  build() {
    this.root.innerHTML = `
      <section class="me"><button class="mug" data-do="bag" aria-label="${tr('Bag')}"><img alt=""></button><b class="lv"></b><div><h2></h2><div class="bar hp"><i></i><span></span></div><div class="bar mp"><i></i><span></span></div><div class="boons"></div></div></section>
      <section class="foe" hidden><img alt=""><div><h2></h2><div class="bar hp"><i></i><span></span></div></div></section>
      <section class="mini"><canvas width="360" height="360"></canvas><h3></h3><nav><button data-do="map" title="M">${tr('Map')}</button><button data-do="log" title="J">${tr('Quests')}</button><button data-do="save" title="K">${tr('Save')}</button><button data-do="help" title="H">${tr('Help')}</button><button data-do="lang" lang="${other.id}" title="${other.name}">${other.id === 'th' ? 'ไทย' : 'EN'}</button></nav></section>
      <section class="track"></section>
      <section class="chat" aria-live="off"></section>
      <section class="low"><div class="skills">${[0, 1, 2, 3].map((i) => `<button class="slot skill" data-skill="${i}"><svg viewBox="0 0 24 24" fill="currentColor"></svg><kbd>${i + 1}</kbd><em></em><s></s></button>`).join('')}
        ${POTIONS.map(([id, k]) => `<button class="slot" data-quick="${id}" data-tip="${id},0" aria-label="${ITEMS[id].name}"><img src="${icon(id)}" alt=""><kbd>${k}</kbd><u></u><s></s></button>`).join('')}
        <button class="slot bagbtn" data-do="bag" title="${tr('Bag')}"><img src="${icon('chest')}" alt=""><kbd>B</kbd></button></div><div class="exp"><i></i><span></span></div></section>
      <button class="hint" hidden></button><button class="hit" aria-label="${tr('Attack')}"></button><div class="stick" hidden><i></i></div>
      <div class="toasts" role="status"></div><div class="loots"></div><div class="banner" hidden></div><div class="red"></div><div class="tip" hidden></div><div class="panel" hidden></div>`;
    this.root.addEventListener('click', (e) => this.click(e));
    this.root.addEventListener('pointermove', (e) => this.hover(e));
    this.root.addEventListener('pointerleave', () => { $('.tip').hidden = true; });
    this.root.addEventListener('contextmenu', (e) => { e.preventDefault(); const c = (e.target as HTMLElement).closest<HTMLElement>('[data-bag]'); if (c && this.open === 'shop') this.sell(Number(c.dataset.bag)); });
    this.root.addEventListener('submit', (e) => this.submit(e));
    $('.mini canvas').addEventListener('wheel', (e) => { e.preventDefault(); this.zoom = Math.min(2.2, Math.max(0.6, this.zoom * (e.deltaY > 0 ? 0.9 : 1.1))); }, { passive: false });
    this.refresh();
  }
  get busy() { return this.open !== ''; }
  /** Panels the game waits for. */
  private get stopsGame() { return ['quiz', 'claim', 'fallen'].includes(this.open); }

  // --- short messages -------------------------------------------------------------------------------------
  toast(t: string, kind = '') { for (const o of document.querySelectorAll('.toasts p')) if (o.textContent === t) o.remove(); const e = document.createElement('p'); e.className = kind; e.textContent = t; const box = $('.toasts'); box.append(e); while (box.children.length > 3) box.firstChild!.remove(); setTimeout(() => e.remove(), 2400); }
  loot(s: Stack) { const it = ITEMS[s.id], e = document.createElement('p'); e.style.setProperty('--r', RARITY[s.r].color); e.innerHTML = `${pic(s.id)}<span>${it.name}</span>`; const box = $('.loots'); box.append(e); while (box.children.length > 4) box.firstChild!.remove(); setTimeout(() => e.remove(), 3600); }
  banner(a: string, b: string) { const e = $('.banner'); e.hidden = true; void e.offsetWidth; e.innerHTML = `<b>${esc(a)}</b><span>${esc(b)}</span>`; e.hidden = false; e.onanimationend = (x) => { if (x.target === e) e.hidden = true; }; }
  log(t: string, kind = '', color = '') { this.line(`<p class="${kind}"${color ? ` style="color:${color}"` : ''}>${esc(t)}</p>`); }
  say(name: string, t: string) { this.line(`<p class="say"><i>BOT</i> <b>${esc(name)}:</b> ${esc(t)}</p>`); }
  private line(html: string) { const c = document.querySelector('.chat'); if (!c) return; c.insertAdjacentHTML('beforeend', html); while (c.children.length > 40) c.firstChild!.remove(); c.scrollTop = c.scrollHeight; }
  hurt() { const e = $('.red'); e.classList.remove('on'); void e.offsetWidth; e.classList.add('on'); }

  // --- drawn on every change ---------------------------------------------------------------------------------
  refresh() {
    if (!this.game || !document.querySelector('.me')) return;
    const { s } = this.game;
    $('.me h2').textContent = s.name; $('.me .lv').textContent = String(s.level);
    const mug = $<HTMLImageElement>('.me img'), f = this.face('me'); if (mug.src !== f) mug.src = f;
    for (const b of document.querySelectorAll<HTMLElement>('[data-quick]')) { const n = this.game.count(b.dataset.quick!); $('u', b).textContent = String(n); b.classList.toggle('off', !n); }
    for (const b of document.querySelectorAll<HTMLElement>('[data-skill]')) { const k = this.game.skills[Number(b.dataset.skill)]; if (b.dataset.id !== k.id) { b.dataset.id = k.id; b.style.setProperty('--c', k.color); b.ariaLabel = k.name; $('svg', b).innerHTML = k.icon; } b.classList.toggle('off', s.level < k.level); $('em', b).textContent = s.level < k.level ? 'Lv ' + k.level : ''; }
    const on = QUESTS.filter((q) => ['on', 'ready'].includes(this.game.status(q)));
    const next = QUESTS.find((q) => q.town === zone.id && this.game.status(q) === 'open'), on2 = this.game.onward;
    on.sort((a, b) => Number(b.town === zone.id) - Number(a.town === zone.id));
    $('.track').innerHTML = on.length || next || on2 ? `<h3>${tr('Quests')}</h3>` + on.map((q) => { const r = this.game.status(q) === 'ready'; return `<button data-follow="${q.id}" class="${r ? 'ready' : ''}"><b>${q.name}${q.town === zone.id ? '' : ` <small>${zoneOf(q.town).name}</small>`}</b>${r ? `<span>${tr('Return to {0}', this.who(q.to ?? q.from))}</span>` : q.goals.map((g, i) => `<span>${g.text}${g.n > 1 && g.kind !== 'quiz' ? ` <em>${s.quests[q.id].got[i]}/${g.n}</em>` : ''}</span>`).join('')}</button>`; }).join('')
      + (on.length < 2 && next ? `<button data-visit="${next.from}" class="new"><b>! ${tr('New quest')}</b><span>${tr('Talk to {0}', this.who(next.from))}</span></button>` : '') + (on2 && !next ? `<button data-do="gate" class="new"><b>${tr('Next town: {0}', on2.name)}</b><span>${this.game.open(on2) ? tr('Take the portal in town') : tr('Reach level {0} to travel there', on2.level[0] - 1)}</span></button>` : '') : '';
    if (this.open === 'bag') this.bag(); if (this.open === 'shop') this.shop(); if (this.open === 'log') this.questLog();
  }
  private who(id: string) { return PEOPLE.find((n) => n.id === id)!.name; }

  // --- drawn on every frame ------------------------------------------------------------------------------------
  frame(project: (u: { x: number; y: number; z: number }) => [number, number, number]) {
    const g = this.game, { s, me } = g, t = g.stats;
    const bar = (q: string, v: number, max: number, text = `${Math.ceil(v)} / ${max}`) => { const e = $(q); $('i', e).style.transform = `scaleX(${Math.min(1, Math.max(0, v / max))})`; const l = $('span', e); if (l.textContent !== text) l.textContent = text; };
    bar('.me .hp', s.hp, t.hp); bar('.me .mp', s.mp, t.mp); const need = xpFor(s.level); bar('.exp', s.xp, need, `EXP ${s.xp} / ${need}`);
    for (const b of document.querySelectorAll<HTMLElement>('[data-skill]')) { const k = g.skills[Number(b.dataset.skill)], c = g.cool[k.id] ?? 0; $('s', b).style.height = (c / k.cd) * 100 + '%'; if (s.level >= k.level) { const e = $('em', b), x = c > 0 ? String(Math.ceil(c)) : ''; if (e.textContent !== x) e.textContent = x; b.classList.toggle('dry', s.mp < k.mp); } }
    for (const b of document.querySelectorAll<HTMLElement>('[data-quick] s')) b.style.height = (b.parentElement!.dataset.quick === 'warp' ? g.homing / 3 : (g.cool.potion ?? 0) / 1.5) * 100 + '%';
    const boons = ([['guard', '#6fc4ff', g.boon.guardFor], ['haste', '#ff9a5c', g.boon.haste], ['hide', '#aab2f0', g.boon.hide], ['swift', '#6fe0c8', g.boon.swift]] as [string, string, number][]).filter((b) => b[2] > 0), row = $('.boons'), h = boons.map(([k, c, t]) => `<span style="--c:${c}">${tr({ guard: 'Shield', haste: 'Haste', hide: 'Unseen', swift: 'Fast' }[k]!)} ${k === 'guard' ? g.boon.guard : Math.ceil(t)}</span>`).join('') + (g.homing ? `<span style="--c:#7df0ff">${tr('Going home')} ${Math.ceil(g.homing)}</span>` : ''); if (row.innerHTML !== h) row.innerHTML = h;
    const foe = $('.foe'), m = g.target; foe.hidden = !m;
    if (m) { const h = m instanceof MobUnit ? `${m.spec.boss ? '☠ ' : ''}Lv ${m.spec.level}  ${m.name}` : m.name; if (foe.dataset.n !== h) { foe.dataset.n = h; $('h2', foe).textContent = h; $<HTMLImageElement>('img', foe).src = this.face(m instanceof MobUnit ? m.key : 'bot:' + m.name); foe.classList.toggle('boss', m instanceof MobUnit && !!m.spec.boss); } bar('.foe .hp', m.hp, m.max); foe.classList.toggle('shield', m instanceof MobUnit && m.shield); }
    this.plate(project); this.minimap();
    const n = me.dead || this.open ? null : g.near(), gate = !n && !me.dead && !this.open && g.atGate, hint = $('.hint'), label = n ? tr('Talk to {0}', n.name) : tr('Travel to another town'); hint.hidden = !n && !gate; if (!hint.hidden && hint.dataset.n !== label) { hint.dataset.n = label; hint.innerHTML = `<kbd>F</kbd> ${label}`; }
    if (g.started && g.place !== this.place) { this.place = g.place; $('.mini h3').textContent = this.place; if (!$('.banner').textContent || $('.banner').hidden) this.banner(this.place, this.about(this.place)); }
    g.paused = this.stopsGame;
  }

  private plate(project: (u: { x: number; y: number; z: number }) => [number, number, number]) {
    const g = this.game, eye = g.me.pos;
    const show = (key: object, x: number, y: number, z: number, make: () => string, tick?: (e: HTMLElement) => void) => {
      const [u, v, depth] = project({ x, y, z }); let e = this.plates.get(key);
      if (depth > 1 || u < -60 || v < -30 || u > innerWidth + 60 || v > innerHeight + 30) { if (e) e.hidden = true; return; }
      if (!e) { e = document.createElement('div'); e.innerHTML = make(); this.names.append(e); this.plates.set(key, e); }
      e.hidden = false; e.style.transform = `translate(${u.toFixed(1)}px,${v.toFixed(1)}px) translate(-50%,-100%)`; tick?.(e);
    };
    const hide = (key: object) => { const e = this.plates.get(key); if (e) e.hidden = true; };
    for (const m of g.mobs) { const near = Math.hypot(m.pos.x - eye.x, m.pos.z - eye.z), hot = m === g.target; if (m.dead || near > (hot ? 60 : 24)) { hide(m); continue; } show(m, m.pos.x, m.pos.y + m.tall + 0.25, m.pos.z, () => `<div class="tag mob"><span>Lv ${m.spec.level} ${m.name}</span><div class="bar hp"><i></i></div></div>`, (e) => { e.className = (hot ? 'hot ' : '') + (m.hp < m.max ? 'hurt' : ''); $('i', e).style.transform = `scaleX(${Math.max(0, m.hp / m.max)})`; }); }
    for (const n of g.npcs) { if (Math.hypot(n.pos.x - eye.x, n.pos.z - eye.z) > 55) { hide(n); continue; } show(n, n.pos.x, n.pos.y + 2.2, n.pos.z, () => `<div class="tag npc"><b></b><span>${n.name}</span><small>${n.who.job}</small></div>`, (e) => { const k = g.mark(n.who.id), b = $('b', e); if (b.textContent !== k) { b.textContent = k; b.className = k === '…' ? 'wait' : ''; } }); }
    for (const b of g.bots) { if (Math.hypot(b.pos.x - eye.x, b.pos.z - eye.z) > 34) { hide(b); continue; } show(b, b.pos.x, b.pos.y + 2.05, b.pos.z, () => `<div class="tag bot"><span><i>BOT</i> ${b.name}</span></div>`); }
    if (g.started) show(g.me, eye.x, eye.y + 2.2, eye.z, () => `<div class="tag you"><span>${esc(g.s.name)}</span></div>`);
    if (g.started) show(this.vitals, eye.x, eye.y - 0.15, eye.z, () => '<div class="vitals"><div class="bar hp"><i></i></div><div class="bar mp"><i></i></div></div>', (e) => {
      const t = g.stats, fill = (q: string, k: number) => { $(q + ' i', e).style.transform = `scaleX(${Math.min(1, Math.max(0, k))})`; }; fill('.hp', g.s.hp / t.hp); fill('.mp', g.s.mp / t.mp); $('.hp', e).classList.toggle('weak', g.s.hp > 0 && g.s.hp < t.hp * 0.3);
    });
    const live = new Set<object>(g.drops);
    for (const d of g.drops) if (d.item && Math.hypot(d.pos.x - eye.x, d.pos.z - eye.z) < 20) show(d, d.pos.x, d.pos.y + 1, d.pos.z, () => `<div class="tag drop" style="color:${RARITY[d.item!.r].color}">${ITEMS[d.item!.id].name}</div>`); else hide(d);
    for (const [k, e] of this.plates) if ('item' in k && !live.has(k)) { e.remove(); this.plates.delete(k); }
  }

  private dots(c: CanvasRenderingContext2D, at: (x: number, z: number) => [number, number], k: number) {
    const g = this.game, dot = (x: number, z: number, r: number, f: string) => { const [u, v] = at(x, z); c.beginPath(); c.arc(u, v, r * k, 0, 7); c.fillStyle = f; c.fill(); c.lineWidth = 1.2 * k; c.strokeStyle = '#20130c'; c.stroke(); };
    for (const m of g.mobs) if (!m.dead) dot(m.pos.x, m.pos.z, m.spec.boss ? 7 : 3.2, m.foe === g.me ? '#ff5a3c' : m.spec.boss ? '#ff2e2e' : '#e0675a');
    for (const b of g.bots) dot(b.pos.x, b.pos.z, 3.2, '#8fd0ff');
    for (const n of g.npcs) { dot(n.pos.x, n.pos.z, 4, '#ffd45c'); const m = g.mark(n.who.id); if (m === '!' || m === '?') { const [u, v] = at(n.pos.x, n.pos.z); c.font = `700 ${20 * k}px Kanit`; c.textAlign = 'center'; c.lineWidth = 4 * k; c.strokeStyle = '#20130c'; c.fillStyle = '#ffd45c'; c.strokeText(m, u, v - 6 * k); c.fillText(m, u, v - 6 * k); } }
    const [u, v] = at(g.me.pos.x, g.me.pos.z); c.save(); c.translate(u, v); c.rotate(Math.PI - g.me.face); c.beginPath(); c.moveTo(0, -10 * k); c.lineTo(7 * k, 8 * k); c.lineTo(0, 4 * k); c.lineTo(-7 * k, 8 * k); c.closePath(); c.fillStyle = '#fff'; c.fill(); c.lineWidth = 2 * k; c.strokeStyle = '#20130c'; c.stroke(); c.restore();
    if (g.path.length > 0) { const [a, b] = g.path[g.path.length - 1]; dot(a, b, 3, '#7dffa8'); }
  }
  private minimap() {
    const e = $<HTMLCanvasElement>('.mini canvas'), c = e.getContext('2d')!, p = this.game.me.pos, w = mapPicture.width, h = mapPicture.height, k = 3.4 * this.zoom * (360 / (w / 2)) * 0.5, [u, v] = toMap(p.x, p.z);
    c.fillStyle = '#' + zone.land.edge.map((q) => Math.round(q * 255).toString(16).padStart(2, '0')).join(''); c.fillRect(0, 0, 360, 360); c.drawImage(mapPicture, 180 - u * w * k, 180 - v * h * k, w * k, h * k);
    this.dots(c, (x, z) => { const [a, b] = toMap(x, z); return [180 + (a - u) * w * k, 180 + (b - v) * h * k]; }, 1.7);
  }

  // --- panels ------------------------------------------------------------------------------------------------------
  private panel(id: string, title: string, body: string, close = true) {
    const p = $('.panel'); this.open = id; p.className = 'panel ' + id; p.hidden = false; $('.tip').hidden = true;
    p.innerHTML = `<div class="box" role="dialog" aria-label="${esc(title)}">${title ? `<header><h1>${esc(title)}</h1>${close ? `<button class="x" data-do="close" aria-label="${tr('Close')}">✕</button>` : ''}</header>` : ''}${body}</div>`;
  }
  close() { if (['claim', 'fallen'].includes(this.open)) return; this.open = ''; $('.panel').hidden = true; $('.panel').className = 'panel'; $('.panel').innerHTML = ''; $('.tip').hidden = true; }
  toggle(id: string) { if (this.stopsGame) return; if (this.open === id) return this.close(); sfx('click'); if (id === 'bag') this.bag(); if (id === 'map') this.bigMap(); if (id === 'log') this.questLog(); if (id === 'help') this.help(); if (id === 'travel') this.travel(); if (id === 'save') this.saves(); }

  private cell(s: Stack | null, data: string, extra = '') { return s ? `<button class="slot item" ${data} data-tip="${s.id},${s.r}" style="--r:${RARITY[s.r].color}">${pic(s.id, ITEMS[s.id].name)}${s.n > 1 ? `<u>${s.n}</u>` : ''}${extra}</button>` : `<span class="slot empty"></span>`; }
  private bagGrid() { return `<div class="grid">${this.game.s.bag.map((b, i) => this.cell(b, `data-bag="${i}"`)).join('')}</div>`; }
  private bag() {
    const { s, stats: t } = this.game;
    this.panel('bag', tr('Bag'), `<div class="two"><div class="doll"><img src="${this.face('full')}" alt=""><div class="worn">${this.cell(s.weapon, 'data-worn')}${this.cell(s.suit, 'data-worn')}</div>
      <dl><dt>${tr('Attack')}</dt><dd>${t.atk}</dd><dt>${tr('Defence')}</dt><dd>${t.def}</dd><dt>${tr('Health')}</dt><dd>${t.hp}</dd><dt>${tr('Mana')}</dt><dd>${t.mp}</dd></dl><p class="trait"><b>${tr(HEROES.find((h) => h.id === s.job)!.name)}: ${JOBS[s.job].trait.name}</b> ${JOBS[s.job].trait.text}</p></div><div>${this.bagGrid()}<p class="gold"><img src="${icon('coins')}" alt="">${tr('{0} gold', s.gold)}</p><small>${tr('Click to wear or use.')}</small></div></div>`);
  }
  /** What this town sells, then the best of the towns before it. */
  private get stock() { const i = ZONES.findIndex((z) => z.id === zone.id), own = LIFE[zone.id].stock, last = i > 0 ? LIFE[ZONES[i - 1].id].stock : []; return [...new Set(['potion_hp', 'potion_mp', 'elixir', 'warp', ...own, ...last])]; }
  private worth(s: Stack) { return Math.max(1, Math.round(ITEMS[s.id].price * 0.4 * RARITY[s.r].k)); }
  private shop() {
    const { s } = this.game;
    this.panel('shop', LIFE[zone.id].shop, `<div class="two"><div class="wares">${this.stock.map((id) => `<button data-buy="${id}" data-tip="${id},0" ${s.gold < ITEMS[id].price ? 'class="off"' : ''}>${pic(id)}<b>${ITEMS[id].name}</b><span>${tr('{0} g', ITEMS[id].price)}</span></button>`).join('')}</div><div>${this.bagGrid()}<p class="gold"><img src="${icon('coins')}" alt="">${tr('{0} gold', s.gold)}</p><small>${tr('Click your items to sell them.')}</small></div></div>`);
  }
  private buy(id: string) { const g = this.game, it = ITEMS[id]; if (g.s.gold < it.price) { sfx('no'); return this.toast(tr('Not enough gold'), 'bad'); } if (!g.give({ id, n: 1, r: 0 })) return this.toast(tr('Your bag is full'), 'bad'); g.s.gold -= it.price; sfx('coin'); this.refresh(); g.save(); }
  private sell(i: number) { const g = this.game, b = g.s.bag[i]; if (!b) return; g.s.gold += this.worth(b); if (b.n > 1) b.n--; else g.s.bag[i] = null; g.progress('none', ''); sfx('coin'); this.refresh(); g.save(); }

  private gifts(q: Quest) { return `<div class="gifts"><span>${q.xp} EXP</span><span>${tr('{0} gold', q.gold)}</span>${(q.items ?? []).map(([id, n, r]) => this.cell({ id, n, r: r ?? 0 }, 'data-gift')).join('')}</div>`; }
  private questLog() {
    const g = this.game, row = (q: Quest) => { const st = g.status(q); return `<li class="${st}"><h3>${q.name}<em>${st === 'done' ? tr('Done') : st === 'ready' ? tr('Ready') : st === 'on' ? tr('In progress') : `Lv ${q.level}`}</em></h3>${q.town === zone.id ? '' : `<small>${zoneOf(q.town).name}</small>`}<p>${q.text}</p>${st === 'done' ? '' : `<p class="goal">${q.goals.map((x, i) => `${x.text} ${st === 'on' || st === 'ready' ? `(${g.s.quests[q.id].got[i]}/${x.n})` : ''}`).join('<br>')}</p>${this.gifts(q)}${st === 'on' || st === 'ready' ? `<button class="go" data-follow="${q.id}">${tr('Go there')}</button>` : `<button class="go" data-visit="${q.from}">${tr('Find {0}', this.who(q.from))}</button>`}`}</li>`; };
    const by = (...st: string[]) => QUESTS.filter((q) => st.includes(g.status(q)) && (q.town === zone.id || st[0] === 'ready' || st[0] === 'on'));
    this.panel('log', tr('Quests'), `<ul>${[...by('ready'), ...by('on'), ...by('open'), ...by('done')].map(row).join('')}</ul>${by('locked').length ? `<small>${tr('{0} more quests in {1} open as you go on.', by('locked').length, zone.name)}</small>` : ''}`);
  }
  private bigMap() {
    const w = mapPicture.width, h = mapPicture.height; this.panel('map', tr('{0} and the North', zone.name), `<canvas width="${w * 2}" height="${h * 2}"></canvas><div class="row"><small>${tr('Click the map to walk there.')}</small><button class="go dull" data-do="travel">${tr('All towns')}</button></div>`);
    const e = $<HTMLCanvasElement>('.map canvas'), draw = () => {
      if (this.open !== 'map') return; const c = e.getContext('2d')!; c.drawImage(mapPicture, 0, 0, e.width, e.height);
      c.textAlign = 'center'; c.font = '700 30px Kanit'; c.lineWidth = 7; c.strokeStyle = '#20130ccc'; c.fillStyle = '#fff4e3'; for (const [t, x, z] of [[zone.name, 0, 16], [tr('Portal'), PORTAL.x, PORTAL.z + 6], [zone.places.meadow, 0, 9], [zone.places.west, -40, -64], [zone.places.east, 40, -67], [zone.places.ruin, ARENA.x * 0.8, -122]] as [string, number, number][]) { const [u, v] = toMap(x, z); c.strokeText(t, u * e.width, v * e.height); c.fillText(t, u * e.width, v * e.height); }
      this.dots(c, (x, z) => { const [u, v] = toMap(x, z); return [u * e.width, v * e.height]; }, 2.1); setTimeout(draw, 200);
    };
    draw();
    e.onclick = (x) => { const b = e.getBoundingClientRect(), a = toMap(0, 0), o = toMap(1, 1); const wx = ((x.clientX - b.left) / b.width - a[0]) / (o[0] - a[0]), wz = ((x.clientY - b.top) / b.height - a[1]) / (o[1] - a[1]); this.game.auto = false; if (this.game.go(wx, wz)) this.close(); else this.toast(tr('Cannot walk there'), 'bad'); };
  }
  /** Leaves for another town; set by the start code. */
  depart: (id: string) => Promise<void> = async () => {};
  /** Forget everything tied to the town just left. */
  forget() { for (const e of this.plates.values()) e.remove(); this.plates.clear(); this.asked = []; this.place = ''; $('.foe').dataset.n = ''; $('.hint').dataset.n = ''; }
  private about(place: string) {
    const [a, b, c, boss] = LIFE[zone.id].mobs.map((k) => MOBS[k]), p = zone.places, lv = (m: { level: number }) => tr('Level {0}: ', m.level);
    return place === zone.name ? zone.subject : place === p.meadow ? lv(a) + a.name : place === p.west ? lv(b) + b.name : place === p.east ? lv(c) + c.name : place === p.ruin ? tr('Boss: {0}', boss.name) : tr('The road north');
  }
  travel() {
    const g = this.game, near = g.atGate;
    this.panel('travel', tr('Ten towns'), `<ul>${ZONES.map((z) => {
      const all = QUESTS.filter((q) => q.town === z.id), done = all.filter((q) => g.status(q) === 'done').length, here = z.id === zone.id, open = g.open(z);
      return `<li class="${here ? 'here' : open ? '' : 'shut'}"><button data-${near || here ? 'town' : 'do'}="${near || here ? z.id : 'gate'}" ${open ? '' : 'aria-disabled="true"'}><img src="assets/rpg/town-${z.id}.webp" alt="" loading="lazy"><b>${z.name}</b><span>${z.topic}</span><em>${here ? tr('You are here') : open ? tr('Level {0} to {1}', ...z.level) : tr('Opens at level {0}', z.level[0] - 1)}</em><i>${tr('{0}/{1} quests', done, all.length)}</i></button></li>`;
    }).join('')}</ul><small>${near ? tr('Pick a town to step through.') : tr('Pick a town to walk to the portal first.')}</small>`);
  }
  private help() {
    const key = (...k: string[]) => k.map((x) => `<kbd>${x}</kbd>`).join('');
    this.panel('help', tr('How to play'), `<dl>${([['Move', '{0} or click the ground', key('W', 'A', 'S', 'D')], ['Look around', 'Drag with the right button or press {0}, wheel to zoom', key('Q', 'E')], ['Fight', 'Click a monster, or {0}. {1} next target', key('Space'), key('Tab')], ['Skills', '{0} to {1}', key('1'), key('4')], ['Potions', '{0}', key('5', '6')], ['Home Link', '{0} takes you back to town. Shops sell it and monsters drop it', key('7')], ['Talk', '{0} or click a person', key('F')], ['Panels', '{0} bag {1} quests {2} map {3} save', key('B'), key('J'), key('M'), key('K')], ['Quests', 'Click one on the right to walk there'], ['Travel', 'Use the portal in town to reach the other nine towns']] as string[][]).map(([a, b, ...k]) => `<dt>${tr(a)}</dt><dd>${b === '{0}' ? k[0] : tr(b, ...k)}</dd>`).join('')}</dl>
      <p>${tr('This is a single-player game. Characters marked BOT are computer-controlled.')}</p><div class="row"><button class="go" data-do="mute">${this.quiet.sound ? tr('Turn sound on') : tr('Turn sound off')}</button><button class="go dull" data-do="lang" lang="${other.id}">${other.name}</button><button class="go dull" data-do="leave">${tr('Back to the start')}</button></div>`);
  }
  /** Save now, over an earlier save, or to a file. */
  private saves() {
    const mine = saves().filter((s) => !s.auto && s.hero === this.game.hero);
    this.panel('save', tr('Save'), `<div class="row"><button class="go" data-do="keep">${tr('Save now')}</button><button class="go dull" data-do="file">${tr('Download as a file')}</button><button class="go dull" data-do="leave">${tr('Back to the start')}</button></div>
      ${mine.length ? `<ul class="saves">${mine.map((s) => `<li><div class="one">${about(s, this.portrait(s.data))}</div><button class="go dull" data-over="${s.id}">${tr('Save over')}</button><button class="x" data-drop="${s.id}" aria-label="${tr('Delete')}">✕</button></li>`).join('')}</ul>` : ''}
      <p><small>${tr('Saves stay in this browser on this device. The game also saves by itself while you play. When you come back you can choose which one to play.')}</small></p>`);
  }
  private kept(ok: boolean) { sfx(ok ? 'coin' : 'no'); this.saves(); this.toast(ok ? tr('Saved') : tr('Could not save: this browser has no room or does not allow it. Download a file instead.'), ok ? 'good' : 'bad'); }
  private sure(title: string, text: string, yes: string, data: string) { this.panel('sure', title, `<p>${text}</p><div class="row"><button class="go bad" ${data}>${yes}</button><button class="go dull" data-do="save">${tr('Cancel')}</button></div>`); }

  // --- talking --------------------------------------------------------------------------------------------------------
  private npc: Npc | null = null;
  private talk(text: string, buttons: string, extra = '') { const n = this.npc!; this.panel('talk', '', `<img class="big" src="${this.face(n.who.id)}" alt=""><div class="say"><h2>${n.name} <small>${n.who.job}</small></h2><p>${text}</p>${extra}<div class="row">${buttons}</div></div>`); }
  dialog(n: Npc) {
    this.npc = n; const g = this.game, id = n.who.id; sfx('click');
    g.progress('talk', id);
    const ready = QUESTS.find((q) => g.status(q) === 'ready' && (q.to ?? q.from) === id), open = QUESTS.filter((q) => g.status(q) === 'open' && q.from === id), on = QUESTS.filter((q) => g.status(q) === 'on' && (q.to ?? q.from) === id);
    if (ready) return this.talk(ready.done, `<button class="go" data-finish="${ready.id}">${tr('Complete quest')}</button>`, `<h3>${ready.name}</h3>${this.gifts(ready)}`);
    const b = [...open.map((q) => `<button class="go" data-show="${q.id}">! ${q.name}</button>`), ...on.map((q) => { const k = q.goals[0].kind; return k === 'quiz' ? `<button class="go" data-quiz="${q.id}">${tr('Start: {0}', q.name)}</button>` : k === 'repo' ? `<button class="go" data-repo="${q.id}">${tr('Hand in: {0}', q.name)}</button>` : ''; }), n.who.shop ? `<button class="go" data-do="shop">${tr('See the wares')}</button>` : '', `<button class="go dull" data-do="close">${tr('Goodbye')}</button>`].join('');
    const waiting = on.find((q) => ['kill', 'item'].includes(q.goals[0].kind));
    this.talk(waiting ? tr('{0}. You have {1} of {2}.', waiting.goals[0].text, g.s.quests[waiting.id].got[0], waiting.goals[0].n) : n.who.hello, b);
  }
  private offer(q: Quest) { this.talk(q.text, `<button class="go" data-accept="${q.id}">${tr('Accept')}</button><button class="go dull" data-do="back">${tr('Not now')}</button>`, `<h3>${q.name}</h3><p class="goal">${q.goals.map((g) => g.text + (g.n > 1 && g.kind !== 'quiz' ? ` (${g.n})` : '')).join('<br>')}</p>${this.gifts(q)}`); }

  /** Questions one after another; a wrong one is explained and asked again at the end. */
  private quiz(q: Quest) {
    const goal = q.goals[0], list = shuffle([...ASK[goal.what]]).slice(0, goal.n); let right = 0;
    const next = () => {
      if (!list.length) { this.open = ''; this.game.progress('quiz', goal.what, goal.n); this.dialog(this.npc!); return; }
      const a = list[0]; this.ask('quiz', q.name, a, tr('{0} of {1}', right, goal.n), (ok) => { if (ok) { right++; list.shift(); } else list.push(list.shift()!); next(); });
    };
    next();
  }
  private ask(id: string, title: string, a: Ask, step: string, done: (ok: boolean) => void) {
    const opts = shuffle(a.a.map((t, i) => ({ t, ok: i === 0 })));
    this.panel(id, title, `<p class="step">${step}</p><h2>${esc(a.q)}</h2><div class="opts">${opts.map((o, i) => `<button data-opt><kbd>${'ABCD'[i]}</kbd><span>${esc(o.t)}</span></button>`).join('')}</div><div class="why" hidden></div>`, id !== 'claim');
    const box = $('.panel .box'), b = [...box.querySelectorAll<HTMLButtonElement>('[data-opt]')];
    b.forEach((e, i) => { e.onclick = () => {
      const ok = opts[i].ok; b.forEach((x, j) => { x.disabled = true; if (opts[j].ok) x.classList.add('yes'); }); if (!ok) e.classList.add('no'); sfx(ok ? 'coin' : 'no');
      const w = $('.why', box); w.hidden = false; w.innerHTML = `<p><b>${ok ? tr('Right.') : tr('Not quite.')}</b> ${esc(a.why)}</p><button class="go">${tr('Continue')}</button>`; const c = $('button', w); c.onclick = () => { sfx('click'); done(ok); }; c.focus();
    }; });
  }
  claim(m: MobUnit) {
    if (!this.asked.length) this.asked = shuffle([...CLAIMS[zone.id]]);
    this.ask('claim', tr('{0} claims', m.name), this.asked.pop()!, tr('What is wrong with that?'), (ok) => { this.open = ''; this.close(); this.game.answered(m, ok); });
  }
  private repo(q: Quest) { this.talk(tr('Paste the link to your repository. Make sure it is public and the README says how to run it.'), `<button class="go" form="repo">${tr('Hand in')}</button><button class="go dull" data-do="back">${tr('Later')}</button>`, `<h3>${q.name}</h3><form id="repo" data-q="${q.id}"><input name="url" placeholder="github.com/owner/repo" autocomplete="off" spellcheck="false" aria-label="${tr('Repository link')}"><p class="err" role="alert"></p></form>`); $<HTMLInputElement>('#repo input').focus(); }
  private submit(e: Event) {
    e.preventDefault(); const f = e.target as HTMLFormElement; if (f.id !== 'repo') return;
    const v = String(new FormData(f).get('url')), r = parseGithub(v);
    if (!r || !r.repo) { $('.err', f).textContent = tr('Enter a link such as github.com/owner/repo'); sfx('no'); return; }
    this.game.s.repo = v.trim(); (this.game.s.repos ??= {})[f.dataset.q!] = v.trim(); this.game.hand(f.dataset.q!); this.dialog(this.npc!);
  }
  fallen(by: string) { this.panel('fallen', tr('You were defeated'), `<p>${esc(tr('{0} was too much this time. Nothing is lost; you keep your gold and gear.', by))}</p><div class="row"><button class="go" data-do="wake">${tr('Return to town')}</button></div>`, false); }

  // --- clicks and pointers ------------------------------------------------------------------------------------------------
  private click(e: Event) {
    const el = (e.target as HTMLElement).closest<HTMLElement>('button, a'); if (!el || !this.game) return;
    const d = el.dataset, g = this.game, q = (id: string) => QUESTS.find((x) => x.id === id)!; el.blur();
    if (d.skill) return g.cast(Number(d.skill));
    if (d.quick) return g.quick(d.quick);
    if (d.follow) { this.close(); return g.follow(q(d.follow)); }
    if (d.visit) { this.close(); return g.visit(d.visit); }
    if (d.town) { const z = zoneOf(d.town); if (z.id === zone.id) return this.close(); if (!g.open(z)) { sfx('no'); return this.toast(tr('{0} opens at level {1}', z.name, z.level[0] - 1), 'bad'); } this.close(); sfx('win'); return void this.depart(z.id); }
    if (d.bag) return this.open === 'shop' ? this.sell(Number(d.bag)) : g.use(Number(d.bag));
    if (d.buy) return this.buy(d.buy);
    if (d.show) { sfx('click'); return this.offer(q(d.show)); }
    if (d.accept) { g.accept(q(d.accept)); const x = q(d.accept); if (x.goals[0].kind === 'quiz') return this.quiz(x); if (x.goals[0].kind === 'repo') return this.dialog(this.npc!); return this.close(); }
    if (d.finish) { if (g.finish(q(d.finish))) { if (this.game.mark(this.npc!.who.id) === '!') this.dialog(this.npc!); else this.close(); } return; }
    if (d.quiz) return this.quiz(q(d.quiz));
    if (d.repo) return this.repo(q(d.repo));
    if (el.classList.contains('hint')) { const n = g.near(); if (n) g.talk(n); else g.gate(); return; }
    if (el.classList.contains('hit')) return g.attack();
    if (d.over) return this.sure(tr('Save over this one?'), tr('The older save is replaced by the game as it is now.'), tr('Save over'), `data-over2="${esc(d.over)}"`);
    if (d.over2) return this.kept(g.save(d.over2));
    if (d.drop) return this.sure(tr('Delete this save?'), tr('This cannot be undone.'), tr('Delete'), `data-drop2="${esc(d.drop)}"`);
    if (d.drop2) { drop(d.drop2); sfx('click'); return this.saves(); }
    switch (d.do) {
      case 'keep': return this.kept(g.save(newId()));
      case 'file': g.save(); sfx('click'); return toFile(g.s);
      case 'leave': if (!g.save()) return this.kept(false); return location.reload();
      case 'close': return this.close();
      case 'back': return this.dialog(this.npc!);
      case 'shop': sfx('click'); return this.shop();
      case 'gate': return g.gate();
      case 'mute': this.quiet.sound = toggleMute(); return this.help();
      case 'lang': if (g.started) { g.save(); sessionStorage.setItem('resume', g.own); } choose(other.id); return location.reload();
      case 'wake': this.open = ''; this.close(); return g.wake();
      default: if (d.do) this.toggle(d.do);
    }
  }
  private hover(e: PointerEvent) {
    const tip = $('.tip'), el = (e.target as HTMLElement).closest<HTMLElement>('[data-tip], [data-skill]'); if (!el || e.pointerType === 'touch') { tip.hidden = true; return; }
    if (el.dataset.skill) { const k = this.game.skills[Number(el.dataset.skill)]; tip.innerHTML = `<b style="color:${k.color}">${k.name}</b><p>${k.text}</p><small>${tr('{0} MP, {1} s', k.mp, k.cd)}${this.game.s.level < k.level ? tr(', unlocks at level {0}', k.level) : ''}</small>`; }
    else {
      const [id, r] = el.dataset.tip!.split(','), it = ITEMS[id], ra = RARITY[Number(r)], k = ra.k, line = (n: string, v?: number) => v ? `<li>${n} +${Math.round(v * k)}</li>` : '', mine = this.game.s[it.slot ?? 'weapon'];
      const main = (s: Stack | null) => s ? Math.round((ITEMS[s.id].atk ?? ITEMS[s.id].def ?? 0) * RARITY[s.r].k) : 0, diff = it.slot && !('worn' in el.dataset) ? main({ id, n: 1, r: Number(r) as 0 }) - main(mine) : 0;
      tip.innerHTML = `<b style="color:${ra.color}">${it.name}</b><i>${it.slot ? tr(it.slot === 'suit' ? '{0} outfit' : (it.range ?? 0) > 5 ? '{0} ranged weapon' : '{0} melee weapon', tr(ra.name)) : it.heal || it.mana ? tr('Potion') : it.home ? tr('Travel item') : tr('Material')}</i><ul>${line(tr('Attack'), it.atk)}${line(tr('Defence'), it.def)}${line(tr('Health'), it.hp)}${line(tr('Mana'), it.mp)}</ul><p>${it.text}</p>${diff ? `<p class="${diff > 0 ? 'up' : 'down'}">${tr(it.slot === 'weapon' ? '{0} attack against what you wear' : '{0} defence against what you wear', (diff > 0 ? '+' : '') + diff)}</p>` : ''}<small>${it.level && it.level > this.game.s.level ? `<em>${tr('Needs level {0}', it.level)}.</em> ` : ''}${tr('Sells for {0} gold', this.worth({ id, n: 1, r: Number(r) as 0 }))}</small>`;
    }
    tip.hidden = false; const w = tip.offsetWidth, h = tip.offsetHeight; tip.style.left = Math.min(innerWidth - w - 8, e.clientX + 16) + 'px'; tip.style.top = Math.max(8, Math.min(innerHeight - h - 8, e.clientY - h - 10)) + 'px';
  }
  key(k: string) {
    if (this.open === 'quiz' || this.open === 'claim') { const i = 'abcd'.indexOf(k) >= 0 ? 'abcd'.indexOf(k) : '1234'.indexOf(k); if (i >= 0) document.querySelectorAll<HTMLButtonElement>('[data-opt]')[i]?.click(); return true; }
    return false;
  }
}


