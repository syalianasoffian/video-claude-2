// Renders reels/overlay.html frame by frame (transparent PNGs, 2160x1920: back|front layers).
// usage: node reels/render_overlay.js [--stills 0.5,3,10] [--guides] [--workers 3]
const http = require('http'), fs = require('fs'), path = require('path');
const { chromium } = require('playwright');
const ROOT = path.resolve(__dirname, '..');
const args = process.argv.slice(2), opt = k => { const i = args.indexOf(k); return i < 0 ? null : args[i + 1]; };
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.svg': 'image/svg+xml', '.ttf': 'font/ttf' };

const server = http.createServer((req, res) => {
  const p = path.join(ROOT, decodeURIComponent(req.url.split('?')[0]));
  if (!p.startsWith(ROOT) || !fs.existsSync(p)) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'Content-Type': MIME[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res);
});

async function openPage(browser, guides) {
  const page = await browser.newPage({ viewport: { width: 2160, height: 1920 } });
  page.on('pageerror', e => console.log('[err]', e.stack));
  page.on('console', m => console.log('[page]', m.text()));
  await page.goto('http://localhost:8766/reels/overlay.html' + (guides ? '?guides=1' : ''));
  await page.waitForFunction('window.ready === true', null, { timeout: 60000 });
  return page;
}

(async () => {
  await new Promise(r => server.listen(8766, r));
  const browser = await chromium.launch();
  const tl = JSON.parse(fs.readFileSync(path.join(ROOT, 'build/timeline.json')));
  const stills = opt('--stills');
  if (stills) {
    const page = await openPage(browser, args.includes('--guides'));
    const dir = path.join(ROOT, 'build/stills'); fs.mkdirSync(dir, { recursive: true });
    for (const s of stills.split(',').map(Number)) {
      await page.evaluate(t => window.renderAt(t), s);
      await page.screenshot({ path: path.join(dir, `ov_${s.toFixed(2)}.png`), omitBackground: true });
    }
  } else {
    const dir = path.join(ROOT, 'build/ov'); fs.mkdirSync(dir, { recursive: true });
    const n = Math.round(tl.duration * tl.fps), W = +(opt('--workers') || 3), t0 = Date.now();
    let done = 0;
    await Promise.all([...Array(W)].map(async (_, w) => {
      const page = await openPage(browser, false);
      // contiguous chunks keep each page's caption cache warm
      const a = Math.floor(n * w / W), b = Math.floor(n * (w + 1) / W);
      for (let f = a; f < b; f++) {
        await page.evaluate(t => window.renderAt(t), f / tl.fps);
        await page.screenshot({ path: path.join(dir, `${String(f).padStart(5, '0')}.png`), omitBackground: true });
        if (++done % 60 === 0) console.log(`${done}/${n}  ${((Date.now() - t0) / done).toFixed(0)} ms/frame`);
      }
    }));
    console.log('rendered', n, 'frames');
  }
  await browser.close(); server.close();
})();
