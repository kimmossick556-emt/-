import sharp from 'sharp';
const [a, b] = process.argv.slice(2);
const A = await sharp(a).raw().toBuffer({ resolveWithObject: true }), B = await sharp(b).raw().toBuffer();
let sum = 0, mx = 0, big = 0; for (let i = 0; i < A.data.length; i++) { const d = Math.abs(A.data[i] - B[i]); sum += d; if (d > mx) mx = d; if (d > 24) big++; }
console.log('mean abs diff', (sum / A.data.length).toFixed(3), 'max', mx, 'frac>24', (big / A.data.length).toFixed(4));
