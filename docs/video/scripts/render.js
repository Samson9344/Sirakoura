// Rendu image par image de la composition, envoyé à ffmpeg.
// Usage : node render.js <h|v> <sortie.mp4> [debut_s] [fin_s]
//         node render.js <h|v> --stills <dossier> t1 t2 …   (images de contrôle)
// Nécessite un serveur HTTP local qui sert la racine du projet (voir build.sh).
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const fs = require('fs');

const fmt = process.argv[2];
const PORT = process.env.COMP_PORT || 8765;
const W = fmt === 'h' ? 1920 : 1080, H = fmt === 'h' ? 1080 : 1920;

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
  page.on('console', (m) => { if (m.type() === 'error') console.error('page:', m.text()); });
  page.on('pageerror', (e) => console.error('page error:', e.message));
  await page.goto(`http://localhost:${PORT}/src/composition.html?f=${fmt}`);
  await page.evaluate(() => window.ready);
  if (process.argv[3] === '--stills') {
    const dir = process.argv[4];
    fs.mkdirSync(dir, { recursive: true });
    for (const t of process.argv.slice(5).map(Number)) {
      await page.evaluate((t) => window.render(t), t);
      await page.screenshot({ path: `${dir}/${fmt}-${String(t).padStart(5, '0')}.png` });
    }
    await browser.close();
    return;
  }
  const out = process.argv[3];
  const tl = JSON.parse(fs.readFileSync(__dirname + '/../src/timeline.json'));
  const fps = tl.fps;
  const t0 = parseFloat(process.argv[4] || '0'), t1 = parseFloat(process.argv[5] || tl.duration);
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'mjpeg', '-i', '-',
    '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-pix_fmt', 'yuv420p', '-r', String(fps), '-movflags', '+faststart', out], { stdio: ['pipe', 'inherit', 'inherit'] });
  const n = Math.round((t1 - t0) * fps);
  const started = Date.now();
  for (let i = 0; i < n; i++) {
    const t = t0 + i / fps;
    await page.evaluate((t) => window.render(t), t);
    const buf = await page.screenshot({ type: 'jpeg', quality: 95 });
    if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once('drain', r));
    if (i % 150 === 0) console.log(`${fmt} ${i}/${n} (${((Date.now() - started) / 1000).toFixed(0)} s)`);
  }
  ff.stdin.end();
  await new Promise((r) => ff.on('close', r));
  await browser.close();
})();
