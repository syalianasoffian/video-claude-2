// Renders jantung/index.html frame-by-frame (1080x1920) and muxes the cleaned voice.
// usage: node jantung/render.js [--stills 0.5,2,9] [--guides] [--cover] [--fps 30]
const http = require('http'), fs = require('fs'), path = require('path'), { spawn, execFileSync } = require('child_process');
const { chromium } = require('playwright');
const ROOT = path.resolve(__dirname, '..'), B = path.join(ROOT, 'build/jantung'), OUT = path.join(ROOT, 'output');
const args = process.argv.slice(2), opt = k => { const i = args.indexOf(k); return i < 0 ? null : args[i + 1]; };
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json' };
const server = http.createServer((req, res) => {
  const p = path.join(ROOT, decodeURIComponent(req.url.split('?')[0]));
  if (!p.startsWith(ROOT) || !fs.existsSync(p)) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'Content-Type': MIME[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res);
});
(async () => {
  await new Promise(r => server.listen(8766, r));
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
  page.on('pageerror', e => console.log('[err]', e.message)); page.on('console', m => console.log('[page]', m.text()));
  await page.goto('http://localhost:8766/jantung/index.html' + (args.includes('--guides') ? '?guides=1' : ''));
  await page.waitForFunction('window.ready === true', null, { timeout: 60000 });
  fs.mkdirSync(OUT, { recursive: true });
  const stills = opt('--stills');
  if (stills) {
    const dir = path.join(B, 'stills'); fs.mkdirSync(dir, { recursive: true });
    for (const s of stills.split(',').map(Number)) {
      await page.evaluate(t => window.renderAt(t), s);
      await page.screenshot({ path: path.join(dir, `t${s.toFixed(2)}.png`) });
    }
    console.log('stills ->', dir);
  } else if (args.includes('--cover')) {
    await page.evaluate(() => window.renderAt(0.5));
    await page.screenshot({ path: path.join(OUT, 'jantung_cover.png') }); console.log('cover written');
  } else {
    const fps = +(opt('--fps') || 30), dur = await page.evaluate(() => window.DUR), n = Math.round(dur * fps);
    const tmp = path.join(B, 'video_noaudio.mp4');
    const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'mjpeg', '-i', '-',
      '-c:v', 'libx264', '-preset', 'slow', '-crf', '15', '-pix_fmt', 'yuv420p', tmp], { stdio: ['pipe', 'inherit', 'inherit'] });
    const t0 = Date.now();
    for (let f = 0; f < n; f++) {
      await page.evaluate(t => window.renderAt(t), f / fps);
      const buf = await page.screenshot({ type: 'jpeg', quality: 94 });
      if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
      if (f % 150 === 0) console.log(`frame ${f}/${n} ${((Date.now() - t0) / 1000).toFixed(0)}s`);
    }
    ff.stdin.end(); await new Promise(r => ff.on('close', r));
    const out = path.join(OUT, (opt('--name') || 'jantung_final') + '.mp4');
    execFileSync('ffmpeg', ['-v', 'error', '-y', '-i', tmp, '-i', path.join(B, 'final_mix.wav'), '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-shortest', '-movflags', '+faststart', out]);
    console.log('wrote', out);
  }
  await browser.close(); server.close();
})();
