// Renders overlay.html frame by frame (transparent PNG) in headless Chromium and composites it over
// build/reels/base.mp4 with the mixed soundtrack in one ffmpeg pass.
// usage: node reels/render.js [--stills 0,5.2,12] [--guides] [--out output/file.mp4]
const http = require('http'), fs = require('fs'), path = require('path'), { spawn } = require('child_process');
const { chromium } = require('playwright');
const ROOT = path.resolve(__dirname, '..'), B = path.join(ROOT, 'build/reels');
const args = process.argv.slice(2), opt = k => { const i = args.indexOf(k); return i < 0 ? null : args[i + 1]; };
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.woff2': 'font/woff2' };
const server = http.createServer((req, res) => {
  const p = path.join(ROOT, decodeURIComponent(req.url.split('?')[0]));
  if (!p.startsWith(ROOT) || !fs.existsSync(p)) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'Content-Type': MIME[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res);
});
(async () => {
  await new Promise(r => server.listen(8766, r));
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
  page.on('console', m => console.log('[page]', m.text())); page.on('pageerror', e => console.log('[err]', e.message));
  await page.goto('http://localhost:8766/reels/overlay.html' + (args.includes('--guides') ? '?guides=1' : ''));
  await page.waitForFunction('window.ready === true', null, { timeout: 60000 });
  const tl = JSON.parse(fs.readFileSync(path.join(B, 'timeline.json')));
  const stills = opt('--stills');
  if (stills) {
    const dir = path.join(B, 'stills'); fs.mkdirSync(dir, { recursive: true });
    for (const s of stills.split(',').map(Number)) {
      await page.evaluate(t => window.renderAt(t), s);
      const png = path.join(dir, `ov_${s.toFixed(2)}.png`);
      await page.screenshot({ path: png, omitBackground: true });
      // composite on the matching base frame for review
      await new Promise(r => spawn('ffmpeg', ['-v', 'error', '-y', '-ss', String(s), '-i', path.join(B, 'base.mp4'), '-i', png,
        '-filter_complex', '[0][1]overlay,scale=540:-1', '-frames:v', '1', path.join(dir, `t${s.toFixed(2)}.jpg`)]).on('close', r));
      console.log('still', s);
    }
  } else {
    const fps = tl.fps, n = Math.round(tl.duration * fps);
    const out = opt('--out') || path.join(ROOT, 'output/mrtt_takaful_draft.mp4');
    fs.mkdirSync(path.dirname(out), { recursive: true });
    const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-i', path.join(B, 'base.mp4'),
      '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'png', '-i', '-', '-i', path.join(B, 'mix.wav'),
      '-filter_complex', '[0:v]eq=contrast=1.04:saturation=1.06:gamma=0.98[b];[b][1:v]overlay=format=auto,format=yuv420p[v]',
      '-map', '[v]', '-map', '2:a', '-c:v', 'libx264', '-preset', 'slow', '-crf', '15', '-profile:v', 'high', '-r', String(fps),
      '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-shortest', out], { stdio: ['pipe', 'inherit', 'inherit'] });
    const t0 = Date.now();
    for (let f = 0; f < n; f++) {
      await page.evaluate(t => window.renderAt(t), f / fps);
      const buf = await page.screenshot({ type: 'png', omitBackground: true });
      if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
      if (f % 60 === 0) console.log(`frame ${f}/${n}  ${((Date.now() - t0) / 1000 / (f + 1)).toFixed(2)}s/frame`);
    }
    ff.stdin.end(); await new Promise(r => ff.on('close', r));
    console.log('wrote', out);
  }
  await browser.close(); server.close();
})();
