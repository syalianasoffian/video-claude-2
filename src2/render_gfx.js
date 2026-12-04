// Renders the overlay layers of src2/gfx.html, one PNG per output frame (1080x3840:
// top half = back layer, bottom half = front layer).
// Usage: node src2/render_gfx.js build2/edl.json build2/gfx [--stills 0.5,3.2] [--workers 3]
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const [, , edlPath, outDir, ...rest] = process.argv;
const opt = {}; for (let i = 0; i < rest.length; i += 2) opt[rest[i].replace(/^--/, '')] = rest[i + 1];
const FPS = 30, COVER = 1.0, END = 1.0;
const edl = JSON.parse(fs.readFileSync(edlPath, 'utf8'));
const data = { words: edl.words, duration: edl.duration, cover: COVER, end: END };
const total = Math.round((COVER + edl.duration + END) * FPS);
fs.mkdirSync(outDir, { recursive: true });
const times = opt.stills ? opt.stills.split(',').map(Number) : [...Array(total).keys()].map(i => i / FPS);
const workers = Number(opt.workers || 3);
(async () => {
  const browser = await chromium.launch();
  const url = 'file://' + path.resolve(__dirname, 'gfx.html');
  const t0 = Date.now(); let done = 0;
  await Promise.all([...Array(workers).keys()].map(async k => {
    const page = await browser.newPage({ viewport: { width: 1080, height: 3840 } });
    page.on('pageerror', e => { console.error('PAGE ERROR', e.message); process.exit(1); });
    await page.goto(url); await page.evaluate(async d => { await window.ready; window.setData(d); }, data);
    for (let i = k; i < times.length; i += workers) {
      const t = times[i];
      await page.evaluate(t => window.draw(t), t);
      const name = opt.stills ? `still_${t.toFixed(2)}.png` : `${String(i).padStart(5, '0')}.png`;
      await page.screenshot({ path: path.join(outDir, name), omitBackground: true });
      if (++done % 100 === 0) console.log(done, '/', times.length, ((Date.now() - t0) / 1000).toFixed(0) + 's');
    }
  }));
  await browser.close();
  console.log('frames', times.length, 'total', total);
})();
