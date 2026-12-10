// Animation for the MLTT explainer. renderAt(t) draws video time t (seconds).
// Narration time nt = t - COVER (after pause trimming). END_START/TOTAL come from build/meta.js (src/audio.py).
const COVER = 1.0;
const V = t => COVER + t;
const $ = id => document.getElementById(id);
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const p = (t, a, b) => clamp((t - a) / (b - a));
const eo = x => 1 - Math.pow(1 - x, 3);
const eb = x => { const c = 1.7; return 1 + (c + 1) * Math.pow(x - 1, 3) + c * Math.pow(x - 1, 2); };
const fmt = n => n.toLocaleString('en-US');
const G = '#E8B842', W = '#fff', R = '#E5534B';

// ---------- icons (flat 2D) ----------
const ICON = {
  ig: `<svg viewBox="0 0 48 48"><rect x="5" y="5" width="38" height="38" rx="11" fill="none" stroke="${W}" stroke-width="4"/><circle cx="24" cy="24" r="8.5" fill="none" stroke="${W}" stroke-width="4"/><circle cx="35" cy="13" r="2.6" fill="${W}"/></svg>`,
  tt: `<svg viewBox="0 0 48 48"><path d="M27 6h6c.6 4.6 3.6 7.9 8 8.4v6.2c-3-.1-5.6-1-8-2.6V31a11 11 0 1 1-11-11c.7 0 1.3 0 2 .2v6.5a4.7 4.7 0 1 0 3 4.3z" fill="${W}"/></svg>`,
  house: (shield = false) => `<svg viewBox="0 0 340 300">
    <ellipse cx="170" cy="282" rx="150" ry="12" fill="#000" opacity=".25"/>
    <rect x="62" y="130" width="216" height="150" rx="6" fill="#F4F1E8"/>
    <rect x="62" y="130" width="216" height="18" fill="#DCD6C4"/>
    <path d="M30 140 L170 30 L310 140 Z" fill="${G}"/><path d="M30 140 L170 30 L170 52 L56 140Z" fill="#F6D77A"/>
    <rect x="232" y="52" width="26" height="54" fill="#C9962B"/>
    <rect x="145" y="190" width="50" height="90" rx="6" fill="#1E3B78"/><circle cx="185" cy="238" r="4" fill="${G}"/>
    <rect x="86" y="170" width="44" height="44" rx="5" fill="#9FC3F0"/><path d="M108 170v44M86 192h44" stroke="#F4F1E8" stroke-width="5"/>
    <rect x="210" y="170" width="44" height="44" rx="5" fill="#9FC3F0"/><path d="M232 170v44M210 192h44" stroke="#F4F1E8" stroke-width="5"/>
    ${shield ? `<g transform="translate(222 150)"><path d="M50 0l46 16v34c0 30-20 52-46 62C24 102 4 80 4 50V16z" fill="#0A1F44" stroke="${G}" stroke-width="8"/><path d="M30 54l14 14 26-28" fill="none" stroke="${G}" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/></g>` : ''}
  </svg>`,
  man: `<svg viewBox="0 0 100 100"><circle cx="50" cy="34" r="17" fill="${W}"/><path d="M18 90c2-20 15-30 32-30s30 10 32 30z" fill="${W}"/><path d="M44 60l6 14 6-14" fill="${G}"/></svg>`,
  woman: `<svg viewBox="0 0 100 100"><path d="M28 40c0-16 9-26 22-26s22 10 22 26v14H28z" fill="${G}"/><circle cx="50" cy="36" r="15" fill="${W}"/><path d="M18 90c2-20 15-30 32-30s30 10 32 30z" fill="${W}"/></svg>`,
  coin: `<svg viewBox="0 0 100 100"><circle cx="50" cy="50" r="38" fill="none" stroke="${G}" stroke-width="8"/><text x="50" y="62" text-anchor="middle" font-family="P" font-weight="800" font-size="32" fill="${W}">RM</text></svg>`,
  doc: `<svg viewBox="0 0 100 100"><path d="M24 10h36l18 18v62H24z" fill="none" stroke="${G}" stroke-width="7" stroke-linejoin="round"/><path d="M36 46h28M36 60h28M36 74h18" stroke="${W}" stroke-width="6" stroke-linecap="round"/></svg>`,
  roller: `<svg viewBox="0 0 100 100"><rect x="14" y="14" width="62" height="24" rx="8" fill="none" stroke="${G}" stroke-width="7"/><path d="M76 26h10v24H50v14" fill="none" stroke="${W}" stroke-width="6" stroke-linejoin="round"/><rect x="43" y="64" width="14" height="28" rx="5" fill="${W}"/></svg>`,
  shield: `<svg viewBox="0 0 100 100"><path d="M50 8l34 12v26c0 22-15 38-34 46C31 84 16 68 16 46V20z" fill="${G}" fill-opacity=".15" stroke="${G}" stroke-width="7" stroke-linejoin="round"/><path d="M35 50l11 11 20-22" fill="none" stroke="${W}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
  crack: `<svg viewBox="0 0 100 100"><path d="M50 8l34 12v26c0 22-15 38-34 46C31 84 16 68 16 46V20z" fill="none" stroke="${R}" stroke-width="7" stroke-linejoin="round"/><path d="M52 14l-8 22 12 10-10 16 8 14" fill="none" stroke="${R}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
  warn: `<svg viewBox="0 0 100 100"><path d="M50 10 L92 86 H8 Z" fill="${R}" stroke="${R}" stroke-width="6" stroke-linejoin="round"/><path d="M50 38v22" stroke="${W}" stroke-width="9" stroke-linecap="round"/><circle cx="50" cy="73" r="5.5" fill="${W}"/></svg>`,
  check: `<svg viewBox="0 0 100 100"><circle cx="50" cy="50" r="46" fill="${G}"/><path d="M30 52l13 13 27-29" fill="none" stroke="#0A1F44" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
};
document.querySelectorAll('.ig').forEach(e => e.innerHTML = ICON.ig);
document.querySelectorAll('.tt').forEach(e => e.innerHTML = ICON.tt);
$('cvH').innerHTML = ICON.house(); $('h1').innerHTML = ICON.house(); $('h4').innerHTML = ICON.house(); $('h7').innerHTML = ICON.house(true);
$('bwOn').innerHTML = ICON.man; $('spI').innerHTML = ICON.woman; $('crk').innerHTML = ICON.crack;

// S1 cost chips
[['k1', 'coin', 'Deposit'], ['k2', 'doc', 'Legal fee'], ['k3', 'roller', 'Renovation']].forEach(([id, ic, txt]) => {
  $(id).innerHTML = `<div class="card" style="width:250px;height:210px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:14px;position:relative">
    <div style="width:84px;height:84px">${ICON[ic]}</div><div style="font-size:30px;font-weight:700">${txt}</div>
    <div class="tick" style="position:absolute;right:-12px;top:-12px;width:54px;height:54px">${ICON.check}</div></div>`;
});
// S3 timeline 0..35 years
(() => {
  const s = $('tl'), X0 = 40, X1 = 780, Y = 150, x = y => X0 + y / 35 * (X1 - X0);
  s.innerHTML = `<rect x="${X0}" y="${Y - 22}" width="${X1 - X0}" height="44" rx="22" fill="rgba(255,255,255,.1)"/>
    <rect id="tlA" x="${X0}" y="${Y - 22}" width="0" height="44" rx="22" fill="#3E6FB0"/>
    <rect id="tlR" x="${x(10)}" y="${Y - 22}" width="0" height="44" fill="${R}" opacity=".9"/>
    ${[0, 10, 20, 30, 35].map(y => `<text x="${x(y)}" y="${Y + 70}" text-anchor="middle" fill="#9FB3D9" font-family="P" font-weight="600" font-size="26">${y}</text>`).join('')}
    <g id="tlM" transform="translate(${x(10)} 0)" opacity="0">
      <path d="M0 ${Y - 30} V${Y + 30}" stroke="${W}" stroke-width="6"/>
      <g transform="translate(-34 ${Y - 120}) scale(.68)">${ICON.warn.replace('<svg viewBox="0 0 100 100">', '').replace('</svg>', '')}</g>
      <text x="0" y="${Y - 130}" text-anchor="middle" fill="${W}" font-family="P" font-weight="800" font-size="30">Musibah</text>
    </g>
    <text id="tlP" x="${(X0 + x(10)) / 2}" y="${Y + 8}" text-anchor="middle" fill="#fff" font-family="P" font-weight="700" font-size="20" opacity="0">dah bayar</text>
    <path id="tlB" d="M${x(10)} ${Y + 130} q0 25 25 25 H${(x(10) + X1) / 2 - 25} q25 0 25 25 q0 -25 25 -25 H${X1 - 25} q25 0 25 -25" fill="none" stroke="#FF8A80" stroke-width="5" stroke-linecap="round" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1"/>`;
})();
// S5 flow: isteri -> MLTT -> suami
const node = (el, ic, txt) => el.innerHTML = `<div class="disc">${ICON[ic]}</div><div>${txt}</div>`;
node($('f1'), 'woman', 'Isteri ambil'); node($('f2'), 'shield', '<span class="gold">MLTT Takaful</span>'); node($('f3'), 'man', 'Cover suami');
$('fa').innerHTML = [[268, 0], [563, 1]].map(([x0, i]) => `<path class="fl" d="M${x0} 40 H${x0 + 30} M${x0 + 14} 24 L${x0 + 32} 40 L${x0 + 14} 56" fill="none" stroke="${G}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1"/>`).join('');
// S6 stats
const stat = (el, ic, lab) => el.innerHTML = `<div class="icon"><div style="width:82px;height:82px">${ICON[ic]}</div></div><div style="flex:1"><div class="lab">${lab}</div><div class="val"></div></div>`;
stat($('st1'), 'shield', 'Perlindungan MLTT'); stat($('st2'), 'coin', 'Caruman serendah');

// background dots
const DOTS = Array.from({ length: 34 }, (_, i) => ({ x: (i * 397) % 1080, y: (i * 733) % 1920, r: 2 + (i % 4), s: 8 + (i % 5) * 6, ph: i }));
$('dots').innerHTML = DOTS.map(() => '<circle fill="#E8B842"/>').join('');

// ---------- subtitles (word highlight) ----------
let lastSub = null;
function subs(nt, show) {
  const box = $('subs').firstElementChild;
  const c = show ? SUBS.find((s, i) => nt >= s.s - .05 && nt < (SUBS[i + 1] ? Math.min(SUBS[i + 1].s - .05, s.e + .6) : s.e + .8)) : null;
  if (c !== lastSub) { box.innerHTML = c ? c.w.map(w => `<span>${w[0]}</span>`).join(' ') : ''; lastSub = c; }
  if (!c) return;
  const k = eo(p(nt, c.s - .05, c.s + .12));
  box.style.opacity = k; box.style.transform = `translateY(${(1 - k) * 18}px)`;
  [...box.children].forEach((s, i) => s.classList.toggle('on', nt >= c.w[i][1] - .03 && nt < c.w[i][2] + .05));
}

// ---------- helpers ----------
function vis(id, t, a, b, fi = .35, fo = .3) {
  const el = $(id), k = Math.min(eo(p(t, a, a + fi)), 1 - p(t, b - fo, b));
  el.style.opacity = k; el.style.transform = `translateY(${(1 - eo(p(t, a, a + fi))) * 40 + p(t, b - fo, b) * -40}px)`;
  el.style.display = k <= 0 ? 'none' : 'block'; return k > 0;
}
const pop = (el, t, a, d = .4) => { const k = p(t, a, a + d); el.style.opacity = clamp(k * 3); el.style.transform = `scale(${k ? eb(k) : 0})`; };
const rise = (el, t, a, d = .45, dy = 50) => { const k = eo(p(t, a, a + d)); el.style.opacity = k; el.style.transform = `translateY(${(1 - k) * dy}px)`; };
const draw = (el, t, a, d) => el.setAttribute('stroke-dashoffset', 1 - eo(p(t, a, a + d)));
const glow = (el, k, col = '232,184,66') => el.style.boxShadow = `0 20px 50px rgba(0,0,0,.35), 0 0 ${44 * k}px rgba(${col},${.55 * k})`;

// ---------- main ----------
window.renderAt = function (t) {
  const nt = t - COVER;
  [...$('dots').children].forEach((c, i) => { const d = DOTS[i];
    c.setAttribute('cx', d.x + Math.sin(t * .4 + d.ph) * 20); c.setAttribute('cy', (d.y - t * d.s + 1920 * 4) % 1920);
    c.setAttribute('r', d.r); c.setAttribute('opacity', .12 + .1 * Math.sin(t * 1.3 + d.ph)); });
  $('grid').style.backgroundPosition = `0 ${t * 12}px`;

  // COVER
  if (vis('cover', t, -1, COVER, .01, .28)) $('cvH').style.transform = `translateY(${Math.sin(t * 6) * 6}px)`;

  // S1 rumah pertama + kos
  if (vis('s1', t, V(-.05), V(7.95))) {
    pop($('h1'), nt, 0, .5);
    [['k1', 2.85], ['k2', 3.85], ['k3', 4.7]].forEach(([id, a]) => rise($(id), nt, a, .4, 60));
    document.querySelectorAll('#s1 .tick').forEach((e, i) => pop(e, nt, 6.9 + i * .15, .35));
    pop($('ok1'), nt, 7.2, .4);
  }
  // S2 masalah
  if (vis('s2', t, V(7.95), V(16.7))) {
    rise($('bw'), nt, 8.6, .5);
    const off = p(nt, 13.9, 14.5);
    $('bwOn').style.opacity = 1 - off; $('bwOff').style.opacity = off; $('bwT').style.opacity = off;
    $('bwOn').style.filter = `grayscale(${off})`;
    rise($('ln'), nt, 14.6, .45);
    $('lnB').style.width = 85 * eo(p(nt, 14.9, 15.8)) + '%';
    draw($('lnA').firstElementChild, nt, 15.6, .8);
    $('lnT').style.opacity = p(nt, 15.7, 16.0);
  }
  // S3 timeline
  if (vis('s3', t, V(16.7), V(25.0))) {
    const yrs = Math.round(35 * eo(p(nt, 17.4, 18.4)));
    $('y35').textContent = yrs + ' tahun';
    $('tlA').setAttribute('width', 740 * eo(p(nt, 17.4, 18.4)));
    $('tlM').setAttribute('opacity', p(nt, 19.5, 19.8));
    $('tlM').setAttribute('transform', `translate(${40 + 10 / 35 * 740} ${-30 * (1 - eb(p(nt, 19.5, 19.9)))})`);
    const rk = eo(p(nt, 20.6, 21.6)); $('tlR').setAttribute('width', 740 * 25 / 35 * rk);
    $('tlR').setAttribute('opacity', nt > 20.6 ? .75 + .2 * Math.sin(nt * 8) : 0);
    $('tlP').setAttribute('opacity', p(nt, 20.0, 20.3));
    draw($('tlB'), nt, 22.2, .5);
    rise($('rem'), nt, 22.2, .45);
    $('y25').textContent = Math.round(25 * eo(p(nt, 22.45, 23.3))) + ' tahun';
    $('remL').style.opacity = p(nt, 23.9, 24.2);
  }
  // S4 beban pasangan
  if (vis('s4', t, V(25.0), V(33.0))) {
    pop($('h4'), nt, 25.1, .45);
    draw($('ar4').firstElementChild, nt, 28.2, .5);
    const wk = eo(p(nt, 28.9, 29.4));
    $('wt').style.opacity = wk; $('wt').style.transform = `translateY(${(1 - wk) * -120 + (nt > 29.4 ? Math.sin(nt * 30) * 3 * (1 - p(nt, 29.4, 30.2)) : 0)}px)`;
    rise($('sp'), nt, 29.6, .4, 30);
    $('sp').style.transform += ` scaleY(${1 - .06 * p(nt, 29.3, 29.6)})`;
    pop($('pt4'), nt, 31.1, .45);
  }
  // S5 MLTT solution
  if (vis('s5', t, V(33.0), V(44.75))) {
    pop($('f1'), nt, 34.3, .4); pop($('f2'), nt, 36.1, .45); pop($('f3'), nt, 37.5, .4);
    document.querySelectorAll('.fl').forEach((f, i) => draw(f, nt, [35.4, 36.9][i], .4));
    glow($('f2').querySelector('.disc'), nt > 36.5 ? .6 + .4 * Math.sin(nt * 5) : 0);
    rise($('cpL'), nt, 39.4, .45); rise($('cpR'), nt, 40.6, .45);
    const bk = eo(p(nt, 42.2, 43.6));
    $('cpB').style.width = (1 - bk) * 100 + '%';
    $('cpV').textContent = bk < 1 ? 'Beribu-ribu' : 'RM0';
    $('cpV').style.color = bk < 1 ? '#fff' : G;
    glow($('cpR'), p(nt, 43.6, 43.9) * (1 - p(nt, 44.2, 44.7)));
  }
  // S6 numbers
  if (vis('s6', t, V(44.75), V(48.95))) {
    rise($('st1'), nt, 44.8, .4); rise($('st2'), nt, 46.6, .4);
    $('st1').querySelector('.val').textContent = 'RM' + fmt(Math.round(350000 * eo(p(nt, 45.3, 46.4)) / 1000) * 1000);
    $('st2').querySelector('.val').innerHTML = 'RM' + Math.round(90 * eo(p(nt, 47.3, 48.2))) + ' <small>/bulan</small>';
    glow($('st1'), p(nt, 46.4, 46.6) * (1 - p(nt, 47.2, 47.8))); glow($('st2'), p(nt, 48.2, 48.4) * (1 - p(nt, 48.6, 48.95)));
    rise($('cmp'), nt, 47.0, .4, 30);
    $('cb1').style.width = Math.max(1.2, 1.2 * eo(p(nt, 47.4, 48.2))) + '%';
    $('cb2').style.width = 100 * eo(p(nt, 47.6, 48.5)) + '%';
  }
  // S7 takeaway
  if (vis('s7', t, V(48.95), END_START, .35, .25)) {
    pop($('h7'), nt, 49.0, .5);
    pop($('cta'), nt, 49.35, .5);
    $('cta').style.boxShadow = `0 14px 40px rgba(232,184,66,${.25 + .25 * Math.sin(nt * 6)})`;
  }
  vis('end', t, END_START, TOTAL + 1, .25, .01);
  subs(nt, t > COVER && t < END_START);
  $('wm').style.opacity = 1 - p(t, END_START - .2, END_START);
};
if (location.search.includes('guides')) document.querySelectorAll('.guide').forEach(g => g.style.display = 'block');
document.fonts.ready.then(() => { window.renderAt(0); window.ready = true; });
