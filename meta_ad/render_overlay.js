// Renders meta_ad/overlay.html frame by frame (transparent PNGs) into build/ad/ovl/NNNNN.png
// usage: node meta_ad/render_overlay.js [--fmt 45|916] [--stills 1,5.5,9] [--guides] [--jobs 3]
const http = require('http'), fs = require('fs'), path = require('path');
const { chromium } = require('playwright');
const ROOT = path.resolve(__dirname, '..');
const args = process.argv.slice(2), opt = k => { const i = args.indexOf(k); return i < 0 ? null : args[i + 1]; };
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.woff2': 'font/woff2' };
const server = http.createServer((req, res) => {
  const p = path.join(ROOT, decodeURIComponent(req.url.split('?')[0]));
  if (!p.startsWith(ROOT) || !fs.existsSync(p)) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'Content-Type': MIME[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res);
});
const tl = JSON.parse(fs.readFileSync(path.join(ROOT, 'build/ad/timeline.json')));
const FMT = opt('--fmt') || '45';                 // 45 = 1080x1350 feed, 916 = 1080x1920 Reels/Stories
if (FMT === '916') tl.h = 1920;
const SUF = FMT === '916' ? '916' : '';

async function openPage(browser, guides) {
  const page = await browser.newPage({ viewport: { width: tl.w, height: tl.h } });
  page.on('pageerror', e => console.log('[err]', e.message));
  await page.goto('http://localhost:8766/meta_ad/overlay.html');
  if (guides) await page.evaluate(() => document.body.classList.add('guides'));
  await page.evaluate(f => document.body.classList.add('f' + f), FMT);
  await page.evaluate(t => window.init(t), tl);
  await page.evaluate(() => document.fonts.ready);
  return page;
}

(async () => {
  await new Promise(r => server.listen(8766, r));
  const browser = await chromium.launch();
  const stills = opt('--stills');
  if (stills) {
    const page = await openPage(browser, args.includes('--guides'));
    fs.mkdirSync(path.join(ROOT, 'build/ad/stills' + SUF), { recursive: true });
    for (const s of stills.split(',').map(Number)) {
      await page.evaluate(t => window.renderAt(t), s);
      await page.screenshot({ path: path.join(ROOT, `build/ad/stills${SUF}/o${s.toFixed(2)}.png`), omitBackground: true });
    }
  } else {
    const dir = path.join(ROOT, 'build/ad/ovl' + SUF); fs.mkdirSync(dir, { recursive: true });
    const n = Math.round(tl.total * tl.fps), jobs = +(opt('--jobs') || 3), t0 = Date.now();
    let next = 0, done = 0;
    await Promise.all([...Array(jobs)].map(async () => {
      const page = await openPage(browser, false);
      while (next < n) {
        const f = next++;
        await page.evaluate(t => window.renderAt(t), f / tl.fps);
        await page.screenshot({ path: path.join(dir, String(f).padStart(5, '0') + '.png'), omitBackground: true });
        if (++done % 150 === 0) console.log(`overlay ${done}/${n}  ${((Date.now() - t0) / done).toFixed(0)} ms/frame`);
      }
    }));
    console.log('overlay frames:', n);
  }
  await browser.close(); server.close();
})();
