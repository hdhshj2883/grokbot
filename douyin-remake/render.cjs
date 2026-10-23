// 用无头浏览器逐帧渲染 index.html，再交给 ffmpeg 合成 MP4。
// 用法：node render.cjs [--still 秒,秒,...]
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');
const T = require('./timeline.js');

const OUT = path.join(__dirname, 'out');
fs.mkdirSync(OUT, { recursive: true });

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: T.W, height: T.H } });
  await page.goto('file://' + path.join(__dirname, 'index.html') + '?render=1');
  await page.evaluate(() => window.ready);

  const grab = async (t, type = 'jpeg') => {
    const url = await page.evaluate(([t, type]) => {
      window.renderAt(t);
      return document.getElementById('c').toDataURL('image/' + type, 0.95);
    }, [t, type]);
    return Buffer.from(url.split(',')[1], 'base64');
  };

  const stillArg = process.argv.indexOf('--still');
  if (stillArg > 0) {
    for (const t of process.argv[stillArg + 1].split(',').map(Number)) {
      fs.writeFileSync(path.join(OUT, `still-${t}.png`), await grab(t, 'png'));
    }
    await browser.close();
    return;
  }

  fs.writeFileSync(path.join(OUT, 'cover.png'), await grab(2.6, 'png'));
  const ff = spawn('ffmpeg', [
    '-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(T.FPS), '-c:v', 'mjpeg', '-i', '-',
    '-i', path.join(OUT, 'audio.wav'),
    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-preset', 'medium',
    '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart',
    path.join(OUT, 'ai-1000-math.mp4'),
  ], { stdio: ['pipe', 'inherit', 'inherit'] });
  const frames = Math.round(T.DURATION * T.FPS);
  for (let i = 0; i < frames; i++) {
    const buf = await grab(i / T.FPS);
    if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once('drain', r));
    if (i % 300 === 0) console.log(`frame ${i}/${frames}`);
  }
  ff.stdin.end();
  await new Promise((r) => ff.on('close', r));
  await browser.close();
  console.log('done');
})();
