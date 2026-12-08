import { icon } from './icons.js';

// ---------- helpers ----------
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const P = (t, a, b) => clamp((t - a) / (b - a));
const ease = x => x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
const outExpo = x => x >= 1 ? 1 : 1 - Math.pow(2, -10 * x);
const outBack = (x, s = 1.7) => 1 + (s + 1) * Math.pow(x - 1, 3) + s * Math.pow(x - 1, 2);
const outBounce = x => { const n = 7.5625, d = 2.75;
  if (x < 1 / d) return n * x * x; if (x < 2 / d) return n * (x -= 1.5 / d) * x + .75;
  if (x < 2.5 / d) return n * (x -= 2.25 / d) * x + .9375; return n * (x -= 2.625 / d) * x + .984375; };
const lerp = (a, b, k) => a + (b - a) * k;
// 0 before a, eases to 1 over dIn, holds, eases out to 0 ending at b
const win = (t, a, b, dIn = .4, dOut = .3, fin = outExpo) => Math.min(fin(P(t, a, a + dIn)), 1 - ease(P(t, b - dOut, b)));

const TL = await (await fetch('/build/reels/timeline.json')).json();
const T = TL.T;
const q = new URLSearchParams(location.search);
const root = document.getElementById('root');
const el = (html) => { const d = document.createElement('div'); d.innerHTML = html.trim(); const e = d.firstChild; root.appendChild(e); return e; };
const $ = (p, s) => p.querySelector(s);
const set = (e, o, tr = '') => { e.style.opacity = o; e.style.transform = tr; e.style.visibility = o <= 0.001 ? 'hidden' : 'visible'; };
// 2.5D pop: rises, untilts and sharpens in
const pop3d = (e, k, { y = 40, rx = 28, s = .88, extra = '' } = {}) =>
  set(e, clamp(k * 1.4), `perspective(1200px) translateY(${(1 - k) * y}px) rotateX(${(1 - k) * rx}deg) scale(${lerp(s, 1, k)}) ${extra}`);

// ---------- cover (0 – 1 s) ----------
const cover = el(`<div id="cover" class="abs">
  <div class="shade"></div>
  <div class="abs k">${icon('house')}DAH BELI RUMAH?</div>
  <div class="abs hd"><div>Jangan biar</div><div>isteri tanggung</div><div class="gtxt">hutang rumah</div></div>
  <div class="abs bar"></div>
  <div class="abs sb">${icon('warn')}<span>MRTT anda cover berapa tahun?</span></div>
</div>`);

// ---------- persistent chrome ----------
const topic = el(`<div id="topic" class="abs card pill"><div class="d">${icon('shield')}</div><span>TIPS TAKAFUL · MRTT</span></div>`);
const topicLine = el(`<div id="topicLine" class="abs"></div>`);
const wm = el(`<div id="wm" class="abs"><div class="in">
  <div class="h">${icon('ig')}<span>Instagram @syaliana_soffian</span></div><div class="sep"></div>
  <div class="h">${icon('tt')}<span>Tiktok @syaliana.soffian</span></div></div></div>`);

// ---------- ambient floating icons around the speaker ----------
const AMB = [
  { ic: 'house', x: 852, y: 340, a: T.start + .15, b: T.merisau, ph: 0 },
  { ic: 'clock', x: 140, y: 330, a: T.setahun, b: T.merisau, ph: 1.7 },
  { ic: 'heart', x: 852, y: 340, a: T.merisau + .1, b: T.bijak, ph: .6 },
  { ic: 'shield', x: 852, y: 340, a: T.bijak + .1, b: T.endMain, ph: 2.1 },
  { ic: 'coins', x: 140, y: 330, a: T.coverage, b: T.sebab, ph: 1.1 },
  { ic: 'users', x: 140, y: 330, a: T.sebab + .1, b: T.endMain, ph: .3 },
].map(d => ({ ...d, e: el(`<div class="abs amb" style="left:${d.x}px;top:${d.y}px">
  <div class="ring" style="inset:-16px"></div><div class="ring" style="inset:-30px;opacity:.45"></div><div class="circ">${icon(d.ic)}</div></div>`) }));

// ---------- left column: stop badge, risk chips, benefits checklist ----------
const stop = el(`<div class="abs side" style="top:470px;width:180px;text-align:center">
  <div class="circ goldfill" style="width:150px;height:150px;margin:0 auto;padding:34px">${icon('hand')}</div>
  <div style="font-family:Mont;font-weight:900;font-size:40px;margin-top:14px;letter-spacing:.06em;-webkit-text-stroke:9px #0b1f3a;paint-order:stroke fill">STOP!</div></div>`);
const risk = [['user', 'Meninggal<br>dunia', T.meninggal], ['hand', 'Hilang upaya<br>kekal', T.hilang]].map(([ic, txt, at], i) =>
  ({ at, e: el(`<div class="abs side card chip2" style="top:${470 + i * 104}px"><div class="c">${icon(ic === 'hand' ? 'warn' : 'heart')}</div><b>${txt}</b></div>`) }));
const check = el(`<div class="abs side card" style="top:440px;width:286px;padding:20px 20px 22px">
  <div class="kick" style="font-size:18px;margin-bottom:14px">3 Kelebihan</div>
  ${['Coverage tetap', 'Lump sum ke isteri', 'Baki instant cash'].map(s => `<div class="it" style="display:flex;align-items:center;gap:12px;margin-top:12px">
    <div class="cb" style="width:34px;height:34px;flex:none;border-radius:50%;border:2.5px solid #d9b45a;padding:5px;color:#0b1f3a">${icon('check')}</div>
    <b style="font-family:Mont;font-weight:700;font-size:23px;line-height:1.15">${s}</b></div>`).join('')}</div>`);
const checkIt = [...check.querySelectorAll('.it')];
const CHECK_AT = [T.coverage + .3, T.lumpsum + .3, T.instant];

// ---------- mid band: diagram card with per-scene content ----------
const mid = el(`<div id="mid" class="abs"><div class="card"></div></div>`);
const midCard = $(mid, '.card');
const scene = (html) => { const d = document.createElement('div'); d.className = 'scene'; d.innerHTML = html; midCard.appendChild(d); return d; };
const row = 'display:flex;align-items:center;gap:26px;height:100%';

const S = {};
S.hook = scene(`<div style="${row}">
  <div class="circ" style="width:150px;height:150px;flex:none;padding:34px">${icon('house')}</div>
  <div><div class="kick">Topik hari ini</div><div class="ttl" style="margin-top:10px">Perlindungan<br><span class="gtxt">hutang rumah</span> anda</div></div></div>`);
S.sign = scene(`<div style="${row}">
  <div class="doc" style="position:relative;width:138px;height:176px;flex:none;border-radius:12px;background:#fdfbf4;box-shadow:0 14px 26px rgba(0,0,0,.35);transform:rotate(-4deg)">
    <div style="position:absolute;left:16px;right:16px;top:16px;height:10px;border-radius:5px;background:#d9b45a"></div>
    ${[0, 1, 2].map(i => `<div style="position:absolute;left:16px;right:30px;top:${40 + i * 13}px;height:5px;border-radius:3px;background:#c9d1dd"></div>`).join('')}
    <svg viewBox="0 0 120 60" style="position:absolute;left:10px;top:92px;width:118px;height:62px" fill="none" stroke="#0b1f3a" stroke-width="3.2" stroke-linecap="round">
      ${[0, 1, 2].map(i => `<path class="sg" d="M6 ${16 + i * 18}c8-10 12 6 18-2s6-8 10 0 8 6 14-2 8 2 14 0 10-4 16 0" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1"/>`).join('')}
    </svg>
    <div class="mag" style="position:absolute;left:58px;top:40px;width:96px;height:96px;color:#0b1f3a;filter:drop-shadow(0 8px 10px rgba(0,0,0,.35))">${icon('search')}</div>
  </div>
  <div style="flex:1;position:relative;height:100%">
    <div class="signs" style="position:absolute;inset:0;display:flex;flex-direction:column;justify-content:center;gap:10px">
      ${[0, 1, 2].map(() => `<div class="sgc" style="display:flex;align-items:center;gap:12px;font-family:Mont;font-weight:800;font-size:32px"><div style="width:40px;height:40px;border-radius:50%;background:var(--goldG);color:#0b1f3a;padding:8px">${icon('pen')}</div>Sign...</div>`).join('')}
    </div>
    <div class="term" style="position:absolute;inset:0;display:flex;flex-direction:column;justify-content:center">
      <div class="kick">Tanpa tengok</div><div class="ttl" style="font-size:58px;margin-top:6px"><span class="gtxt">TERMA?</span></div>
      <div style="font-size:24px;font-weight:600;color:rgba(255,255,255,.8);margin-top:6px">Tempoh perlindungan &amp; syarat</div></div>
  </div></div>`);
S.year = scene(`<div style="${row}">
  <div style="position:relative;width:150px;height:150px;flex:none"><div class="circ" style="width:150px;height:150px;padding:34px">${icon('cal')}</div>
    <div class="plus" style="position:absolute;right:-14px;top:-10px;padding:6px 14px;border-radius:20px;background:var(--goldG);color:#0b1f3a;font-family:Mont;font-weight:900;font-size:26px">+1 thn</div></div>
  <div><div class="kick">Setahun kemudian...</div><div class="ttl t2" style="margin-top:10px">Baru <span class="gtxt">tersedar</span><br>coverage tak cukup</div></div></div>`);
S.bars = scene(`<div style="height:100%;display:flex;flex-direction:column;justify-content:center;gap:16px">
  <div class="kick" style="font-size:20px">Tempoh pinjaman vs perlindungan</div>
  ${[['Pinjaman rumah', 'loan'], ['Perlindungan', 'cov']].map(([l, k]) => `<div style="display:flex;align-items:center;gap:18px">
    <div style="width:170px;flex:none;font-family:Mont;font-weight:700;font-size:22px;color:${k === 'cov' ? '#f3d98b' : '#fff'}">${l}</div>
    <div class="trk" style="position:relative;width:510px;height:46px;border-radius:12px;background:rgba(255,255,255,.08)">
      <div class="b-${k}" style="position:absolute;left:0;top:0;bottom:0;border-radius:12px;background:${k === 'cov' ? 'var(--goldG)' : 'linear-gradient(180deg,#fff,#cfd8e6)'};width:0"></div>
      ${k === 'cov' ? `<div class="gap" style="position:absolute;left:146px;right:0;top:0;bottom:0;border-radius:12px;border:2.5px dashed #f3d98b;
        background:repeating-linear-gradient(135deg,rgba(243,217,139,.18) 0 10px,transparent 10px 20px);display:grid;place-items:center;font-family:Mont;font-weight:800;font-size:19px;color:#f3d98b">25 TAHUN TANPA PERLINDUNGAN</div>` : ''}
      <div class="v-${k}" style="position:absolute;top:50%;transform:translateY(-50%);font-family:Mont;font-weight:900;font-size:24px;color:#0b1f3a;white-space:nowrap"></div>
    </div></div>`).join('')}</div>`);
S.burden = scene(`<div style="${row}">
  <div style="position:relative;width:170px;height:100%;flex:none">
    <div class="wf circ" style="position:absolute;left:18px;bottom:2px;width:132px;height:132px;padding:28px;transform-origin:50% 100%">${icon('woman')}</div>
    <div class="blk" style="position:absolute;left:0;top:0;width:170px;height:58px;border-radius:12px;background:linear-gradient(180deg,#fff,#d4dbe6);color:#0b1f3a;
      font-family:Mont;font-weight:900;font-size:19px;display:grid;place-items:center;border:3px solid #d9b45a;box-shadow:0 12px 0 #a9822f,0 22px 30px rgba(0,0,0,.4)">HUTANG BANK</div>
    <div class="wr circ goldfill" style="position:absolute;left:46px;top:30px;width:80px;height:80px;padding:16px">${icon('warn')}</div>
  </div>
  <div><div class="kick">Paling merisaukan</div><div class="ttl" style="margin-top:10px"><span class="l1">Isteri <span class="gtxt">terbeban</span></span><br><span class="l2">hutang bank</span></div></div></div>`);
S.sol = scene(`<div style="${row}">
  <div style="position:relative;width:156px;height:156px;flex:none"><div class="ring rr" style="inset:-10px"></div>
    <div class="circ goldfill" style="width:156px;height:156px;padding:34px">${icon('shield')}</div></div>
  <div><div class="kick">Suami yang bijak</div><div style="font-family:Mont;font-weight:700;font-size:30px;margin-top:8px">Terus apply</div>
    <div class="shine" style="position:relative;overflow:hidden;font-family:Mont;font-weight:900;font-size:62px;line-height:1.05;letter-spacing:-.01em">
      <span class="gtxt">MRTT TAKAFUL</span><div class="sw" style="position:absolute;top:0;bottom:0;width:80px;background:linear-gradient(90deg,transparent,rgba(255,255,255,.75),transparent);transform:skewX(-20deg)"></div></div></div></div>`);
const num = n => `<div style="font-family:Mont;font-weight:900;font-size:92px;line-height:1;width:110px;flex:none" class="gtxt">${n}</div>`;
S.b1 = scene(`<div style="${row};gap:18px">${num('01')}
  <div style="width:250px;flex:none"><div class="kick" style="font-size:19px">Kelebihan</div><div class="ttl" style="font-size:38px;margin-top:6px">Coverage <span class="gtxt">tetap</span>, tak menurun</div></div>
  <svg viewBox="0 0 280 170" style="width:290px;height:176px" fill="none" stroke-linecap="round">
    <path d="M14 10v146h256" stroke="rgba(255,255,255,.35)" stroke-width="3"/>
    <path class="ln-dec" d="M18 34 C90 50 170 100 262 146" stroke="rgba(255,255,255,.75)" stroke-width="5" stroke-dasharray="10 10" pathLength="1"/>
    <path class="ln-flat" d="M18 40 H262" stroke="#f3d98b" stroke-width="8" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1"/>
    <text class="tx-flat" x="262" y="28" text-anchor="end" fill="#f3d98b" font-family="Mont" font-weight="800" font-size="22">TETAP</text>
    <text class="tx-dec" x="262" y="128" text-anchor="end" fill="rgba(255,255,255,.75)" font-family="Mont" font-weight="700" font-size="19">menurun</text>
  </svg></div>`);
S.b2 = scene(`<div style="${row};gap:18px">${num('02')}
  <div style="flex:1;display:flex;flex-direction:column;gap:12px">
    <div class="ttl" style="font-size:34px">Lump sum cash ke <span class="gtxt">isteri</span></div>
    <div style="display:flex;align-items:center;gap:14px;height:118px">
      <div class="n-cash circ goldfill" style="width:100px;height:100px;padding:24px;flex:none">${icon('cash')}</div>
      <svg viewBox="0 0 110 30" style="width:110px;height:30px;flex:none" fill="none" stroke="#f3d98b" stroke-width="4" stroke-linecap="round" stroke-linejoin="round">
        <path class="arr" d="M4 15h96M88 5l12 10-12 10" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1"/></svg>
      <div class="n-wf" style="position:relative;flex:none"><div class="circ" style="width:100px;height:100px;padding:22px">${icon('woman')}</div><div class="badge ok" style="right:-10px;top:-8px">${icon('check')}</div></div>
      <div class="n-bank" style="position:relative;flex:none;margin-left:30px"><div class="circ" style="width:84px;height:84px;padding:20px;filter:grayscale(1);opacity:.75">${icon('bank')}</div><div class="badge no" style="right:-12px;top:-10px">${icon('x')}</div></div>
    </div></div></div>`);
S.b3 = scene(`<div style="${row};gap:18px">${num('03')}
  <div style="flex:1;display:flex;flex-direction:column;gap:12px">
    <div class="ttl" style="font-size:34px">Baki <span class="gtxt">instant cash</span> untuk isteri</div>
    <div style="position:relative;width:540px;height:52px;border-radius:14px;background:rgba(255,255,255,.08);overflow:hidden">
      <div class="s1" style="position:absolute;left:0;top:0;bottom:0;width:0;background:linear-gradient(180deg,#fff,#cfd8e6);color:#0b1f3a;display:grid;place-items:center;font-family:Mont;font-weight:800;font-size:19px;white-space:nowrap;overflow:hidden">Langsai hutang bank</div>
      <div class="s2" style="position:absolute;left:300px;top:0;bottom:0;width:0;background:var(--goldG);color:#0b1f3a;display:grid;place-items:center;font-family:Mont;font-weight:900;font-size:19px;white-space:nowrap;overflow:hidden">BAKI TUNAI</div></div>
    <div class="pz" style="display:flex;align-items:center;gap:12px;font-family:Mont;font-weight:700;font-size:24px">
      <div style="width:44px;height:44px;border-radius:50%;background:var(--goldG);color:#0b1f3a;padding:9px">${icon('scroll')}</div>Urus harta pusaka suami</div>
  </div></div>`);
S.many = scene(`<div style="height:100%;display:flex;flex-direction:column;justify-content:center;align-items:center;gap:16px">
  <div class="ttl" style="font-size:36px;text-align:center">Ramai terus mohon <span class="gtxt">MRTT Takaful</span></div>
  <div style="display:flex;gap:14px">${[0, 1, 2, 3, 4, 5, 6].map(i => `<div class="pp circ ${i % 3 === 1 ? '' : 'goldfill'}" style="width:74px;height:74px;padding:16px">${icon('user')}</div>`).join('')}</div></div>`);
S.claim = scene(`<div style="${row};justify-content:center;gap:18px">
  ${[['Hari ini', 'Mohon', 'd1'], ['Esok', 'Musibah berlaku', 'd2']].map(([a, b, c], i) => `${i ? `<svg viewBox="0 0 90 30" style="width:90px;height:30px;flex:none" fill="none" stroke="#f3d98b" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"><path class="arr2" d="M4 15h76M68 5l12 10-12 10" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1"/></svg>` : ''}
    <div class="${c}" style="position:relative;width:230px;height:170px;border-radius:20px;background:rgba(255,255,255,.07);border:2px solid rgba(217,180,90,.6);display:flex;flex-direction:column;align-items:center;justify-content:center;gap:8px">
      <div style="width:52px;height:52px;color:#f3d98b">${icon('cal')}</div>
      <div class="kick" style="font-size:22px">${a}</div><div style="font-family:Mont;font-weight:700;font-size:22px;text-align:center;line-height:1.1">${b}</div>
      ${i ? `<div class="stamp" style="position:absolute;left:-26px;right:-26px;bottom:-30px;height:64px;border-radius:14px;background:var(--goldG);color:#0b1f3a;
        display:flex;align-items:center;justify-content:center;gap:8px;font-family:Mont;font-weight:900;font-size:28px;border:3px solid #fff;box-shadow:0 14px 26px rgba(0,0,0,.4)">
        <div style="width:32px;height:32px">${icon('check')}</div>BOLEH CLAIM</div>` : ''}
    </div>`).join('')}</div>`);
S.cta = scene(`<div style="${row}">
  <div class="circ goldfill cc" style="width:140px;height:140px;padding:32px;flex:none">${icon('chat')}</div>
  <div><div class="kick">DM sekarang</div><div class="ttl" style="margin-top:8px">Konsultasi Takaful<br><span class="gtxt">PERCUMA</span></div></div></div>`);

const SCN = [
  ['hook', T.start + .05, T.terlepas], ['sign', T.terlepas, T.setahun - .05], ['year', T.setahun, T.mrtt - .05],
  ['bars', T.mrtt, T.merisau - .25], ['burden', T.merisau - .2, T.bijak - .05], ['sol', T.bijak, T.coverage - .05],
  ['b1', T.coverage, T.lumpsum - .05], ['b2', T.lumpsum, T.ketiga - .05], ['b3', T.ketiga, T.sebab - .05],
  ['many', T.sebab, T.baru - .05], ['claim', T.baru, T.dm - .05], ['cta', T.dm, T.endMain - .02],
];

// ---------- subtitles ----------
const subs = el(`<div id="subs" class="abs"></div>`);
const pages = TL.subs.map(p => {
  const d = document.createElement('div'); d.className = 'page';
  d.innerHTML = p.words.map(w => `<span class="wd${w.key ? ' key' : ''}"><i class="hl"></i>${w.d}</span>`).join('');
  subs.appendChild(d); return { ...p, e: d, ws: [...d.querySelectorAll('.wd')] };
});

// ---------- ending ----------
const ending = el(`<div id="ending" class="abs"><div class="shade"></div>
  <div class="abs box">
    <div class="fls e1">FOLLOW<i>·</i>LIKE<i>&amp;</i>SHARE</div>
    <div class="rule e2"></div>
    <div class="hd e3">${icon('ig')}<small>Instagram</small>@syaliana_soffian</div>
    <div class="hd e4">${icon('tt')}<small>Tiktok</small>@syaliana.soffian</div>
    <div class="dm e5">${icon('chat')}DM for <b class="gold">&nbsp;FREE&nbsp;</b> Consultation for Takaful</div>
  </div></div>`);
const E = [1, 2, 3, 4, 5].map(i => $(ending, '.e' + i));

if (q.has('guides')) { const g = el(`<div id="guides" class="abs"><div class="z"></div><div class="br"></div></div>`); g.style.display = 'block'; }
if (q.has('bg')) document.body.classList.add('bg');

// ---------- per-frame update ----------
window.renderAt = (t) => {
  const inMain = t >= T.start && t < T.endMain;

  // cover: fully visible on frame 0 (thumbnail), wipes away at the end of the first second
  const co = 1 - ease(P(t, T.start - .16, T.start + .04));
  set(cover, co, `translateY(${(1 - co) * -40}px)`);
  const hd = $(cover, '.hd'); hd.style.transform = `scale(${lerp(1.03, 1, outExpo(P(t, 0, .6)))})`; hd.style.transformOrigin = '0 0';
  $(cover, '.bar').style.transform = `scaleX(${.4 + .6 * outExpo(P(t, 0, .5))})`; $(cover, '.bar').style.transformOrigin = '0 50%';

  // persistent chrome
  const ch = win(t, T.start, T.endMain + .05, .5, .3);
  pop3d(topic, ch, { y: -20, rx: -20 });
  topicLine.style.opacity = ch; topicLine.style.transform = `scaleX(${outExpo(P(t, T.start + .2, T.start + 1.2))})`;
  set(wm, 1);

  // ambient icons: pop in, bob + slow 3D sway, dashed rings rotate
  for (const a of AMB) {
    const k = win(t, a.a, a.b, .5, .35, outBack);
    const bob = Math.sin(t * 1.6 + a.ph) * 8, ry = Math.sin(t * .9 + a.ph) * 14;
    set(a.e, clamp(k * 1.5), `translateY(${bob}px) perspective(600px) rotateY(${ry}deg) scale(${k})`);
    a.e.querySelectorAll('.ring').forEach((r, i) => r.style.transform = `rotate(${(i ? -1 : 1) * t * 30 + a.ph * 40}deg)`);
  }

  // left column
  pop3d(stop, win(t, T.stop - .05, T.stop + 1.3, .35, .3, outBack), { y: 30, rx: 0, s: .5 });
  risk.forEach(r => pop3d(r.e, win(t, r.at - .05, T.bijak - .1, .4, .3), { y: 0, rx: 0, s: .9, extra: `translateX(${(1 - outExpo(P(t, r.at - .05, r.at + .4))) * -60}px)` }));
  const ck = win(t, T.coverage + .1, T.sebab - .1, .45, .3);
  pop3d(check, ck, { y: 0, rx: 0, s: .92, extra: `translateX(${(1 - ck) * -50}px) perspective(900px) rotateY(${8 + Math.sin(t * .8) * 3}deg)` });
  checkIt.forEach((it, i) => {
    const k = outBack(P(t, CHECK_AT[i], CHECK_AT[i] + .35)), cb = $(it, '.cb');
    it.style.opacity = .35 + .65 * clamp(k);
    cb.style.background = k > .05 ? 'linear-gradient(180deg,#fbe7a6,#e2bd62 45%,#b98d34)' : 'transparent';
    $(cb, 'svg').style.transform = `scale(${k})`;
  });

  // mid card: shell + scene crossfades
  const mk = win(t, T.start + .05, T.endMain - .02, .5, .3);
  const sway = Math.sin(t * .7) * 2.2, tilt = Math.sin(t * .5 + 1) * 1.5;
  pop3d(mid, mk, { y: 60, rx: 35, s: .9, extra: `rotateY(${sway}deg) rotateX(${tilt}deg)` });
  for (const [id, a, b] of SCN) {
    const k = win(t, a, b, .45, .25);
    set(S[id], k, `translateY(${(1 - k) * 26}px)`); S[id].style.filter = k < 1 ? `blur(${(1 - k) * 6}px)` : 'none';
  }
  // scene internals
  { // sign
    S.sign.querySelectorAll('.sg').forEach((p, i) => p.style.strokeDashoffset = 1 - ease(P(t, T['sign' + (i + 1)], T['sign' + (i + 1)] + .35)));
    const tk = outExpo(P(t, T.term - .15, T.term + .3));
    S.sign.querySelectorAll('.sgc').forEach((c, i) => { const k = outBack(P(t, T['sign' + (i + 1)] - .05, T['sign' + (i + 1)] + .3)); set(c, clamp(k) * (1 - tk), `translateX(${(1 - k) * 40}px)`); });
    set($(S.sign, '.term'), tk, `scale(${lerp(.85, 1, tk)})`);
    const mg = outBack(P(t, T.term - .1, T.term + .4)); set($(S.sign, '.mag'), clamp(mg), `scale(${mg}) translate(${Math.sin(t * 3) * 6}px, ${Math.cos(t * 3) * 4}px)`);
  }
  { // year
    const p = outBack(P(t, T.setahun, T.setahun + .4)); set($(S.year, '.plus'), clamp(p), `scale(${p}) rotate(8deg)`);
    const k = outExpo(P(t, T.tersedar - .1, T.tersedar + .4)); set($(S.year, '.t2'), clamp(.25 + k), `translateX(${(1 - k) * 20}px)`);
  }
  { // bars
    const c = ease(P(t, T.cover10 - .1, T.cover10 + .6)), l = ease(P(t, T.full35 - .05, T.t35 + .45));
    $(S.bars, '.b-cov').style.width = (146 * c) + 'px'; $(S.bars, '.b-loan').style.width = (510 * l) + 'px';
    const vc = $(S.bars, '.v-cov'), vl = $(S.bars, '.v-loan');
    vc.textContent = Math.round(10 * c) + ' TAHUN'; vc.style.left = '12px'; vc.style.opacity = c > .05 ? 1 : 0; vc.style.fontSize = '20px';
    vl.textContent = Math.round(35 * l) + ' TAHUN'; vl.style.left = Math.max(12, 510 * l - 140) + 'px'; vl.style.opacity = l > .1 ? 1 : 0;
    const g = outExpo(P(t, T.t35 + .45, T.t35 + .9)); set($(S.bars, '.gap'), g, `scaleX(${lerp(.6, 1, g)})`); $(S.bars, '.gap').style.transformOrigin = '0 50%';
  }
  { // burden
    const d = P(t, T.hutang - .1, T.hutang + .6), y = lerp(-130, 30, outBounce(d));
    set($(S.burden, '.blk'), clamp(d * 4), `translateY(${y}px) perspective(500px) rotateX(18deg)`);
    const sq = d > .3 ? Math.sin(clamp((d - .3) / .7) * Math.PI) * .12 : 0;
    set($(S.burden, '.wf'), 1, `scaleY(${1 - sq}) scaleX(${1 + sq * .6})`);
    const w = win(t, T.merisau - .1, T.hutang - .05, .4, .2, outBack); set($(S.burden, '.wr'), clamp(w), `scale(${w * (1 + .06 * Math.sin(t * 8))})`);
    set($(S.burden, '.l1'), clamp(.2 + outExpo(P(t, T.isteri - .1, T.isteri + .4))), '');
    set($(S.burden, '.l2'), clamp(.2 + outExpo(P(t, T.hutang - .1, T.hutang + .4))), '');
  }
  { // solution
    $(S.sol, '.rr').style.transform = `rotate(${t * 40}deg)`;
    $(S.sol, '.sw').style.left = lerp(-120, 520, ease(P(t, T.mrttTak, T.mrttTak + .8))) + 'px';
    const k = outBack(P(t, T.apply - .1, T.apply + .4)); set($(S.sol, '.shine'), clamp(.15 + k), `scale(${lerp(.9, 1, clamp(k))})`); $(S.sol, '.shine').style.transformOrigin = '0 50%';
  }
  { // b1
    const f = ease(P(t, T.coverage + .3, T.coverage + 1.1)); $(S.b1, '.ln-flat').style.strokeDashoffset = 1 - f;
    $(S.b1, '.ln-dec').style.opacity = ease(P(t, T.coverage + .1, T.coverage + .6)); $(S.b1, '.tx-dec').style.opacity = ease(P(t, T.menurun - .2, T.menurun + .2));
    $(S.b1, '.tx-flat').style.opacity = f;
  }
  { // b2
    $(S.b2, '.arr').style.strokeDashoffset = 1 - ease(P(t, T.isteriTerima - .3, T.isteriTerima + .2));
    const w = outBack(P(t, T.isteriTerima - .1, T.isteriTerima + .35)); set($(S.b2, '.n-wf'), clamp(w), `scale(${w})`);
    const bk = outBack(P(t, T.bukanBank - .1, T.bukanBank + .35)); set($(S.b2, '.n-bank'), clamp(bk), `scale(${bk})`);
    const c = outBack(P(t, T.lumpsum + .1, T.lumpsum + .45)); set($(S.b2, '.n-cash'), clamp(c), `scale(${c}) rotate(${(1 - c) * -30}deg)`);
  }
  { // b3
    $(S.b3, '.s1').style.width = 300 * ease(P(t, T.baki - .2, T.baki + .6)) + 'px';
    $(S.b3, '.s2').style.width = 240 * ease(P(t, T.instant - .2, T.instant + .5)) + 'px';
    const p = outExpo(P(t, T.pusaka - .2, T.pusaka + .3)); set($(S.b3, '.pz'), clamp(p), `translateY(${(1 - p) * 16}px)`);
  }
  { // many
    S.many.querySelectorAll('.pp').forEach((p, i) => { const k = outBack(P(t, T.sebab + .25 + i * .12, T.sebab + .6 + i * .12)); set(p, clamp(k), `translateY(${(1 - k) * 30 + Math.sin(t * 2.5 + i) * 3}px) scale(${k})`); });
  }
  { // claim
    $(S.claim, '.arr2').style.strokeDashoffset = 1 - ease(P(t, T.esok - .3, T.esok + .2));
    const d2 = outExpo(P(t, T.esok - .15, T.esok + .3)); set($(S.claim, '.d2'), clamp(.2 + d2), `scale(${lerp(.9, 1, d2)})`);
    const st = P(t, T.claim - .05, T.claim + .3); set($(S.claim, '.stamp'), clamp(st * 3), `scale(${lerp(1.8, 1, outExpo(st))}) rotate(-7deg)`);
  }
  { // cta
    const p = 1 + .05 * Math.sin(t * 7); $(S.cta, '.cc').style.transform = `scale(${p})`;
  }

  // subtitles: page rises in, words pop as spoken, active word gets the navy/gold plate
  for (const p of pages) {
    const on = inMain && t >= p.t0 - .02 && t < p.t1;
    if (!on) { p.e.style.visibility = 'hidden'; continue; }
    p.e.style.visibility = 'visible';
    const pk = outExpo(P(t, p.t0 - .02, p.t0 + .2));
    p.e.style.transform = `translateY(calc(-50% + ${(1 - pk) * 18}px))`;
    p.words.forEach((w, i) => {
      const s = p.ws[i], k = P(t, w.t0 - .04, w.t0 + .1);
      const active = t >= w.t0 - .04 && (i === p.words.length - 1 ? t < p.t1 : t < p.words[i + 1].t0 - .04);
      const sc = lerp(.6, 1, outBack(k)) * (active ? 1.08 : 1);
      s.style.opacity = clamp(k * 2); s.style.transform = `translateY(${(1 - outExpo(k)) * 20}px) scale(${sc})`;
      $(s, '.hl').style.opacity = active && !w.key ? 1 : 0;
    });
  }

  // ending card
  const ek = P(t, T.endMain - .05, T.endMain + .25);
  set(ending, clamp(ek * 1.3), '');
  E.forEach((e, i) => { const k = outExpo(P(t, T.endMain + i * .06, T.endMain + .35 + i * .06)); pop3d(e, k, { y: 30, rx: 25, s: .92 }); });
};
await document.fonts.ready;
window.renderAt(q.has('t') ? +q.get('t') : 0);
window.ready = true;
