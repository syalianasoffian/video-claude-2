// Renders medical-card/index.html frame by frame in headless Chromium and encodes with ffmpeg.
// usage: node medical-card/render.js --r 9x16|4x5 [--stills 1,5,9] [--fps 30] [--out file.mp4]
const http = require('http'), fs = require('fs'), path = require('path'), { spawn } = require('child_process');
const { chromium } = require('playwright');
const DIR = __dirname, BUILD = path.join(DIR, 'build');
const args = process.argv.slice(2), opt = (k, d) => { const i = args.indexOf(k); return i < 0 ? d : args[i + 1]; };
const R = opt('--r', '9x16'), H = R === '4x5' ? 1350 : 1920, FPS = +opt('--fps', 30);

const server = http.createServer((req, res) => {
  const p = path.join(DIR, decodeURIComponent(req.url.split('?')[0]));
  if (!p.startsWith(DIR) || !fs.existsSync(p)) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'Content-Type': p.endsWith('.html') ? 'text/html' : 'application/octet-stream' }); fs.createReadStream(p).pipe(res);
});

(async () => {
  await new Promise(r => server.listen(0, r));
  const port = server.address().port;
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: H } });
  page.on('pageerror', e => console.log('[err]', e.message));
  await page.goto(`http://localhost:${port}/${opt('--page', 'index')}.html?r=${R}`);
  await page.waitForFunction('window.ready === true');
  const dur = await page.evaluate('window.DURATION');
  fs.mkdirSync(BUILD, { recursive: true });
  const stills = opt('--stills');
  if (stills) {
    for (const s of stills.split(',').map(Number)) {
      await page.evaluate(t => window.renderAt(t), s);
      await page.screenshot({ path: path.join(BUILD, `still_${opt('--page', 'index')}_${R}_${s.toFixed(2)}.png`) });
    }
    console.log('stills done');
  } else {
    const out = opt('--out', path.join(BUILD, `video_${opt('--page', 'index')}_${R}.mp4`));
    const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-',
      '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', out], { stdio: ['pipe', 'inherit', 'inherit'] });
    const n = Math.round(dur * FPS), t0 = Date.now();
    for (let f = 0; f < n; f++) {
      await page.evaluate(t => window.renderAt(t), f / FPS);
      const buf = await page.screenshot({ type: 'jpeg', quality: 94 });
      if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
      if (f % 120 === 0) console.log(`${R} frame ${f}/${n} ${((Date.now() - t0) / 1000).toFixed(0)}s`);
    }
    ff.stdin.end(); await new Promise(r => ff.on('close', r));
    console.log('wrote', out);
  }
  await browser.close(); server.close();
})();
