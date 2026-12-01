// contact sheet: node sheet.mjs out.png cols img1 img2 ...   (uses sharp)
import sharp from 'sharp';
const [out, colsS, ...imgs] = process.argv.slice(2);
const cols = +colsS;
const metas = await Promise.all(imgs.map((f) => sharp(f).metadata()));
const w = metas[0].width, h = metas[0].height, rows = Math.ceil(imgs.length / cols);
await sharp({ create: { width: w * cols, height: h * rows, channels: 3, background: '#000' } })
  .composite(imgs.map((f, i) => ({ input: f, left: (i % cols) * w, top: Math.floor(i / cols) * h })))
  .png().toFile(out);
console.log(out, w * cols, h * rows);
