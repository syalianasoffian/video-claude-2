// Renders src/index.html frame by frame in headless Chromium and pipes JPEGs to ffmpeg.
// usage: node src/render.js [--stills 0.5,10] [--guides] [--from s --to s] [--out file.mp4] [--workers 4]
const http = require('http'), fs = require('fs'), path = require('path'), { spawn } = require('child_process');
const { chromium } = require('playwright');
const ROOT = path.resolve(__dirname, '..');
const args = process.argv.slice(2), opt = k => { const i = args.indexOf(k); return i < 0 ? null : args[i + 1]; };
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.woff2': 'font/woff2' };
const server = http.createServer((req, res) => {
  const p = path.join(ROOT, decodeURIComponent(req.url.split('?')[0]));
  if (!p.startsWith(ROOT) || !fs.existsSync(p)) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'Content-Type': MIME[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res);
});
const W = 1080, H = 1920;
async function openPage(browser) {
  const page = await browser.newPage({ viewport: { width: W, height: H } });
  page.on('pageerror', e => console.log('[err]', e.message));
  await page.goto('http://localhost:8766/src/index.html' + (args.includes('--guides') ? '?guides=1' : ''));
  await page.waitForFunction('window.ready === true', null, { timeout: 60000 });
  return page;
}
(async () => {
  await new Promise(r => server.listen(8766, r));
  const browser = await chromium.launch();
  const tl = JSON.parse(fs.readFileSync(path.join(ROOT, 'build/timeline.json')));
  const stills = opt('--stills');
  if (stills) {
    const page = await openPage(browser);
    fs.mkdirSync(path.join(ROOT, 'build/stills'), { recursive: true });
    for (const s of stills.split(',').map(Number)) {
      await page.evaluate(t => window.renderAt(t), s);
      await page.screenshot({ path: path.join(ROOT, `build/stills/t${s.toFixed(2)}.png`) });
    }
    console.log('stills done');
  } else {
    const fps = tl.fps, from = +(opt('--from') || 0), to = +(opt('--to') || tl.duration);
    const out = opt('--out') || path.join(ROOT, 'build/video_noaudio.mp4');
    const n = Math.round((to - from) * fps), nw = +(opt('--workers') || 4);
    const frames = new Array(n); let next = 0, written = 0, t0 = Date.now();
    const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'mjpeg', '-i', '-',
      '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', out], { stdio: ['pipe', 'inherit', 'inherit'] });
    const flush = async () => {
      while (written < n && frames[written]) {
        const b = frames[written]; frames[written] = null; written++;
        if (!ff.stdin.write(b)) await new Promise(r => ff.stdin.once('drain', r));
        if (written % 150 === 0) console.log(`frame ${written}/${n}  ${((Date.now() - t0) / written).toFixed(0)} ms/frame`);
      }
    };
    await Promise.all([...Array(nw)].map(async () => {
      const page = await openPage(browser);
      while (true) {
        const f = next++; if (f >= n) break;
        while (f - written > 120) await new Promise(r => setTimeout(r, 20));
        await page.evaluate(t => window.renderAt(t), from + f / fps);
        frames[f] = await page.screenshot({ type: 'jpeg', quality: 92 });
        await flush();
      }
    }));
    await flush(); ff.stdin.end(); await new Promise(r => ff.on('close', r));
    console.log('wrote', out);
  }
  await browser.close(); server.close();
})();
