// resheet.mjs out.png cols tile img...   — downscaled contact sheet from existing stills
const sharp = (await import('/home/user/-/bosses/tools/node_modules/sharp/lib/index.js')).default;
const [out, colsS, tileS, ...files] = process.argv.slice(2); const cols = +colsS, tile = +tileS;
const m = await sharp(files[0]).metadata(), th = Math.round(tile * m.height / m.width), rows = Math.ceil(files.length / cols);
const tiles = await Promise.all(files.map((f) => sharp(f).resize(tile, th).toBuffer()));
await sharp({ create: { width: tile * cols, height: th * rows, channels: 3, background: '#000' } }).composite(tiles.map((b, i) => ({ input: b, left: (i % cols) * tile, top: Math.floor(i / cols) * th }))).png().toFile(out);
console.log(out, tile * cols, th * rows);
