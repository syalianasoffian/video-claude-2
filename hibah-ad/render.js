// Renders index.html frame by frame (1080x1920, 30 fps) in headless Chromium and encodes with ffmpeg.
// usage: node render.js --bg <dir of bg frames> [--stills 1,5,9] [--guides] [--out file.mp4] [--from s --to s]
const http = require('http'), fs = require('fs'), path = require('path'), { spawn } = require('child_process');
const { chromium } = require('playwright');
const ROOT = __dirname;
const args = process.argv.slice(2), opt = k => { const i = args.indexOf(k); return i < 0 ? null : args[i + 1]; };
const BG = path.resolve(opt('--bg') || path.join(ROOT, 'build/bg'));
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.woff2': 'font/woff2', '.jpg': 'image/jpeg' };
const FPS = 30, DUR = 25.0;

const server = http.createServer((req, res) => {
  const u = decodeURIComponent(req.url.split('?')[0]);
  const p = u.startsWith('/bg/') ? path.join(BG, u.slice(4)) : path.join(ROOT, u);
  if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'Content-Type': MIME[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res);
});

(async () => {
  await new Promise(r => server.listen(8766, r));
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
  page.on('pageerror', e => console.log('[err]', e.message));
  await page.goto('http://localhost:8766/index.html' + (args.includes('--guides') ? '?guides=1' : ''));
  await page.waitForFunction('window.ready === true');
  await page.evaluate(async () => { for (let t = 0; t < 25; t += 1) await window.renderAt(t); await document.fonts.ready; });
  const stills = opt('--stills');
  if (stills) {
    const dir = path.join(ROOT, 'build/stills'); fs.mkdirSync(dir, { recursive: true });
    for (const s of stills.split(',').map(Number)) {
      await page.evaluate(t => window.renderAt(t), s);
      await page.screenshot({ path: path.join(dir, `t${s.toFixed(2)}${args.includes('--guides') ? '_g' : ''}.jpg`), type: 'jpeg', quality: 85 });
    }
    console.log('stills done');
  } else {
    const from = +(opt('--from') || 0), to = +(opt('--to') || DUR);
    const out = opt('--out') || path.join(ROOT, 'build/video_noaudio.mp4');
    fs.mkdirSync(path.dirname(out), { recursive: true });
    const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-',
      '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', out],
      { stdio: ['pipe', 'inherit', 'inherit'] });
    const n = Math.round((to - from) * FPS), t0 = Date.now();
    for (let f = 0; f < n; f++) {
      await page.evaluate(t => window.renderAt(t), from + f / FPS);
      const buf = await page.screenshot({ type: 'jpeg', quality: 93 });
      if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
      if (f % 60 === 0) console.log(`frame ${f}/${n}  ${((Date.now() - t0) / 1000 / (f + 1)).toFixed(2)}s/frame`);
    }
    ff.stdin.end(); await new Promise(r => ff.on('close', r));
    console.log('wrote', out);
  }
  await browser.close(); server.close();
})();
