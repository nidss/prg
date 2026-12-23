import { LANGS, OPEN, langIcon, type LangId } from './data/languages';
import { MAX_STARS, QUESTS } from './data/quests';
import { buyHint, commit, onChange, parseGithub, progress, ranking, save, stars, submit, totals } from './state';
import { sfx } from './sfx';

const esc = (s: string) => s.replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const img = (n: string) => `${import.meta.env.BASE_URL}assets/ui/${n}.webp`;
const btn = (act: string, icon: string, label: string, cls = '') =>
  `<button class="ib ${cls}" data-act="${act}" aria-label="${label}" title="${label}"><img src="${img(icon)}" alt=""></button>`;
const nameOf = (id: string) => LANGS.find((l) => l.id === id)?.name ?? 'Priortopia';

interface Hooks {
  go(to: 'home' | 'world' | LangId): void;
  signIn(): void;
  signOut(): void;
  focusQuest(id: number | null): void;
  refreshQuest(id: number): void;
  visit(id: number): void;
  enter(): void;
}

const STATUS = { new: ['?', 'NEW'], pending: ['⧗', 'Pending'], reject: ['!', 'Reject'], approve: ['✓', 'Approve'] } as const;

export class UI {
  /** True while something on screen should block the map. */
  modal = false;
  private root = document.querySelector<HTMLElement>('#ui')!;
  private at: 'home' | 'world' | LangId = 'home';
  private quest: number | null = null;
  private side: string | null = null;
  private page = 0;
  private toastTimer = 0;

  constructor(private hooks: Hooks) {
    this.root.innerHTML = '<div id="base"></div><button id="tip" data-act="enter" hidden></button><div id="layer"></div><div id="pop"></div><div id="toast" role="status"></div>';
    this.root.addEventListener('click', (e) => {
      const b = (e.target as HTMLElement).closest<HTMLElement>('[data-act]');
      if (!b) return;
      const [act, arg] = b.dataset.act!.split(':');
      sfx('click');
      this.act(act, arg);
    });
    this.root.addEventListener('submit', (e) => { e.preventDefault(); this.form(e.target as HTMLFormElement); });
    onChange(() => this.counters());
  }

  private $<T extends HTMLElement = HTMLElement>(s: string) { return this.root.querySelector<T>(s); }
  private set(slot: 'base' | 'layer' | 'pop', html: string) { this.$(`#${slot}`)!.innerHTML = html; }

  // ---- screens -------------------------------------------------------------

  showHome() {
    this.at = 'home';
    this.set('base', `<div class="home"><div class="hero"><img class="title" src="${img('title')}" alt="Prior Enhancement Squad">
      <button class="plate play" data-act="signin">PLAY</button></div></div><div class="tl"><img class="brand" src="${img('logo')}" alt=""></div>`);
  }

  showMap(at: 'world' | LangId, construction: boolean) {
    this.at = at;
    const world = at === 'world';
    this.set('base', `
      ${construction ? `<div class="construction"><h1>Under Construction</h1><img src="${img('cat')}" alt="A cat asleep on the job">
        <button class="plate" data-act="world">Back to map</button></div>` : ''}
      <div class="tl hud"><img class="avatar" src="${img('avatar')}" alt="">
        <div class="pill" style="background-image:url(${img('pill-map')})">${nameOf(at)}</div>
        <div class="pill two" style="background-image:url(${img('pill-user')})"><span data-first></span></div>
        <button class="ib down" data-act="menu" aria-label="Choose a map" title="Choose a map"><img src="${img('btn-down')}" alt=""></button>
        <nav class="menu" hidden>${[...(world ? [] : ['world']), ...LANGS.map((l) => l.id).filter((l) => l !== at)]
          .map((l) => `<button data-act="${l === 'world' ? 'world' : 'lang:' + l}">${l === 'world' ? 'World map' : nameOf(l)}</button>`).join('')}</nav></div>
      <div class="tr">${OPEN.includes(at as LangId) ? `<div class="count star" style="background-image:url(${img('count-star')})"><span data-stars></span></div>` : ''}
        <div class="count" style="background-image:url(${img('count-coin')})"><span data-coins></span></div></div>
      <aside class="bar" style="background-image:url(${img('sidebar')})">
        ${btn('world', 'btn-home', 'World map')}${btn('side:info', 'btn-user', 'Info')}${btn('side:rank', 'btn-rank', 'Leaderboard')}${btn('side:quest', 'btn-quest', 'Quest')}
        <img class="brand" src="${img('logo')}" alt="">${btn('logout', 'btn-logout', 'Log out', 'logout')}</aside>
      ${construction ? '' : `<canvas class="mini" width="240" height="${world ? 150 : 160}" title="Click to walk there"></canvas>
      <p class="keys">${world ? 'Walk to a town to enter it' : 'Walk up to a monster to take its quest'}. <b>WASD</b> or <b>click</b> walk, <b>Shift</b> run, <b>drag</b> look around, <b>scroll</b> zoom, <b>M</b> sound</p>`}`);
    this.counters();
  }

  private counters() {
    const put = (s: string, v: string) => { const el = this.$(s); if (el) el.textContent = v; };
    put('[data-first]', save.first || 'Player');
    put('[data-coins]', String(save.coins));
    put('[data-stars]', `${stars()}/${MAX_STARS}`);
  }

  prompt(t: { type: string; id: string | number } | null) {
    const el = this.$('#tip')!;
    el.hidden = !t;
    if (t) el.innerHTML = t.type === 'exit' ? '<kbd>Enter</kbd> Back to the world map' : t.type === 'town' ? `<kbd>Enter</kbd> Enter ${nameOf(String(t.id))}` : `<kbd>Enter</kbd> Quest ${t.id}: ${QUESTS[Number(t.id) - 1].name}`;
  }

  tilt(x: number, y: number) {
    const h = this.$('.hero');
    if (h) h.style.transform = `translate(${-x * 14}px, ${y * 8}px) rotateY(${x * 9}deg) rotateX(${y * 7}deg)`;
  }

  toast(text: string) {
    const el = this.$('#toast')!;
    el.textContent = text;
    el.classList.add('on');
    clearTimeout(this.toastTimer);
    this.toastTimer = window.setTimeout(() => el.classList.remove('on'), 2600);
  }

  // ---- opening and closing -------------------------------------------------

  closeAll() {
    this.set('pop', ''); this.set('layer', '');
    this.quest = null; this.side = null; this.modal = false;
    this.hooks.focusQuest(null);
    const m = this.$('.menu'); if (m) m.hidden = true;
  }

  /** True while a form is open. */
  get typing() { return !!this.$('#layer form'); }

  /** Locks the HUD and hides the key help while a fight plays. */
  fight(on: boolean) {
    this.modal = on;
    const base = this.$('#base')!;
    base.inert = on;
    base.classList.toggle('fight', on);
  }

  /** Escape: close whatever is on top. */
  back() {
    if (this.$('#pop')!.innerHTML) this.set('pop', '');
    else if (this.$('#layer')!.innerHTML) this.closeAll();
    else { const m = this.$('.menu'); if (m) m.hidden = true; }
  }

  private act(act: string, arg?: string) {
    switch (act) {
      case 'signin': case 'signup': return this.signPanel(act);
      case 'close': return this.closeAll();
      case 'unpop': return this.set('pop', '');
      case 'world': return this.at === 'world' ? this.closeAll() : this.hooks.go('world');
      case 'lang': return arg === this.at ? this.closeAll() : this.hooks.go(arg as LangId);
      case 'menu': { const m = this.$('.menu')!; m.hidden = !m.hidden; return; }
      case 'logout': return this.ask('Log out and return to the title screen?', 'leave');
      case 'leave': return this.hooks.signOut();
      case 'side': if (this.side === arg) return this.closeAll(); this.page = 0; return this.openSide(arg!);
      case 'page': this.page += Number(arg); return this.openSide(this.side!);
      case 'enter': return this.hooks.enter();
      case 'visit': this.closeAll(); return this.hooks.visit(Number(arg));
      case 'hint': return progress(this.quest!).hints >= 2 ? undefined : this.ask('Get 1 Hint when redeem 1 Coin', 'buy');
      case 'buy': {
        if (!buyHint(this.quest!)) { sfx('no'); return this.say('Insufficient coin to redeem'); }
        sfx('coin');
        this.set('pop', '');
        const typed = this.$<HTMLInputElement>('input[name=answer]')?.value ?? '';
        this.openQuest(this.quest!, typed);
      }
    }
  }

  private box(body: string) { this.set('pop', `<div class="veil"></div><div class="box" role="alertdialog" aria-modal="true">${body}</div>`); this.$<HTMLElement>('#pop button')?.focus(); }
  private ask(text: string, yes: string) { this.box(`<p>${text}</p><div class="row">${btn('unpop', 'btn-close', 'Cancel')}${btn(yes, 'btn-ok', 'Confirm')}</div>`); }
  private say(text: string) { this.box(`<div class="corner">${btn('unpop', 'btn-close', 'Close')}</div><p>${text}</p>`); }

  // ---- sign in -------------------------------------------------------------

  private signPanel(kind: string) {
    const up = kind === 'signup';
    this.modal = true;
    this.set('layer', `<div class="center"><form class="wood" data-form="${kind}" novalidate>
      <h2 class="plank">${up ? 'Sign Up' : 'Sign In'}</h2>
      <label>Email<input name="email" type="email" autocomplete="off"></label>
      <label>Password<input name="pass" type="password" autocomplete="off"></label>
      ${up ? '<label>Confirm Password<input name="again" type="password" autocomplete="off"></label>' : ''}
      <p class="err" role="alert"></p>
      <p class="note">Plays on this device only. The password is not checked, sent or saved.</p>
      <div class="row end"><button type="button" class="ib" data-act="close" aria-label="Cancel" title="Cancel"><img src="${img('btn-close')}" alt=""></button>
        <button class="ib" aria-label="Confirm" title="Confirm"><img src="${img('btn-ok')}" alt=""></button></div>
      <p class="swap">${up ? 'Already have an account?' : "Don't have an account?"} <button type="button" class="link" data-act="${up ? 'signin' : 'signup'}">${up ? 'Sign in here' : 'Sign up here'}</button></p>
    </form></div>`);
    this.$<HTMLInputElement>('input')?.focus();
  }

  private form(f: HTMLFormElement) {
    const v = (n: string) => String(new FormData(f).get(n) ?? '').trim();
    const fail = (text: string, field: string) => {
      sfx('no');
      f.querySelector('.err')!.textContent = text;
      f.querySelector<HTMLInputElement>(`[name=${field}]`)?.focus();
    };
    const kind = f.dataset.form!;
    if (kind === 'signin' || kind === 'signup') {
      if (!/^\S+@\S+\.\S+$/.test(v('email'))) return fail('Enter an email such as you@example.com', 'email');
      if (!v('pass')) return fail('Enter a password', 'pass');
      if (kind === 'signup' && v('pass') !== v('again')) return fail('The passwords do not match', 'again');
      sfx('win');
      this.hooks.signIn();
    }
    if (kind === 'answer') {
      const id = this.quest!;
      if (!v('answer')) return fail('GitHub link is required', 'answer');
      if (!parseGithub(v('answer'))) return fail('Enter a link such as github.com/owner/repo', 'answer');
      submit(id, v('answer'));
      sfx('click');
      this.hooks.refreshQuest(id);
      this.openQuest(id);
    }
    if (kind === 'edit') {
      if (!v('first')) return fail('First name is required', 'first');
      save.first = v('first').slice(0, 14); save.last = v('last').slice(0, 20);
      commit();
      sfx('coin');
      this.openSide('info');
      this.toast('Updated Successfully!');
    }
  }

  // ---- quest dialog --------------------------------------------------------

  openQuest(id: number, typed = '') {
    const q = QUESTS[id - 1], p = progress(id), [glyph, label] = STATUS[p.status];
    const open = p.status === 'new' || p.status === 'reject';
    this.quest = id; this.side = null; this.modal = true;
    const tall = open && p.hints + (p.comment ? 1 : 0) > 1;
    this.hooks.focusQuest(id);
    const full = Math.floor(q.difficulty), half = q.difficulty % 1 > 0;
    const got = p.status === 'approve' ? `<span class="got">Score ${p.score}/${q.difficulty}</span>` : '';
    const link = `https://${p.answer.replace(/^https?:\/\//i, '')}`;
    this.set('layer', `<div class="veil"></div><div class="center"><section class="quest ${tall ? 'tall' : ''}" role="dialog" aria-modal="true" aria-label="Quest ${id}"
        style="background-image:url(${img(tall ? 'panel-quest-tall' : 'panel-quest')})">
      <h2>${id} : ${q.name}</h2>${open ? '' : `<div class="x">${btn('close', 'btn-close', 'Close')}</div>`}
      <div class="paper">
        <div class="meta"><span>Status: <b class="s-${p.status}">${glyph}</b> ${label}</span>
          <span>Difficulty: <i class="st">${'★'.repeat(full)}</i>${half ? '<i class="st half">★</i>' : ''}</span>${got}
          ${open ? `<span class="hearts">${[0, 1].map((i) => `<button data-act="hint" ${i < p.hints ? 'disabled' : ''} aria-label="Buy a hint" title="Hint"><img src="${img('heart')}" alt=""></button>`).join('')}</span>` : ''}</div>
        <p>${q.detail}</p>
        <h3>Requirements</h3><ul>${q.must.map((m) => `<li>${m}</li>`).join('')}</ul>
        ${p.hints && open ? `<h3 class="hint">Hint</h3><ol>${q.hints.slice(0, p.hints).map((h) => `<li>${esc(h)}</li>`).join('')}</ol>` : ''}
        ${p.answer && !open ? `<h3>Your answer</h3><p><a href="${esc(link)}" target="_blank" rel="noreferrer noopener">${esc(p.answer)}</a></p>` : ''}
        ${p.status === 'pending' ? '<p class="wait">Your answer is being reviewed. You can close this and keep playing.</p>' : ''}
        ${p.comment && p.status !== 'pending' ? `<h3>Comment by Supervisor</h3><div class="comment">${p.comment}</div>` : ''}
        ${open ? `<hr><form data-form="answer" novalidate><h3>Submit answer</h3><label class="line"><span>GitHub <em>*</em> :</span>
          <input name="answer" value="${esc(typed || p.answer)}" placeholder="github.com/owner/repo" autocomplete="off" spellcheck="false"></label><p class="err" role="alert"></p>
          <div class="row end"><button type="button" class="ib" data-act="close" aria-label="Cancel" title="Cancel"><img src="${img('btn-close')}" alt=""></button>
          <button class="ib" aria-label="Submit" title="Submit"><img src="${img('btn-ok')}" alt=""></button></div></form>` : ''}
      </div></section></div>`);
    (this.$('#layer input') ?? this.$('#layer .x button'))?.focus();
  }

  // ---- side panels ---------------------------------------------------------

  private openSide(kind: string) {
    this.side = kind; this.quest = null; this.modal = true;
    this.hooks.focusQuest(null);
    const who = esc(`${save.first} ${save.last}`.trim());
    let title = 'INFO', head = who, body = '', pages = 2, left = '';
    const langs = LANGS.slice(this.page * 6, this.page * 6 + 6);
    if (kind === 'info') {
      left = btn('side:edit', 'btn-gear', 'Edit profile');
      body = langs.map((l) => { const t = totals(l.id); return `<div class="item">${langIcon(l.id)}<p>Approve: <b>${t.approve}</b><br>Reject: <b>${t.reject}</b><br>Total score: <b>${t.score}</b></p></div>`; }).join('');
    } else if (kind === 'quest') {
      title = 'QUEST';
      body = langs.map((l) => { const t = totals(l.id); return `<button class="item" data-act="lang:${l.id}">${langIcon(l.id)}<p><i class="meter"><i style="width:${t.success}%"></i></i>Success: <b>${t.success}%</b><br>Total score: <b>${t.score}</b></p></button>`; }).join('');
    } else if (kind === 'rank') {
      title = 'LEADERBOARD';
      const mine = ranking().findIndex((r) => r.me) + 1;
      body = langs.map((l) => {
        const on = OPEN.includes(l.id);
        return `<button class="item rank" ${on ? 'data-act="side:golang"' : 'disabled'}>${langIcon(l.id)}<p>Your Rank<strong>${on ? mine : '–'}</strong></p>${on ? '<span class="go">▸</span>' : ''}</button>`;
      }).join('');
    } else if (kind === 'golang') {
      title = 'GOLANG'; pages = 1;
      const list = ranking();
      head = `Your Rank : ${list.findIndex((r) => r.me) + 1}`;
      left = btn('side:rank', 'btn-prev', 'Back');
      body = `<div class="podium">${list.slice(0, 3).map((r, i) => `<div class="${r.me ? 'me' : ''}"><span class="face">${esc(r.name[0] ?? '?')}</span><p>${esc(r.name)}<b class="pts">${r.score}</b></p><img src="${img(`medal-${i + 1}`)}" alt="Rank ${i + 1}"></div>`).join('')}</div><hr>
        <ol class="rest" start="4">${list.slice(3).map((r) => `<li class="${r.me ? 'me' : ''}"><span>${esc(r.name)}</span><b class="pts">${r.score}</b></li>`).join('')}</ol>`;
    } else {
      title = 'EDIT'; pages = 1;
      left = btn('side:info', 'btn-prev', 'Back');
      body = `<form class="edit" data-form="edit" novalidate><label>First name<input name="first" maxlength="14" value="${esc(save.first)}"></label><label>Last name<input name="last" maxlength="20" value="${esc(save.last)}"></label>
        <p class="err" role="alert"></p><div class="row">${btn('side:info', 'btn-close', 'Cancel').replace('<button', '<button type="button"')}<button class="ib" aria-label="Save" title="Save"><img src="${img('btn-ok')}" alt=""></button></div></form>`;
    }
    this.set('layer', `<section class="side" role="dialog" aria-label="${title}" style="background-image:url(${img('panel-side')})">
      <h2 class="${title.length > 7 ? 'long' : ''}">${title}</h2><div class="l">${left}</div><div class="r">${btn('close', 'btn-close', 'Close')}</div>
      <div class="who">${head}</div><div class="body">${body}</div>
      ${pages > 1 ? `<div class="pager">${btn('page:-1', 'btn-prev', 'Previous page')}<span>${this.page + 1}/${pages}</span>${btn('page:1', 'btn-next', 'Next page')}</div>` : ''}</section>`);
    const [prev, next] = this.root.querySelectorAll<HTMLButtonElement>('.pager button');
    if (prev) { prev.disabled = this.page === 0; next.disabled = this.page === pages - 1; }
  }
}
