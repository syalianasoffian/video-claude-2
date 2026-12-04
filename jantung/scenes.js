// Takaful "Serangan jantung umur 35" — 9:16 animated infographic.
// Deterministic: window.renderAt(t) draws the frame at time t (seconds).
// Safe zone (TikTok / Reels): x 120–960, y 220–1440; lower area kept left of x≈930.
(async () => {
const DATA = await (await fetch('/build/jantung/words.json')).json();
const DUR = DATA.duration;
// Scene timings below are authored on the v1 timeline; map current audio time -> v1 time.
const TMAP = (await (await fetch('/jantung/timemap.json')).json()).map;
const toV1 = t => { for (let i = 1; i < TMAP.length; i++) { const [o0, n0] = TMAP[i - 1], [o1, n1] = TMAP[i];
  if (t <= n1) return n1 > n0 ? o0 + (o1 - o0) * (t - n0) / (n1 - n0) : o1; }
  const [oL, nL] = TMAP[TMAP.length - 1]; return oL + (t - nL); };

// ---------- helpers ----------
const cl = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const E = {
  out: x => 1 - Math.pow(1 - x, 3),
  back: x => { const c1 = 1.8, c3 = c1 + 1; return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); },
  io: x => x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2,
};
const k = (t, a, d = .5, e = E.out) => e(cl((t - a) / d));
const lerp = (a, b, x) => a + (b - a) * x;
const $ = s => document.querySelector(s);
function add(parent, html, css, cls = '') {
  const d = document.createElement('div'); d.className = 'abs c ' + cls; d.style.cssText = css; d.innerHTML = html; parent.appendChild(d); return d;
}
const box = (l, t, w, h) => `left:${l}px;top:${t}px;width:${w}px;height:${h}px;`;
function st(e, { o = 1, x = 0, y = 0, s = 1, r = 0 } = {}) {
  e.style.opacity = o; e.style.transform = `translate(${x}px,${y}px) scale(${s}) rotate(${r}deg)`;
}
const pop = (e, t, a, extra = {}) => { const q = k(t, a, .5, E.back); st(e, { o: cl((t - a) / .12), s: .3 + .7 * q, ...extra }); return q; };
const rise = (e, t, a, dy = 70, extra = {}) => { const q = k(t, a, .55); st(e, { o: q, y: (1 - q) * dy, ...extra }); return q; };
const show = (e, t, a, extra = {}) => { st(e, { o: k(t, a, .3), ...extra }); };

// ---------- icons (viewBox 0 0 100 100 unless noted) ----------
const C = { navy: '#0b1f45', navy2: '#1c3c7c', gold: '#f2b83b', gold2: '#ffd66b', red: '#ff5a5f', white: '#fff', skin: '#f3c9a1', mute: '#9fb0d0' };
const svg = (inner, vb = '0 0 100 100') => `<svg viewBox="${vb}" width="100%" height="100%">${inner}</svg>`;
const I = {
  heart: (f = C.red) => svg(`<path d="M50 90C22 68 5 51 5 32 5 17 17 7 31 7c9 0 15 5 19 11 4-6 10-11 19-11 14 0 26 10 26 25 0 19-17 36-45 58z" fill="${f}"/>
    <path d="M22 22c-6 3-9 9-9 15" stroke="#fff" stroke-opacity=".55" stroke-width="5" stroke-linecap="round" fill="none"/>`),
  heartEcg: () => svg(`<path d="M50 90C22 68 5 51 5 32 5 17 17 7 31 7c9 0 15 5 19 11 4-6 10-11 19-11 14 0 26 10 26 25 0 19-17 36-45 58z" fill="${C.red}"/>
    <polyline points="14,44 32,44 38,32 45,58 52,26 58,50 64,44 86,44" fill="none" stroke="#fff" stroke-width="6" stroke-linejoin="round" stroke-linecap="round"/>`),
  check: (f = C.gold, c = C.navy) => svg(`<circle cx="50" cy="50" r="46" fill="${f}"/><path d="M28 52l15 15 30-32" fill="none" stroke="${c}" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/>`),
  cross: (f = '#5d6f92') => svg(`<circle cx="50" cy="50" r="46" fill="${f}"/><path d="M33 33l34 34M67 33L33 67" stroke="#fff" stroke-width="10" stroke-linecap="round"/>`),
  alert: (f = C.gold, c = C.navy) => svg(`<path d="M50 6L96 88H4z" fill="${f}" stroke="${f}" stroke-width="8" stroke-linejoin="round"/><rect x="45" y="34" width="10" height="30" rx="5" fill="${c}"/><circle cx="50" cy="75" r="6" fill="${c}"/>`),
  cig: () => svg(`<rect x="6" y="40" width="58" height="13" rx="3" fill="#fff" stroke="${C.navy}" stroke-width="3"/><rect x="50" y="40" width="14" height="13" fill="${C.gold}" stroke="${C.navy}" stroke-width="3"/>
    <rect x="6" y="40" width="7" height="13" fill="${C.red}"/><path d="M10 34c-4-6 4-9 0-16M20 34c-4-6 4-9 0-16" stroke="${C.mute}" stroke-width="4" fill="none" stroke-linecap="round"/>
    <rect x="70" y="22" width="18" height="62" rx="8" fill="${C.navy}"/><rect x="74" y="14" width="10" height="12" rx="3" fill="${C.navy2}"/><circle cx="79" cy="64" r="4" fill="${C.gold}"/>`),
  burger: () => svg(`<path d="M12 46c0-20 18-30 38-30s38 10 38 30z" fill="${C.gold}"/><circle cx="36" cy="30" r="2.5" fill="#fff"/><circle cx="52" cy="25" r="2.5" fill="#fff"/><circle cx="64" cy="33" r="2.5" fill="#fff"/>
    <path d="M10 52q10-8 20 0t20 0 20 0 20 0" stroke="#6cc070" stroke-width="7" fill="none" stroke-linecap="round"/><rect x="10" y="58" width="80" height="13" rx="6" fill="#7a4b2a"/><path d="M12 76h76c0 8-6 12-14 12H26c-8 0-14-4-14-12z" fill="${C.gold}"/>`),
  scale: () => svg(`<rect x="10" y="22" width="80" height="68" rx="16" fill="${C.navy}"/><path d="M26 50a24 24 0 0 1 48 0z" fill="#fff"/><path d="M50 50L64 34" stroke="${C.red}" stroke-width="5" stroke-linecap="round"/><circle cx="50" cy="50" r="4" fill="${C.navy}"/>
    <rect x="30" y="64" width="40" height="8" rx="4" fill="${C.gold}"/>`),
  moon: () => svg(`<path d="M62 12a38 38 0 1 0 26 58A32 32 0 0 1 62 12z" fill="${C.navy}"/><text x="58" y="44" font-family="Inter" font-weight="900" font-size="22" fill="${C.gold}">Z</text><text x="74" y="28" font-family="Inter" font-weight="900" font-size="16" fill="${C.gold}">z</text>`),
  stress: () => svg(`<path d="M24 58c-12 0-18-8-18-17s8-17 18-16c3-10 12-16 22-16 12 0 21 8 23 18 11 0 19 7 19 16s-8 15-17 15z" fill="${C.navy}"/><path d="M52 52l-12 22h12l-8 20 22-28H54l8-14z" fill="${C.gold}"/>`),
  magnifier: () => svg(`<circle cx="42" cy="42" r="28" fill="rgba(255,255,255,.25)" stroke="${C.gold}" stroke-width="10"/><path d="M63 63l24 24" stroke="${C.gold}" stroke-width="13" stroke-linecap="round"/>`),
  house: () => svg(`<path d="M10 48L50 14l40 34" fill="none" stroke="${C.navy}" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/><path d="M20 44v44h60V44L50 20z" fill="${C.navy}"/><rect x="42" y="60" width="16" height="28" rx="3" fill="${C.gold}"/>`),
  car: () => svg(`<path d="M12 62l8-22c2-6 6-9 12-9h36c6 0 10 3 12 9l8 22v16H12z" fill="${C.navy}"/><path d="M26 44l4-8h40l4 8z" fill="#cfe0ff"/><circle cx="30" cy="78" r="10" fill="${C.gold}" stroke="${C.navy}" stroke-width="4"/><circle cx="70" cy="78" r="10" fill="${C.gold}" stroke="${C.navy}" stroke-width="4"/>`),
  bill: () => svg(`<path d="M20 8h46l16 16v68H20z" fill="${C.navy}"/><path d="M66 8v16h16" fill="${C.navy2}"/><text x="51" y="58" text-anchor="middle" font-family="Inter" font-weight="900" font-size="24" fill="${C.gold}">RM</text><rect x="32" y="70" width="38" height="6" rx="3" fill="#fff" opacity=".7"/>`),
  shield: (inner = '') => svg(`<path d="M50 4l40 14v28c0 26-17 43-40 52C27 89 10 72 10 46V18z" fill="${C.gold}"/><path d="M50 14l30 10v22c0 20-12 33-30 41-18-8-30-21-30-41V24z" fill="${C.navy}"/>${inner}`),
  shieldRM: () => I.shield(`<text x="50" y="60" text-anchor="middle" font-family="Inter" font-weight="900" font-size="26" fill="${C.gold}">RM</text>`),
  shieldHeart: () => I.shield(`<path d="M50 70C38 61 30 54 30 45c0-6 5-11 11-11 4 0 7 2 9 5 2-3 5-5 9-5 6 0 11 5 11 11 0 9-8 16-20 25z" fill="${C.red}"/>`),
  shieldCheck: () => I.shield(`<path d="M34 50l11 11 22-22" fill="none" stroke="${C.gold}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>`),
  wallet: () => svg(`<rect x="8" y="24" width="84" height="60" rx="12" fill="${C.gold}"/><rect x="8" y="24" width="84" height="16" rx="8" fill="#d99a1f"/><rect x="58" y="46" width="34" height="20" rx="8" fill="${C.navy}"/><circle cx="70" cy="56" r="4" fill="${C.gold}"/>`),
  ig: () => svg(`<rect x="8" y="8" width="84" height="84" rx="26" fill="none" stroke="#fff" stroke-width="9"/><circle cx="50" cy="50" r="19" fill="none" stroke="#fff" stroke-width="9"/><circle cx="73" cy="27" r="6" fill="#fff"/>`),
  tt: () => svg(`<path d="M56 8h15c1 12 9 20 21 21v15c-8 0-15-3-21-7v31c0 16-13 26-27 26S17 84 17 69s12-27 27-27c2 0 3 0 5 .5v15.5c-1.5-.6-3-.9-5-.9-7 0-12 5-12 12s5 12 12 12 12-5 12-12z" fill="#fff"/>`),
};
// flat character (viewBox 0 0 100 160)
function person({ shirt = C.navy2, hair = '#2b1d14', hijab = null, mood = 'smile', skin = C.skin } = {}) {
  const mouth = mood === 'sad' ? `<path d="M42 66q8-6 16 0" stroke="${C.navy}" stroke-width="3" fill="none" stroke-linecap="round"/>`
    : mood === 'pain' ? `<ellipse cx="50" cy="65" rx="5" ry="4" fill="${C.navy}"/>`
    : `<path d="M41 61q9 8 18 0" stroke="${C.navy}" stroke-width="3" fill="none" stroke-linecap="round"/>`;
  const head = hijab
    ? `<path d="M20 58c0-24 13-36 30-36s30 12 30 36c0 20-10 33-30 40-20-7-30-20-30-40z" fill="${hijab}"/><circle cx="50" cy="56" r="19" fill="${skin}"/>`
    : `<rect x="43" y="72" width="14" height="14" fill="${skin}"/><circle cx="50" cy="52" r="23" fill="${skin}"/><path d="M26 50c0-20 11-28 25-28 15 0 25 9 24 28-4-10-13-15-24-14-11 0-21 5-25 14z" fill="${hair}"/>`;
  return svg(`<path d="M16 160v-46c0-20 15-32 34-32s34 12 34 32v46z" fill="${shirt}"/>${head}
    <circle cx="42" cy="54" r="3" fill="${C.navy}"/><circle cx="58" cy="54" r="3" fill="${C.navy}"/>${mouth}`, '0 0 100 160');
}

// ---------- background particles (kept inside the safe zone) ----------
let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const dots = [...Array(22)].map(() => {
  const d = document.createElement('div'); d.className = 'dot'; $('#dots').appendChild(d);
  return { d, x: 140 + rnd() * 780, y: 240 + rnd() * 1170, sp: 8 + rnd() * 18, ph: rnd() * 6.28, s: .4 + rnd() * .9 };
});

// ---------- watermark ----------
$('#wm').innerHTML = `<span>${I.ig()}@syaliana_soffian</span><span>${I.tt()}@syaliana.soffian</span>`;

// ---------- scenes ----------
const R = $('#scenes');
const scenes = [];
function scene(a, b, chip, build, upd) { const root = document.createElement('div'); root.className = 'scene'; R.appendChild(root); const ctx = build(root); scenes.push({ a, b, chip, root, ctx, upd }); }
const pill = (txt, bg = C.gold, fg = C.navy, fs = 28) => `<div class="flex" style="height:100%;border-radius:999px;background:${bg};color:${fg};font-weight:900;font-size:${fs}px;letter-spacing:.04em">${txt}</div>`;

// S0 COVER — the 1-second hook before narration
scene(-1, 1.0, null, r => {
  const o = {};
  o.tag = add(r, pill('⚠&nbsp; BUKAN UNTUK ORANG TUA SAHAJA', C.red, '#fff', 30), box(150, 260, 780, 74));
  o.umur = add(r, `<div class="big" style="font-size:96px;line-height:1">UMUR</div>`, box(150, 380, 420, 100));
  o.n35 = add(r, `<div class="big goldt" style="font-size:330px;line-height:.82;text-shadow:0 10px 40px rgba(242,184,59,.35)">35</div>`, box(140, 480, 460, 290));
  o.heart = add(r, I.heartEcg(), box(600, 410, 330, 330));
  o.l1 = add(r, `<div class="big" style="font-size:88px;line-height:1.02">KENA SERANGAN<br>JANTUNG?</div>`, box(150, 800, 800, 190));
  o.box = add(r, `<div class="hl flex" style="height:100%;font-weight:800;font-size:42px;gap:20px;padding:0 26px">
      <div style="width:70px;height:70px;flex:none">${I.shieldRM()}</div><div>Siapa tanggung keluarga<br>&amp; komitmen anda?</div></div>`, box(150, 1020, 780, 170));
  return o;
}, (o, t) => {
  const beat = Math.pow(Math.max(0, Math.sin(t * 7.5)), 8);
  st(o.tag, { s: 1 + .03 * beat }); st(o.umur); st(o.n35); st(o.l1); st(o.box);
  st(o.heart, { s: 1 + .08 * beat });
});

// S1 HOOK — counter + heartbeat
scene(1.0, 4.2, ['01', 'REALITI'], r => {
  const o = {};
  o.ecg = add(r, `<svg viewBox="0 0 840 200" width="810" height="193"><polyline id="ecg1" points="0,100 230,100 270,100 295,40 325,170 355,10 385,150 410,100 520,100 560,100 585,60 610,130 635,100 840,100"
    fill="none" stroke="${C.gold}" stroke-width="9" stroke-linejoin="round" stroke-linecap="round" stroke-dasharray="1400" stroke-dashoffset="1400"/></svg>`, box(135, 474, 810, 193));
  o.heart = add(r, I.heart(), box(390, 380, 300, 300));
  o.q = add(r, `<div class="flex big" style="height:100%;border-radius:50%;background:${C.gold};color:${C.navy};font-size:88px">?</div>`, box(660, 360, 120, 120));
  o.num = add(r, `<div class="flex" style="gap:26px;height:100%"><span id="c35" class="big goldt" style="font-size:250px;line-height:1">0</span>
      <span style="font-weight:900;font-size:64px;line-height:1">TAHUN<br><span style="color:${C.mute};font-size:40px">masih muda</span></span></div>`, box(120, 740, 840, 260));
  return o;
}, (o, t) => {
  $('#ecg1').style.strokeDashoffset = 1400 * (1 - k(t, 1.05, 1.2, E.io));
  const beat = Math.pow(Math.max(0, Math.sin((t - 1) * 7)), 10);
  pop(o.heart, t, 1.05); o.heart.style.transform += ` scale(${1 + .1 * beat})`;
  show(o.ecg, t, 1.0);
  const n = Math.round(35 * k(t, 1.2, 1.0, E.out)); $('#c35').textContent = n;
  rise(o.num, t, 1.15);
  pop(o.q, t, 3.5, { r: Math.sin(t * 5) * 6 * k(t, 3.5, .3) });
});

// S2 PROBLEM — young people think they're safe
scene(4.2, 9.0, ['02', 'SALAH FAHAM'], r => {
  const o = {};
  o.p = add(r, person({ shirt: C.navy2 }), box(150, 520, 290, 464));
  o.b1 = add(r, '', box(430, 610, 26, 26) + `border-radius:50%;background:#fff`);
  o.b2 = add(r, '', box(458, 560, 40, 40) + `border-radius:50%;background:#fff`);
  o.bub = add(r, `<div class="card flex" style="height:100%;flex-direction:column;gap:10px;padding:20px">
      <div style="font-weight:900;font-size:44px;line-height:1.1;text-align:center">“Saya masih muda.<br>Sihat je!”</div>
      <div style="display:flex;gap:10px;align-items:center;font-weight:800;font-size:28px;color:#3c5a8f"><div style="width:40px;height:40px">${I.check('#2fb36b', '#fff')}</div>Rasa selamat</div></div>`, box(480, 330, 480, 260));
  o.qm = add(r, `<div class="flex big" style="height:100%;border-radius:50%;background:${C.red};color:#fff;font-size:62px">?</div>`, box(848, 300, 92, 92));
  o.look = add(r, `<div class="hl" style="height:100%;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:14px">
      <div style="display:flex;gap:16px;align-items:center"><div style="width:88px;height:88px">${I.magnifier()}</div>
      <div style="font-weight:900;font-size:46px;line-height:1.05">Semak<br><span class="goldt">gaya hidup</span></div></div>
      <div style="display:flex;gap:18px">${[I.cig(), I.burger(), I.moon(), I.stress()].map(s => `<div style="width:64px;height:64px;background:#fff;border-radius:16px;padding:8px">${s}</div>`).join('')}</div></div>`,
    box(480, 640, 450, 330));
  return o;
}, (o, t) => {
  rise(o.p, t, 4.25, 80);
  pop(o.b1, t, 4.6); pop(o.b2, t, 4.75);
  pop(o.bub, t, 4.9, { o: lerp(1, .55, k(t, 6.1, .3)) * cl((t - 4.9) / .12) });
  pop(o.qm, t, 6.15);
  pop(o.look, t, 6.4);
});

// S3 RISK FACTORS — five icon cards + filling risk meter
const RISK = [[I.cig(), 'Merokok<br>&amp; vape', 9.06], [I.burger(), 'Makan<br>tak sihat', 10.02], [I.scale(), 'Berat<br>berlebihan', 11.74], [I.moon(), 'Kurang<br>tidur', 13.64], [I.stress(), 'Tekanan<br>&amp; stres', 14.60]];
scene(9.0, 15.55, ['03', 'FAKTOR RISIKO'], r => {
  const o = { cards: [] };
  const pos = [[135, 330], [420, 330], [705, 330], [277, 600], [563, 600]];
  RISK.forEach(([ic, lb], i) => o.cards.push(add(r, `<div class="card" style="height:100%;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:12px">
      <div style="width:110px;height:110px">${ic}</div><div class="lbl" style="font-size:29px">${lb}</div></div>`, box(pos[i][0], pos[i][1], 240, 245))));
  o.meter = add(r, `<div class="dcard" style="height:100%;padding:22px 34px">
      <div style="display:flex;justify-content:space-between;font-weight:800;font-size:28px;letter-spacing:.08em"><span>RISIKO JANTUNG</span><span id="rlv" class="goldt">RENDAH</span></div>
      <div style="margin-top:16px;height:40px;border-radius:20px;background:rgba(255,255,255,.12);overflow:hidden"><div id="rfill" style="height:100%;width:10%;border-radius:20px;background:linear-gradient(90deg,${C.gold},${C.red})"></div></div></div>`,
    box(120, 880, 840, 160));
  return o;
}, (o, t) => {
  o.cards.forEach((c, i) => pop(c, t, RISK[i][2] - .05));
  rise(o.meter, t, 9.1, 40);
  let lv = .08; RISK.forEach((r, i) => { lv = lerp(lv, .2 + .8 * (i + 1) / 5, k(t, r[2] + .1, .5)); });
  $('#rfill').style.width = (lv * 100).toFixed(1) + '%';
  $('#rlv').textContent = lv < .4 ? 'RENDAH' : lv < .75 ? 'SEDERHANA' : 'TINGGI';
  $('#rlv').style.color = lv < .75 ? C.gold : C.red;
});

// S4 "I feel fine" — checklist, then the hidden risk
const CHK = [['Badan rasa okey', 16.08], ['Tiada simptom', 17.58], ['Tiada sakit', 18.52]];
scene(15.55, 20.15, ['04', 'RASA OKEY?'], r => {
  const o = { rows: [] };
  o.p = add(r, person({ shirt: C.navy2 }), box(130, 400, 270, 432));
  o.card = add(r, `<div class="card" style="height:100%"></div>`, box(420, 370, 540, 450));
  CHK.forEach(([txt], i) => o.rows.push(add(r, `<div style="display:flex;align-items:center;gap:22px;height:100%;color:${C.navy};font-weight:900;font-size:38px">
      <div style="width:72px;height:72px;flex:none">${I.check('#2fb36b', '#fff')}</div>${txt}</div>`, box(455, 410 + i * 135, 480, 100))));
  o.alert = add(r, `<div class="hl" style="height:100%;display:flex;align-items:center;gap:26px;padding:0 34px;background:rgba(255,90,95,.14);border-color:${C.red}">
      <div style="width:96px;height:96px;flex:none">${I.alert(C.red, '#fff')}</div>
      <div style="font-weight:900;font-size:44px;line-height:1.08">Hakikatnya: risiko<br>boleh <span style="color:${C.red}">tersembunyi</span></div></div>`, box(120, 870, 840, 180));
  return o;
}, (o, t) => {
  rise(o.p, t, 15.6); rise(o.card, t, 15.65, 50);
  const dim = lerp(1, .4, k(t, 18.95, .3));
  o.rows.forEach((e, i) => pop(e, t, CHK[i][1] - .05, { o: cl((t - CHK[i][1] + .05) / .12) * dim }));
  pop(o.alert, t, 19.0);
});

// S5 FACT — not only older people (qualitative bar chart, no fake numbers)
const AGES = ['20-an', '30-an', '40-an', '50-an', '60+'];
scene(20.15, 23.75, ['05', 'FAKTA'], r => {
  const o = { bars: [] };
  o.card = add(r, `<div class="dcard" style="height:100%"></div>`, box(120, 330, 840, 660));
  o.title = add(r, `<div style="font-weight:800;font-size:30px;color:${C.mute};text-align:center">Siapa boleh kena serangan jantung?</div>`, box(140, 360, 800, 50));
  AGES.forEach((a, i) => {
    const x = 190 + i * 144, h = [.34, .46, .62, .8, 1][i] * 330;
    o.bars.push(add(r, `<div class="bar" style="height:100%;border-radius:18px 18px 6px 6px;background:#3a5a9c"></div>`, box(x, 900 - h, 100, h) + 'transform-origin:50% 100%'));
    add(r, `<div style="text-align:center;font-weight:800;font-size:28px">${a}</div>`, box(x - 20, 915, 140, 40));
  });
  o.call = add(r, pill('Orang muda pun boleh kena!', C.gold, C.navy, 34), box(150, 440, 560, 80));
  o.arrow = add(r, `<svg viewBox="0 0 120 130" width="120" height="130"><path d="M30 6 C30 60 60 80 88 110" stroke="${C.gold}" stroke-width="9" fill="none" stroke-linecap="round"/>
      <path d="M66 112 L92 116 L90 90" stroke="${C.gold}" stroke-width="9" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>`, box(260, 525, 120, 130));
  o.old = add(r, pill('Bukan hanya warga emas', 'rgba(255,255,255,.14)', '#fff', 26), box(590, 360 + 70, 340, 64));
  return o;
}, (o, t) => {
  rise(o.card, t, 20.2, 30); show(o.title, t, 20.25);
  const young = k(t, 21.3, .4);
  o.bars.forEach((b, i) => {
    const g = k(t, 20.3 + i * .12, .6, E.out); b.style.opacity = 1; b.style.transform = `scaleY(${g})`;
    const isYoung = i < 2;
    b.firstChild.style.background = isYoung ? `color-mix(in srgb, ${C.gold} ${young * 100}%, #3a5a9c)` : (i >= 3 ? '#6f8cc7' : '#3a5a9c');
  });
  pop(o.old, t, 21.2); o.old.style.opacity *= 1 - k(t, 21.9, .3);
  pop(o.call, t, 22.0); show(o.arrow, t, 22.2, { s: .9 + .1 * k(t, 22.2, .4) });
});

// S6 IMAGINE — family + commitments, then sudden heart attack
const COMM = [[I.house(), 'Rumah', 28.31], [I.car(), 'Kereta', 28.55], [I.bill(), 'Bil &amp; yuran', 28.8]];
scene(23.75, 33.85, ['06', 'BAYANGKAN'], r => {
  const o = { comm: [], bang: [] };
  o.wife = add(r, person({ hijab: '#e7a93a', shirt: '#2a4f96' }), box(160, 470, 220, 352));
  o.kid1 = add(r, person({ shirt: C.gold, hair: '#3a2618' }), box(720, 590, 130, 208));
  o.kid2 = add(r, person({ shirt: '#6f8cc7', hijab: '#f6e2b3' }), box(830, 612, 116, 186));
  o.man = add(r, person({ shirt: C.navy2 }), box(400, 380, 280, 448));
  o.manSad = add(r, person({ shirt: C.navy2, mood: 'pain' }), box(400, 380, 280, 448));
  o.p35 = add(r, pill('ANDA · 35'), box(420, 840, 240, 56));
  o.pW = add(r, pill('Isteri', '#fff'), box(190, 840, 160, 56));
  o.pK = add(r, pill('Anak-anak', '#fff'), box(718, 840, 230, 56));
  COMM.forEach(([ic, lb], i) => {
    o.comm.push(add(r, `<div class="card" style="height:100%;display:flex;align-items:center;gap:16px;padding:0 18px"><div style="width:72px;height:72px;flex:none">${ic}</div>
      <div style="font-weight:900;font-size:28px;line-height:1.05">${lb}</div></div>`, box(135 + i * 285, 920, 240, 120)));
    o.bang.push(add(r, `<div class="flex big" style="height:100%;border-radius:50%;background:${C.red};color:#fff;font-size:34px">!</div>`, box(135 + i * 285 + 200, 902, 48, 48)));
  });
  o.hb = add(r, `<div style="height:100%;border-radius:50%;background:#fff;padding:14px;box-shadow:0 0 0 10px rgba(255,90,95,.35)">${I.heartEcg()}</div>`, box(475, 620, 130, 130));
  o.ban = add(r, pill('⚠&nbsp; SERANGAN JANTUNG!', C.red, '#fff', 46), box(150, 320, 780, 96));
  return o;
}, (o, t) => {
  const hit = k(t, 30.3, .25);
  const dim = lerp(1, .45, hit);
  rise(o.man, t, 23.8, 80, { o: k(t, 23.8, .5) * (1 - k(t, 30.3, .2)) });
  st(o.manSad, { o: k(t, 30.3, .2), r: Math.sin(t * 30) * 2 * (k(t, 30.3, .1) - k(t, 30.9, .2)) });
  pop(o.p35, t, 25.45);
  pop(o.wife, t, 26.9, { o: cl((t - 26.9) / .12) * dim }); pop(o.pW, t, 27.0, { o: cl((t - 27) / .12) * dim });
  pop(o.kid1, t, 27.55, { o: cl((t - 27.55) / .12) * dim }); pop(o.kid2, t, 27.7, { o: cl((t - 27.7) / .12) * dim });
  pop(o.pK, t, 27.75, { o: cl((t - 27.75) / .12) * dim });
  o.comm.forEach((c, i) => pop(c, t, COMM[i][2], { o: cl((t - COMM[i][2]) / .12) * lerp(1, .7, hit), x: Math.sin(t * 40 + i) * 4 * (k(t, 32.8, .1) - k(t, 33.4, .3)) }));
  o.bang.forEach((b, i) => pop(b, t, 32.8 + i * .12));
  const beat = Math.pow(Math.max(0, Math.sin(t * 9)), 6);
  pop(o.hb, t, 30.4); if (t > 30.4) o.hb.style.transform += ` scale(${1 + .12 * beat})`;
  pop(o.ban, t, 32.2);
});

// S7 IMPACT — income counter + before/after bars
const IMP = [['Kesihatan', 35.31, 36.37], ['Pendapatan', 37.65, 37.9], ['Kewangan<br>keluarga', 38.67, 39.9]];
scene(33.85, 40.95, ['07', 'KESAN KEWANGAN'], r => {
  const o = { rows: [] };
  o.cnt = add(r, `<div class="card" style="height:100%;padding:24px 36px;display:flex;flex-direction:column;justify-content:center">
      <div style="font-weight:800;font-size:30px;color:#3c5a8f">Pendapatan bulanan*</div>
      <div style="display:flex;align-items:center;gap:24px"><div id="rm" class="big" style="font-size:118px;line-height:1.05">RM 5,000</div>
      <svg id="dn" viewBox="0 0 60 80" width="70" height="92" style="opacity:0"><path d="M30 6v60M8 46l22 24 22-24" stroke="${C.red}" stroke-width="12" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg></div>
      <div style="font-weight:700;font-size:22px;color:#7d8daa">*contoh ilustrasi · jika tak boleh bekerja</div></div>`, box(120, 330, 840, 280));
  o.panel = add(r, `<div class="dcard" style="height:100%"></div>`, box(120, 640, 840, 410));
  o.hdr = add(r, `<div style="display:flex;justify-content:flex-end;gap:16px;font-weight:800;font-size:24px;letter-spacing:.08em;color:${C.mute}">
      <span><span style="color:${C.gold}">■</span> SEBELUM</span><span><span style="color:${C.red}">■</span> SELEPAS</span></div>`, box(150, 660, 780, 40));
  IMP.forEach(([lb], i) => o.rows.push(add(r, `<div style="display:flex;align-items:center;height:100%;gap:20px">
      <div style="width:230px;font-weight:900;font-size:32px;line-height:1.05">${lb}</div>
      <div style="flex:1;height:52px;border-radius:26px;background:rgba(255,255,255,.1);overflow:hidden"><div class="f" style="height:100%;width:100%;border-radius:26px;background:${C.gold}"></div></div></div>`,
    box(150, 715 + i * 108, 780, 96))));
  return o;
}, (o, t) => {
  rise(o.cnt, t, 33.95, 50); rise(o.panel, t, 34.0, 50); show(o.hdr, t, 34.1);
  const drop = k(t, 37.75, .9, E.io);
  $('#rm').textContent = 'RM ' + Math.round(5000 * (1 - drop)).toLocaleString('en-US');
  $('#rm').style.color = drop > .02 ? C.red : C.navy;
  $('#dn').style.opacity = k(t, 37.75, .3); $('#dn').style.transform = `translateY(${Math.sin(t * 8) * 6 * k(t, 37.75, .3)}px)`;
  o.rows.forEach((e, i) => {
    rise(e, t, IMP[i][1] - .05, 40);
    const d = k(t, IMP[i][2], .7, E.io), f = e.querySelector('.f');
    f.style.width = lerp(100, 18, d) + '%';
    f.style.background = d > .05 ? `color-mix(in srgb, ${C.red} ${d * 100}%, ${C.gold})` : C.gold;
  });
});

// S8 TWO THINGS — health + financial risk
scene(40.95, 48.35, ['08', 'PENYELESAIAN'], r => {
  const o = {};
  o.two = add(r, `<div class="flex big" style="height:100%;border-radius:50%;background:${C.gold};color:${C.navy};font-size:150px;box-shadow:0 0 0 14px rgba(242,184,59,.18)">2</div>`, box(445, 330, 190, 190));
  o.sub = add(r, `<div style="text-align:center;font-weight:900;font-size:44px">perkara yang <span class="goldt">perlu dijaga</span></div>`, box(120, 545, 840, 60));
  o.p1 = add(r, `<div class="card" style="height:100%;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:16px;padding:20px">
      <div style="width:150px;height:150px">${I.heartEcg()}</div><div class="lbl" style="font-size:40px;font-weight:900">1. Jaga<br>kesihatan</div>
      <div style="font-weight:700;font-size:24px;color:#3c5a8f;text-align:center">makan · tidur · senaman</div></div>`, box(120, 640, 400, 410));
  o.p2 = add(r, `<div style="height:100%;border-radius:30px;background:${C.navy};border:4px solid ${C.gold};display:flex;flex-direction:column;align-items:center;justify-content:center;gap:16px;padding:20px">
      <div style="width:150px;height:150px">${I.shieldRM()}</div><div class="lbl" style="font-size:40px;font-weight:900">2. Urus risiko<br><span class="goldt">kewangan</span></div>
      <div style="font-weight:700;font-size:24px;color:${C.mute};text-align:center">lindungi pendapatan</div></div>`, box(560, 640, 400, 410));
  return o;
}, (o, t) => {
  pop(o.two, t, 41.5); rise(o.sub, t, 41.85, 30);
  pop(o.p1, t, 43.9); o.p1.style.transform += ` scale(${1 + .02 * (k(t, 44.0, .3) - k(t, 45.6, .3))})`;
  pop(o.p2, t, 45.85); o.p2.firstChild.style.boxShadow = `0 0 ${40 * k(t, 46.4, .4)}px rgba(242,184,59,.55)`;
});

// S9 TAKAFUL — protection flow + afford/need balance
scene(48.35, 52.85, ['09', 'TAKAFUL'], r => {
  const o = {};
  const node = (ic, lb, l, sz, gold) => add(r, `<div style="width:${sz}px;height:${sz}px;margin:0 auto;border-radius:50%;background:${gold ? 'rgba(242,184,59,.16)' : '#fff'};border:4px solid ${gold ? C.gold : '#fff'};padding:${sz * .18}px">${ic}</div>
      <div style="margin-top:14px;text-align:center;font-weight:900;font-size:32px">${lb}</div>`, box(l, 330, 230, sz + 60));
  o.n1 = node(person({ shirt: C.navy2 }), 'Anda', 110, 170);
  o.n2 = node(I.shieldCheck(), '<span class="goldt">TAKAFUL</span>', 425, 230, true);
  o.n3 = node(svg(`<g transform="translate(0,8) scale(.52)">${person({ hijab: '#e7a93a', shirt: '#2a4f96' }).replace(/<\/?svg[^>]*>/g, '')}</g><g transform="translate(48,34) scale(.38)">${person({ shirt: C.gold }).replace(/<\/?svg[^>]*>/g, '')}</g><g transform="translate(74,40) scale(.33)">${person({ shirt: '#6f8cc7' }).replace(/<\/?svg[^>]*>/g, '')}</g>`), 'Keluarga', 740, 170);
  o.ar = add(r, `<svg viewBox="0 0 840 60" width="840" height="60"><g stroke="${C.gold}" stroke-width="8" stroke-linecap="round" fill="none">
      <path id="a1" d="M202 30H290" stroke-dasharray="14 16"/><path d="M280 14l18 16-18 16"/><path id="a2" d="M547 30H632" stroke-dasharray="14 16"/><path d="M622 14l18 16-18 16"/></g></svg>`, box(120, 400, 840, 60));
  o.scale = add(r, `<svg viewBox="0 0 840 360" width="840" height="360">
      <path d="M380 340h80l-40-60z" fill="${C.gold}"/><rect x="414" y="110" width="12" height="190" fill="${C.gold}"/>
      <g id="beam"><rect x="150" y="100" width="540" height="16" rx="8" fill="#fff"/><circle cx="420" cy="108" r="16" fill="${C.gold}"/>
        <g id="panL"><path d="M170 108L120 210M170 108L220 210" stroke="#fff" stroke-width="4"/><path d="M95 210h150c0 30-30 44-75 44s-75-14-75-44z" fill="#fff"/></g>
        <g id="panR"><path d="M670 108L620 210M670 108L720 210" stroke="#fff" stroke-width="4"/><path d="M595 210h150c0 30-30 44-75 44s-75-14-75-44z" fill="#fff"/></g></g></svg>`, box(120, 640, 840, 360));
  o.wal = add(r, `<div style="width:100%;height:100%">${I.wallet()}</div>`, box(240, 752, 100, 100));
  o.shd = add(r, `<div style="width:100%;height:100%">${I.shieldHeart()}</div>`, box(740, 752, 100, 100));
  o.wl = add(r, `<div style="text-align:center;font-weight:900;font-size:38px">Mampu</div>`, box(190, 905, 200, 50));
  o.sl = add(r, `<div style="text-align:center;font-weight:900;font-size:38px">Perlu</div>`, box(690, 905, 200, 50));
  o.ok = add(r, pill('✓ Ikut kemampuan &amp; keperluan', C.gold, C.navy, 32), box(170, 1000, 740, 70));
  return o;
}, (o, t) => {
  pop(o.n1, t, 48.4); pop(o.n2, t, 48.8); pop(o.n3, t, 49.25);
  show(o.ar, t, 49.0); $('#a1').style.strokeDashoffset = -t * 60; $('#a2').style.strokeDashoffset = -t * 60;
  rise(o.scale, t, 49.6, 40);
  const ang = -7 * (k(t, 50.6, .5) - k(t, 52.2, .6, E.back));
  $('#beam').setAttribute('transform', `rotate(${ang} 420 108)`);
  const dy = Math.sin(ang * Math.PI / 180) * 250;
  pop(o.wal, t, 50.5, { y: -dy }); pop(o.shd, t, 51.9, { y: dy });
  pop(o.wl, t, 50.55, { y: -dy }); pop(o.sl, t, 51.95, { y: dy });
  pop(o.ok, t, 52.35);
});

// S10 TAKEAWAY
scene(52.85, 999, ['10', 'INGAT'], r => {
  const o = {};
  o.b1 = add(r, `<div class="dcard" style="height:100%;display:flex;align-items:center;gap:28px;padding:0 36px">
      <div style="width:90px;height:90px;flex:none">${I.cross()}</div><div style="font-weight:900;font-size:46px;line-height:1.08;color:#c9d3e8">Tak boleh jamin<br>kita takkan sakit</div></div>`, box(120, 340, 840, 210));
  o.b2 = add(r, `<div class="hl" style="height:100%;display:flex;align-items:center;gap:28px;padding:0 36px;background:rgba(242,184,59,.16)">
      <div style="width:100px;height:100px;flex:none">${I.check()}</div><div style="font-weight:900;font-size:50px;line-height:1.08">Tapi BOLEH buat<br><span class="goldt">persediaan</span></div></div>`, box(130, 580, 820, 230));
  o.tl = add(r, `<svg viewBox="0 0 840 220" width="840" height="220">
      <path id="tlp" d="M110 80H670" stroke="${C.gold}" stroke-width="10" stroke-linecap="round" stroke-dasharray="600" stroke-dashoffset="600"/>
      <path id="tlh" d="M664 56l28 24-28 24" fill="none" stroke="${C.gold}" stroke-width="10" stroke-linecap="round" stroke-linejoin="round" opacity="0"/>
      <circle cx="110" cy="80" r="34" fill="${C.gold}"/><path d="M95 81l11 11 20-22" fill="none" stroke="${C.navy}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>
      <text x="110" y="160" text-anchor="middle" font-family="Inter" font-weight="900" font-size="32" fill="#fff">Hari ini</text>
      <text x="110" y="196" text-anchor="middle" font-family="Inter" font-weight="700" font-size="26" fill="${C.gold}">bersedia</text>
      <g id="tlr" opacity="0"><circle cx="740" cy="80" r="46" fill="#fff"/><g transform="translate(708,46) scale(.66)">${I.shieldHeart().replace(/<\/?svg[^>]*>/g, '')}</g>
      <text x="740" y="160" text-anchor="middle" font-family="Inter" font-weight="900" font-size="32" fill="#fff">Jika sakit</text>
      <text x="740" y="196" text-anchor="middle" font-family="Inter" font-weight="700" font-size="26" fill="${C.gold}">terlindung</text></g></svg>`, box(120, 840, 840, 220));
  return o;
}, (o, t) => {
  rise(o.b1, t, 53.2, 50, { o: k(t, 53.2, .5) * lerp(1, .6, k(t, 55.6, .4)) });
  pop(o.b2, t, 55.55); o.b2.style.transform += ` scale(${1 + .015 * Math.pow(Math.max(0, Math.sin(t * 4)), 4) * k(t, 56.5, .3)})`;
  show(o.tl, t, 56.5);
  $('#tlp').style.strokeDashoffset = 600 * (1 - k(t, 56.6, 1.0, E.io));
  $('#tlh').setAttribute('opacity', k(t, 57.5, .2));
  $('#tlr').setAttribute('opacity', k(t, 57.6, .3));
});

// ---------- subtitles ----------
const FIX = { 'vep,': 'vape,', 'sehat,': 'sihat,', 'keuangan': 'kewangan', 'keuangan.': 'kewangan.', 'symptom,': 'simptom,', 'commitment': 'komitmen', 'Dr.': 'doktor', 'Dainos': 'diagnos', 'ha': 'Ha,' };
const KEY = new Set(['35', 'jantung', 'muda', 'gaya', 'hidup', 'merokok', 'vape', 'sihat', 'stres', 'simptom', 'sakit', 'hakikatnya', 'isteri', 'anak-anak', 'komitmen',
  'tiba-tiba', 'serangan', 'kesihatan', 'pendapatan', 'kewangan', 'keluarga', 'dua', 'risiko', 'takaful', 'mampu', 'perlu', 'persediaan', 'sebelum', 'berlebihan', 'tidur', 'tekanan']);
const words = [];
for (const w of DATA.words) {
  if (w.w.startsWith('-') && words.length) { const p = words[words.length - 1]; p.w += w.w; p.e = w.e; continue; }
  words.push({ ...w, w: FIX[w.w] || w.w });
}
words.forEach(w => { w.key = KEY.has(w.w.toLowerCase().replace(/[.,?!]/g, '')); });
const BRK = new Set(['bayangkan', 'tapi', 'Jadi', 'Pertama', 'Ingat', 'Sediakan', 'Kita', 'Masa', 'malah']);
const chunks = []; let cur = [];
words.forEach((w, i) => {
  cur.push(w);
  const len = cur.map(x => x.w).join(' ').length, nx = words[i + 1];
  if (!nx || BRK.has(nx.w) || /[.,?!]$/.test(w.w) || cur.length >= 4 || len >= 20 || (nx && nx.s - w.e > .35)) { chunks.push(cur); cur = []; }
});
const SUBS = $('#subs'); let lastChunk = -1;
function drawSubs(t) {
  let ci = -1;
  for (let i = 0; i < chunks.length; i++) {
    const a = chunks[i][0].s - .08, nx = chunks[i + 1], b = nx ? nx[0].s - .08 : chunks[i][chunks[i].length - 1].e + .6;
    if (t >= a && t < b) { ci = i; break; }
  }
  if (ci !== lastChunk) {
    SUBS.innerHTML = ci < 0 ? '' : `<div class="line">${chunks[ci].map(w => `<span class="w${w.key ? ' k' : ''}">${w.w.replace(/[,.]$/, '')}</span>`).join('')}</div>`;
    lastChunk = ci;
  }
  if (ci < 0) return;
  const line = SUBS.firstChild, a = chunks[ci][0].s - .08, q = k(t, a, .18, E.back);
  line.style.transform = `scale(${.85 + .15 * q})`; line.style.opacity = cl((t - a) / .08);
  [...line.children].forEach((s, j) => {
    const w = chunks[ci][j], nx = chunks[ci][j + 1];
    const on = t >= w.s - .03 && t < (nx ? nx.s - .03 : w.e + .5);
    s.classList.toggle('on', on);
  });
}

// ---------- end card (3 s, real time) ----------
const END_A = DUR - (DATA.endcard || 3);
const EC = $('#endcard');
const IC = {
  follow: svg(`<circle cx="40" cy="32" r="18" fill="${C.navy}"/><path d="M8 88c0-20 14-32 32-32s32 12 32 32z" fill="${C.navy}"/><path d="M80 30v28M66 44h28" stroke="${C.navy}" stroke-width="10" stroke-linecap="round"/>`),
  like: svg(`<path d="M50 90C22 68 5 51 5 32 5 17 17 7 31 7c9 0 15 5 19 11 4-6 10-11 19-11 14 0 26 10 26 25 0 19-17 36-45 58z" fill="${C.navy}"/>`),
  share: svg(`<path d="M58 10l36 32-36 32V54C34 54 18 62 6 86c4-32 20-50 52-54z" fill="${C.navy}"/>`),
  dm: svg(`<path d="M10 14h80a6 6 0 0 1 6 6v46a6 6 0 0 1-6 6H40L18 90V72h-8a6 6 0 0 1-6-6V20a6 6 0 0 1 6-6z" fill="${C.gold}"/><circle cx="30" cy="43" r="6" fill="${C.navy}"/><circle cx="50" cy="43" r="6" fill="${C.navy}"/><circle cx="70" cy="43" r="6" fill="${C.navy}"/>`),
};
const ec = {
  icons: ['follow', 'like', 'share'].map((key, i) =>
    add(EC, `<div style="width:76px;height:76px;border-radius:50%;background:${C.gold};padding:18px">${IC[key]}</div>`, box(386 + i * 116, 580, 76, 76))),
  head: add(EC, `<div style="text-align:center;font-weight:900;font-size:50px;letter-spacing:.02em">FOLLOW LIKE <span class="goldt">&amp;</span> SHARE</div>`, box(120, 685, 840, 64)),
  line: add(EC, `<div style="height:100%;border-radius:2px;background:${C.gold}"></div>`, box(480, 770, 120, 4)),
  ig: add(EC, `<div class="flex" style="gap:14px;height:100%;font-weight:700;font-size:34px"><span style="width:38px;height:38px">${I.ig()}</span><span>Instagram <b style="font-weight:900">@syaliana_soffian</b></span></div>`, box(120, 802, 840, 52)),
  tt: add(EC, `<div class="flex" style="gap:14px;height:100%;font-weight:700;font-size:34px"><span style="width:38px;height:38px">${I.tt()}</span><span>TikTok <b style="font-weight:900">@syaliana.soffian</b></span></div>`, box(120, 866, 840, 52)),
  dm: add(EC, `<div class="flex" style="height:100%;gap:14px;border-radius:999px;border:3px solid ${C.gold};background:rgba(242,184,59,.12);font-weight:800;font-size:30px;white-space:nowrap">
      <span style="width:40px;height:40px">${IC.dm}</span><span>DM for <span class="goldt">FREE</span> Consultation for Takaful.</span></div>`, box(180, 960, 720, 80)),
};
function drawEnd(tn) {
  const on = k(tn, END_A - .1, .35);
  EC.style.opacity = on; EC.style.display = on > 0 ? 'block' : 'none';
  if (on <= 0) return on;
  const a = END_A;
  ec.icons.forEach((e, i) => pop(e, tn, a + .05 + i * .12));
  rise(ec.head, tn, a + .25, 30);
  show(ec.line, tn, a + .4, { s: k(tn, a + .4, .4) });
  rise(ec.ig, tn, a + .5, 30); rise(ec.tt, tn, a + .62, 30);
  rise(ec.dm, tn, a + .8, 30);
  return on;
}

// ---------- frame ----------
const guides = new URLSearchParams(location.search).has('guides');
if (guides) {
  const g = $('#guides'); g.style.display = 'block';
  g.innerHTML = `<div style="left:0;top:0;width:1080px;height:220px"></div><div style="left:0;top:1440px;width:1080px;height:480px"></div>
    <div style="left:0;top:220px;width:120px;height:1220px"></div><div style="left:960px;top:220px;width:120px;height:1220px"></div>`;
}
let lastChip = null;
window.renderAt = tNow => {
  const t = toV1(tNow);
  // background drift
  $('#bg').style.transform = `translate(${Math.sin(t * .3) * 20}px,${Math.cos(t * .23) * 20}px)`;
  dots.forEach(d => { const y = 240 + ((d.y - 240 - t * d.sp) % 1170 + 1170) % 1170;
    d.d.style.transform = `translate(${d.x + Math.sin(t + d.ph) * 10}px,${y}px) scale(${d.s})`; d.d.style.opacity = .18 + .14 * Math.sin(t * 1.3 + d.ph); });
  // heart-attack flash + shake
  const fl = k(t, 30.27, .1) - k(t, 30.5, .7); $('#flash').style.opacity = cl(fl) + .35 * (k(t, 32.2, .1) - k(t, 32.4, .5));
  const sh = (k(t, 30.27, .05) - k(t, 30.9, .3)) * 12;
  $('#scenes').style.transform = `translate(${Math.sin(t * 61) * sh}px,${Math.cos(t * 47) * sh}px)`;
  // scenes
  let active = null;
  for (const s of scenes) {
    const fin = s.a < 0 ? 1 : k(t, s.a - .12, .3), fout = 1 - k(t, s.b - .15, .3);
    const o = Math.min(fin, fout);
    s.root.style.opacity = o; s.root.style.display = o <= 0.001 ? 'none' : 'block';
    s.root.style.transform = `translateY(${(1 - fin) * 30 - (1 - fout) * 30}px) scale(${1 - (1 - fin) * .03})`;
    if (o > .001) s.upd(s.ctx, t);
    if (t >= s.a - .12 && t < s.b - .12) active = s;
  }
  // chip / progress / subs
  const chipO = active && active.chip ? 1 : 0;
  if (active && active.chip && active.chip !== lastChip) { $('#chip b').textContent = active.chip[0]; $('#chip span').textContent = active.chip[1]; lastChip = active.chip; }
  const ca = active && active.chip ? k(t, active.a - .12, .4, E.back) : 0;
  st($('#chip'), { o: chipO * cl((t - (active ? active.a - .12 : 0)) / .1), x: (1 - ca) * -30 });
  $('#prog').style.opacity = t < 1 ? k(t, .85, .2) : 1;
  $('#prog i').style.width = (cl((tNow - 1) / (DUR - 1.6)) * 100).toFixed(2) + '%';
  drawSubs(tNow);
  const endOn = drawEnd(tNow);
  if (endOn > 0) { const f = 1 - endOn; $('#scenes').style.opacity = f; $('#subs').style.opacity = f; $('#chip').style.opacity *= f; }
  else { $('#scenes').style.opacity = 1; $('#subs').style.opacity = 1; }
};
window.DUR = DUR; window.CHUNKS = chunks.map(c => c.map(w => w.w).join(" "));
await document.fonts.ready;
window.ready = true;
})();
