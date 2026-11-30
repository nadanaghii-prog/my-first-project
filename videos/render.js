// Render scene.html frame-by-frame into an MP4 (30fps).
// Usage: node videos/render.js <folder> [query] [output.mp4]
//   node videos/render.js videos/bunny-family                       -> bunny-family.mp4 (1080x1920)
//   node videos/render.js videos/exam-tips "ar=16x9" exam-16x9.mp4   -> 1920x1080 version
// The folder needs scene.html (defines window.setTime + window.DURATION; optional window.VIDEO_W/H,
// defaulting to 1080x1920, and window.frameKey for stop motion). music.wav is optional (silent if absent).
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');

const FPS = 30;
const here = path.resolve(process.argv[2] || '.');
const query = process.argv[3] ? '?' + process.argv[3].replace(/^\?/, '') : '';
const outName = process.argv[4] || path.basename(here) + '.mp4';

(async () => {
  const browser = await chromium.launch();
  const url = 'file://' + path.join(here, 'scene.html') + query;
  // read the canvas size the scene asks for, then open the real page at that size
  const probe = await browser.newPage();
  await probe.goto(url);
  const [w, h] = await probe.evaluate(() => [window.VIDEO_W || 1080, window.VIDEO_H || 1920]);
  await probe.close();

  const page = await browser.newPage({ viewport: { width: w, height: h } });
  page.on('pageerror', e => console.error('page error:', e.message));
  await page.goto(url);
  await page.evaluate(() => document.fonts.ready);
  if (await page.evaluate(() => typeof window.READY !== 'undefined')) await page.evaluate(() => window.READY);
  const duration = await page.evaluate(() => window.DURATION);
  const frames = Math.round(duration * FPS);
  console.log(`${w}x${h}, ${duration}s, ${frames} frames -> ${outName}`);

  // music.wav is optional: without it the video is silent (e.g. the owner adds her own music)
  const music = path.join(here, 'music.wav');
  const audio = fs.existsSync(music) ? ['-i', music] : [];
  const audioOut = audio.length ? ['-c:a', 'aac', '-b:a', '192k', '-shortest'] : ['-an'];
  const ff = spawn('ffmpeg', [
    '-y', '-v', 'error',
    '-f', 'image2pipe', '-framerate', String(FPS), '-i', '-',
    ...audio,
    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-preset', 'medium',
    ...audioOut, '-movflags', '+faststart',
    path.join(here, outName),
  ], { stdio: ['pipe', 'inherit', 'inherit'] });

  // scenes animated "on twos" (stop motion) can expose window.frameKey(t): frames with the same key
  // are identical, so the previous screenshot is reused instead of rendering again.
  let lastKey, buf;
  for (let i = 0; i < frames; i++) {
    const key = await page.evaluate(t => (window.frameKey ? window.frameKey(t) : t), i / FPS);
    if (key !== lastKey || !buf) {
      await page.evaluate(t => setTime(t), i / FPS);
      buf = await page.screenshot({ type: 'jpeg', quality: 95 });
      lastKey = key;
    }
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    if (i % 60 === 0) console.log(`frame ${i}/${frames}`);
  }
  ff.stdin.end();
  await new Promise(r => ff.on('close', r));
  await browser.close();
  console.log('done -> ' + path.join(here, outName));
})();
