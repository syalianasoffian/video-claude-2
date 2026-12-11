// Poses the overlay for a given output time. window.renderAt(t) is called by render_overlay.js.
const TL = await (await fetch('/build/timeline.json')).json();
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const P = (t, a, b) => clamp((t - a) / (b - a));
const outCubic = x => 1 - Math.pow(1 - x, 3);
const outExpo = x => x >= 1 ? 1 : 1 - Math.pow(2, -10 * x);
const outBack = (x, s = 1.6) => 1 + (s + 1) * Math.pow(x - 1, 3) + s * Math.pow(x - 1, 2);
const inOut = x => x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
const lerp = (a, b, k) => a + (b - a) * k;
// 0 before a, eases to 1 over dIn, holds, eases to 0 ending at b
const win = (t, a, b, dIn = .4, dOut = .3, f = outExpo) => Math.min(f(P(t, a, a + dIn)), 1 - inOut(P(t, b - dOut, b)));

// ---------- icons ----------
const PATHS = {
  TREND: '<path d="M3 17l6-6 4 4 8-8"/><path d="M15 7h6v6"/>',
  COIN: '<ellipse cx="12" cy="6" rx="8" ry="3"/><path d="M4 6v6c0 1.7 3.6 3 8 3s8-1.3 8-3V6"/><path d="M4 12v6c0 1.7 3.6 3 8 3s8-1.3 8-3v-6"/>',
  Q: '<circle cx="12" cy="12" r="10"/><path d="M9.1 9a3 3 0 0 1 5.8 1c0 2-3 3-3 3"/><path d="M12 17h.01"/>',
  DOC: '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6"/><path d="M8 13h8M8 17h5"/>',
  SCALE: '<path d="M12 3v18M6 21h12M4 7h16"/><path d="M7 7l-3 7a3 3 0 0 0 6 0z"/><path d="M17 7l-3 7a3 3 0 0 0 6 0z"/>',
  SHIELD: '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="M9 12l2 2 4-4"/>',
  USER: '<circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/>',
  FAMILY: '<circle cx="8" cy="7" r="3"/><circle cx="17" cy="8" r="2.5"/><path d="M2 21v-2a6 6 0 0 1 12 0v2"/><path d="M14 21v-1.5a4 4 0 0 1 8 0V21"/>',
  CHECK: '<path d="M5 12l5 5L20 7"/>',
  X: '<path d="M6 6l12 12M18 6L6 18"/>',
  HOUSE: '<path d="M3 11l9-8 9 8"/><path d="M5 10v10h14V10"/><path d="M10 20v-6h4v6"/>',
  BRIEF: '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2M3 13h18"/>',
  RECEIPT: '<path d="M5 3h14v18l-3-2-2 2-2-2-2 2-2-2-3 2z"/><path d="M9 8h6M9 12h6"/>',
  CLOCK: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  HEART: '<path d="M12 21s-8-5-8-11a4.5 4.5 0 0 1 8-3 4.5 4.5 0 0 1 8 3c0 6-8 11-8 11z"/>',
};
const icon = (n, color = '#e3b448', size = 24, w = 2.2) =>
  `<svg viewBox="0 0 24 24" width="${size}" height="${size}" fill="none" stroke="${color}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round">${PATHS[n]}</svg>`;
const logo = async n => (await (await fetch(`assets/${n}.svg`)).text()).replace(/<title>.*?<\/title>/, '');
const IG = await logo('instagram'), TT = await logo('tiktok');
const NAVY = '#0a1a33';
const REPL = {
  ICON_TREND: icon('TREND', NAVY, 24, 2.8), ICON_COIN: icon('COIN', NAVY, 24, 2.6), ICON_Q: icon('Q', NAVY, 24, 2.6),
  ICON_DOC: icon('DOC', NAVY, 24, 2.6), ICON_SCALE: icon('SCALE', NAVY, 24, 2.6), ICON_SHIELD: icon('SHIELD', NAVY, 24, 2.6),
  ICON_USER_W: icon('USER', '#e3b448', 40, 2.2), ICON_CHECK_N: icon('CHECK', NAVY, 34, 3.4), ICON_X: icon('X', '#ffffff', 30, 3),
  ICON_COIN_L: icon('COIN', '#e3b448', 46), ICON_SCALE_L: icon('SCALE', '#e3b448', 46), ICON_FAMILY_L: icon('FAMILY', '#e3b448', 46),
  ICON_SHIELD_L: icon('SHIELD', '#e3b448', 54), ICON_CHECK_G: icon('CHECK', '#e3b448', 34, 3.2),
  IG_LOGO: IG, TT_LOGO: TT,
};
document.body.innerHTML = document.body.innerHTML.replace(/ICON_[A-Z_]+|IG_LOGO|TT_LOGO/g, m => REPL[m] ?? m);
if (new URLSearchParams(location.search).has('guides')) $('#guides').style.display = 'block';

// ---------- timing ----------
const C = TL.cues, B = TL.beats, V0 = TL.cover, V1 = TL.videoEnd;
const whyStart = B.hutang - .9;
const SCENES = {
  viral: [C.viral[0], C.epf[0]], epf: [C.epf[0], C.question[0]], question: [C.question[0], C.concept[0]],
  concept: [C.concept[0], C.faraid[0]], faraid: [C.faraid[0], C.hibah[0]], hibah: [C.hibah[0], whyStart], why: [whyStart, C.beban[1]],
};
const FICONS = [   // floating side icons: [start, end, side, icon]
  [C.viral[0], C.epf[0], 'R', 'TREND'],
  [C.epf[0], C.question[0], 'L', 'COIN'], [B.penama - .2, C.question[0], 'R', 'HEART'],
  [C.question[0], C.concept[0], 'L', 'USER'],
  [C.concept[0], C.faraid[0], 'L', 'DOC'], [B.pentadbir - .3, C.faraid[0], 'R', 'SCALE'],
  [C.faraid[0], B.isteri, 'L', 'SCALE'], [B.isteri, C.hibah[0], 'L', 'FAMILY'],
  [C.hibah[0], whyStart, 'L', 'SHIELD'], [B.hibah, whyStart, 'R', 'COIN'],
  [whyStart, C.kos[0], 'L', 'RECEIPT'], [C.kos[0], C.beban[0], 'L', 'HOUSE'], [C.beban[0], B.gap - .3, 'L', 'FAMILY'],
  [B.gap - .3, C.beban[1], 'L', 'CLOCK'], [B.gap - .3, C.beban[1], 'R', 'BRIEF'],
];

const show = (el, k, extra = '') => {
  el.style.opacity = k <= 0.001 ? 0 : Math.min(1, k * 1.4);
  el.style.visibility = k <= 0.001 ? 'hidden' : 'visible';
  if (extra) el.style.transform = extra;
};
// 2.5D card entrance: tilts up from the bottom edge and floats gently
const CARD_S = .84;   // overall card size (smaller keeps the face clear)
const card = (el, t, a, b) => {
  const k = win(t, a, b, .5, .3, outCubic);
  const rx = lerp(32, 5, outBack(P(t, a, a + .55), 1.2)) + Math.sin(t * 1.1) * 1.2;
  const ry = Math.sin(t * .8 + a) * 3.5;
  show(el, k, `perspective(1400px) translateY(${(1 - k) * 70}px) rotateX(${rx}deg) rotateY(${ry}deg) scale(${CARD_S * lerp(.9, 1, k)})`);
  return k;
};

// ---------- back layer: halo rings, orbiting dots, infographic lines ----------
const FX = 540, FY = 690;
const halo = $('#halo');
halo.innerHTML = `
  <defs><linearGradient id="hg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fbe3a0"/><stop offset="1" stop-color="#c9952f"/></linearGradient></defs>
  <g id="hgrp">
    <circle id="hr1" cx="${FX}" cy="${FY}" r="360" fill="none" stroke="url(#hg)" stroke-width="4" stroke-dasharray="2262" />
    <circle id="hr2" cx="${FX}" cy="${FY}" r="405" fill="none" stroke="#0a1a33" stroke-opacity=".35" stroke-width="2" stroke-dasharray="3 12" />
    <g id="arcs"></g><g id="orb"></g>
    <g id="lines" stroke="#0a1a33" stroke-opacity=".5" stroke-width="2.5" fill="none"></g>
  </g>`;
const arcs = $('#arcs');
for (let i = 0; i < 3; i++) arcs.innerHTML += `<circle cx="${FX}" cy="${FY}" r="${385}" fill="none" stroke="#e3b448" stroke-width="9" stroke-linecap="round" stroke-dasharray="${70 + i * 30} 2419" data-i="${i}"/>`;
const orb = $('#orb');
for (let i = 0; i < 4; i++) orb.innerHTML += `<circle r="${i % 2 ? 7 : 10}" fill="${i % 2 ? '#0a1a33' : '#e3b448'}" stroke="#fff" stroke-width="3"/>`;
// small infographic connectors on the wall: rising chart lines at the sides
$('#lines').innerHTML = `
  <polyline id="ch1" points="130,520 170,480 205,500 245,430" />
  <polyline id="ch2" points="835,420 870,455 905,410 948,360" />
  <circle cx="245" cy="430" r="7" fill="#e3b448" stroke="none" id="cd1"/><circle cx="948" cy="360" r="7" fill="#e3b448" stroke="none" id="cd2"/>`;
['ch1', 'ch2'].forEach(id => { const el = $('#' + id); const L = el.getTotalLength(); el.dataset.L = L; el.style.strokeDasharray = L; });

function renderBack(t) {
  const k = clamp(P(t, V0 - .05, V0 + .7)) * (1 - P(t, V1 - .2, V1 + .1));
  $('#hgrp').style.opacity = k;
  const r1 = $("#hr1"); r1.style.strokeDashoffset = 2262 * (1 - outCubic(P(t, V0, V0 + 1.2)));
  r1.setAttribute('transform', `rotate(${-90 + t * 6} ${FX} ${FY})`);
  $("#hr2").setAttribute('transform', `rotate(${-t * 4} ${FX} ${FY})`);
  $$('#arcs circle').forEach((c, i) => c.setAttribute('transform', `rotate(${t * (14 + i * 5) + i * 120} ${FX} ${FY})`));
  $$('#orb circle').forEach((c, i) => {
    const a = t * (.35 + i * .07) + i * Math.PI / 2, r = i % 2 ? 405 : 360;
    c.setAttribute('cx', FX + r * Math.cos(a)); c.setAttribute('cy', FY + r * Math.sin(a));
  });
  ['ch1', 'ch2'].forEach((id, i) => {
    const el = $('#' + id); const kk = outCubic(P(t, V0 + .4 + i * .3, V0 + 1.4 + i * .3));
    el.style.strokeDashoffset = el.dataset.L * (1 - kk); $('#cd' + (i + 1)).style.opacity = P(kk, .9, 1);
  });
  // big depth words living behind the speaker
  const q = win(t, B.pemilik - .3, C.question[1], .5, .3);
  show($('#qmark'), q, `translateY(${(1 - q) * 40}px) rotate(${8 + Math.sin(t * 2) * 4}deg) scale(${lerp(.7, 1, outBack(q))})`);
  const f = win(t, B.eighth - .1, C.faraid[1] + .2, .45, .3);
  show($('#bigfrac'), f, `translateY(${(1 - f) * 60}px) scale(${lerp(.75, 1, outBack(f))})`);
  const r = win(t, B.instant - .1, whyStart + .2, .45, .3);
  show($('#bigrm'), r * .95, `translateY(${(1 - r) * 60}px) scale(${lerp(.8, 1, outBack(r))})`);
}

// ---------- captions ----------
const cap = $('#cap'); let capIdx = -1;
function renderCaptions(t) {
  const i = TL.captions.findIndex(c => t >= c.s - .06 && t < c.e);
  if (i !== capIdx) {
    capIdx = i;
    cap.innerHTML = i < 0 ? '' : TL.captions[i].w.map(w => `<span class="w${w.k ? ' k' : ''}">${w.k ? '<i class="hl"></i>' : ''}${w.t}</span>`).join('');
  }
  if (i < 0) return;
  const c = TL.captions[i], spans = cap.children, out = 1 - P(t, c.e - .07, c.e);
  c.w.forEach((w, j) => {
    const el = spans[j], k = P(t, w.s - .07, w.s + .13);
    const active = t >= w.s - .03 && t < w.e + .06;
    const pop = outBack(k, 2.2);
    el.style.opacity = Math.min(1, k * 2.5) * out;
    el.style.transform = `translateY(${(1 - outCubic(k)) * 26}px) scale(${lerp(.82, 1, pop) * (active && !w.k ? 1.05 : 1)})`;
    if (w.k) {
      el.classList.toggle('on', active);
      const hl = el.firstChild; hl.style.opacity = active ? 1 : 0;
      hl.style.transform = `scale(${active ? lerp(.6, 1, outBack(P(t, w.s - .03, w.s + .12))) : 1})`;
    }
  });
}

// ---------- front scenes ----------
function renderFront(t) {
  const main = t >= V0 && t < V1;
  // chips
  $$('.chip[data-scene]').forEach(el => {
    const [a, b] = SCENES[el.dataset.scene]; const k = main ? win(t, a, b, .45, .25) : 0;
    show(el, k, `translateX(${(1 - k) * -40}px) scale(${lerp(.85, 1, outBack(k))})`);
  });
  // floating icons
  const slot = { L: [], R: [] };
  FICONS.forEach(([a, b, side, ic]) => { if (main && t >= a - .05 && t < b + .3) slot[side].push([a, b, ic]); });
  [['#fi1', 'L', 126, 560], ['#fi2', 'R', 858, 600]].forEach(([id, side, x, y]) => {
    const el = $(id), s = slot[side].sort((p, q) => q[0] - p[0])[0];
    if (!s) return show(el, 0);
    const [a, b, ic] = s;
    if (el.dataset.ic !== ic) { el.innerHTML = icon(ic, '#e3b448', 48); el.dataset.ic = ic; }
    const k = win(t, a, b + .3, .5, .3);
    const bob = Math.sin(t * 1.7 + (side === 'L' ? 0 : 2)) * 9;
    el.style.left = x + 'px'; el.style.top = y + 'px';
    show(el, k, `perspective(600px) translateY(${bob + (1 - k) * 30}px) rotateY(${Math.sin(t * 1.2) * 16}deg) scale(${.84 * lerp(.4, 1, outBack(k))})`);
  });

  // EPF card + counter
  card($('#epf'), t, C.epf[0] + .1, C.question[0]);
  const n = Math.round(500000 * outCubic(P(t, B.rm500 - .25, B.rm500 + .9)) / 1000) * 1000;
  $('#epfnum').textContent = 'RM' + n.toLocaleString('en-US');
  const r2 = outCubic(P(t, B.penama - .1, B.penama + .35));
  show($('#epfrow2'), r2, `translateX(${(1 - r2) * -30}px)`);

  // question
  card($('#q'), t, C.question[0] + .1, C.concept[0]);
  const qp = outCubic(P(t, B.pct - .5, B.pct + .5));
  $('#qarc').style.strokeDashoffset = 528 * (1 - qp);
  $('#qnum').textContent = Math.round(100 * qp) + '%';
  const qq = $('#qq'); qq.style.display = 'inline-block';
  qq.style.transform = `scale(${1 + .25 * Math.max(0, Math.sin((t - B.pemilik) * 7)) * P(t, B.pemilik, B.pemilik + .1)})`;
  qq.style.color = '#ffffff';

  // concept
  card($('#concept'), t, C.concept[0] + .1, C.faraid[0]);
  const ky = outBack(P(t, B.pentadbir - .15, B.pentadbir + .3), 2);
  const y = $('#optY'), nn = $('#optN');
  y.style.transform = `scale(${lerp(1, 1.05, ky)})`;
  y.style.boxShadow = `0 0 ${40 * ky}px rgba(227,180,72,${.55 * ky})`;
  y.style.opacity = lerp(.55, 1, P(t, B.pentadbir - .15, B.pentadbir + .2));
  $('#strike').style.width = 150 * outCubic(P(t, B.pentadbir + .15, B.pentadbir + .5)) + 'px';
  nn.style.opacity = lerp(1, .6, P(t, B.pentadbir + .15, B.pentadbir + .5));

  // faraid flow
  const fk = card($('#flow'), t, C.faraid[0] + .1, B.isteri);
  const fl = $('#flowlines');
  if (!fl.dataset.done) {
    fl.innerHTML = [[200, 280], [480, 560]].map(([a, b], i) => `
      <line x1="${a + 6}" y1="105" x2="${b - 6}" y2="105" stroke="#e3b448" stroke-width="4" stroke-dasharray="${b - a - 12}" id="fln${i}"/>
      <circle r="7" fill="#f6d98b" id="fld${i}"/>`).join('');
    fl.dataset.done = 1;
  }
  [0, 1].forEach(i => {
    const a = C.faraid[0] + .5 + i * .7, kk = outCubic(P(t, a, a + .5));
    $('#fln' + i).style.strokeDashoffset = 68 * (1 - kk);
    const ph = ((t * .9 + i * .5) % 1);
    $('#fld' + i).setAttribute('cx', (i ? 486 : 206) + 68 * ph); $('#fld' + i).setAttribute('cy', 105);
    $('#fld' + i).style.opacity = kk * Math.sin(Math.PI * ph);
  });
  ['#n1', '#n2', '#n3'].forEach((id, i) => {
    const kk = outBack(P(t, C.faraid[0] + .2 + i * .7, C.faraid[0] + .6 + i * .7));
    show($(id), kk * fk, `scale(${lerp(.6, 1, kk) * (i === 1 ? 1 + .06 * P(t, B.faraid - .1, B.faraid + .2) * (1 - P(t, B.faraid + .6, B.faraid + 1)) : 1)})`);
  });

  // pie
  card($('#pie'), t, B.isteri - .1, C.faraid[1] + .2);
  const dn = $('#donut');
  if (!dn.dataset.done) {
    const R = 86, Cc = 2 * Math.PI * R, seg = Cc / 8;
    dn.innerHTML = [...Array(8)].map((_, i) => `<circle cx="110" cy="110" r="${R}" fill="none" stroke-width="40"
      stroke="${i === 0 ? 'url(#gg)' : 'rgba(255,255,255,.2)'}" stroke-dasharray="${seg - 5} ${Cc}" stroke-dashoffset="${-i * seg}"
      transform="rotate(-90 110 110)" id="sl${i}"/>`).join('') +
      `<text x="110" y="124" text-anchor="middle" font-family="M" font-weight="800" font-size="34" fill="#fff" id="dtxt">8</text>`;
    dn.dataset.done = 1;
  }
  for (let i = 0; i < 8; i++) {
    const kk = outCubic(P(t, B.isteri + .05 + i * .06, B.isteri + .3 + i * .06));
    const el = $('#sl' + i); el.style.opacity = kk;
    if (i === 0) { const pk = outBack(P(t, B.eighth - .1, B.eighth + .3)); const a = (-90 + 22.5) * Math.PI / 180;
      el.style.transform = `translate(${Math.cos(a) * 12 * pk}px, ${Math.sin(a) * 12 * pk}px)`; el.style.strokeWidth = 40 + 10 * pk; }
  }
  $('#dtxt').textContent = t > B.eighth ? '1/8' : '8';
  show($('#pieval'), outCubic(P(t, B.eighth + .2, B.eighth + .6)));

  // hibah comparison
  card($('#hibah'), t, C.hibah[0] + .1, whyStart);
  const b1 = outCubic(P(t, B.hibah - .2, B.hibah + .6)), b2 = outExpo(P(t, B.instant - .1, B.instant + .9));
  $('#bar1 .fill').style.width = 12.5 * b1 + '%';
  $('#bar2 .fill').style.width = 100 * b2 + '%';
  show($('#bar1 .val'), b1); show($('#bar2 .val'), b2);

  // three reasons + gap timeline
  card($('#why'), t, whyStart, C.beban[1] + .05);
  const gk = outCubic(P(t, B.gap - .25, B.gap + .2));      // rows 1-2 make way for the gap timeline
  [['#r1', B.hutang - .55, B.hutang], ['#r2', C.kos[0], B.kos], ['#r3', C.beban[0] + .2, B.komitmen]].forEach(([id, a, ck], i) => {
    const el = $(id), kk = outCubic(P(t, a, a + .4)), active = t >= a && (id === '#r3' || t < a + 4.2);
    const up = i === 2 ? -160 * gk : -30 * gk;
    show(el, kk, `translate(${(1 - kk) * -40}px, ${up}px)`);
    el.style.opacity = kk * (active ? 1 : .55) * (i < 2 ? 1 - gk : 1);
    const c = el.querySelector('.ck'); const ckk = outBack(P(t, ck, ck + .3), 2.5);
    c.style.transform = `scale(${ckk})`; c.style.opacity = P(t, ck, ck + .1);
  });
  const gw = win(t, B.gap - .1, C.beban[1] + .05, .4, .3); show($('#gap'), gw, `translateY(${(1 - gw) * 30}px) scale(${CARD_S})`);
  const gp = inOut(P(t, B.gap, C.beban[1] - .3));
  $('#gapfill').style.width = 100 * gp + '%';
  $('#gapdot').style.left = (170 + (752 - 415) * gp - 15) + 'px';

  // captions & watermark
  if (main) renderCaptions(t); else { cap.innerHTML = ''; capIdx = -1; }
  show($('#wm'), 1 - P(t, V1 - .15, V1));

  // cover (complete from frame 0, gentle push so it never looks frozen)
  const cv = $('#cover'); cv.style.display = t < V0 ? 'block' : 'none';
  if (t < V0) {
    $('#cover .l2').style.transform = `scale(${1 + .05 * t})`;
    $('#cover .hook').style.transform = `translateY(${-6 * t}px)`;
  }
  // ending
  const ek = P(t, V1, V1 + .3), en = $('#end');
  en.style.display = t >= V1 ? 'block' : 'none';
  if (t >= V1) {
    en.querySelector('.bg').style.opacity = outCubic(ek);
    [...en.querySelectorAll('.box > *')].forEach((el, i) => {
      const k = outBack(P(t, V1 + .04 * i, V1 + .04 * i + .3));
      el.style.opacity = clamp(k); el.style.transform = `translateY(${(1 - k) * 30}px)`;
    });
  }
}

window.renderAt = t => { renderBack(t); renderFront(t); };
await document.fonts.load('900 40px M'); await document.fonts.load('600 40px M'); await document.fonts.ready;
window.renderAt(0);
window.ready = true;
