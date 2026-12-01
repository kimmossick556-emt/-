// embed.mjs <htmlIn> <htmlOut> <scriptId>=<file> [...]: swap the payload of <script id=...> blocks (binary files are base64-encoded)
import fs from 'node:fs';
const [inp, out, ...pairs] = process.argv.slice(2);
let html = fs.readFileSync(inp, 'utf8');
for (const pr of pairs) {
  const [id, file] = pr.split('=');
  const re = new RegExp(`(<script[^>]*id="${id}"[^>]*>)([\\s\\S]*?)(</script>)`);
  if (!re.test(html)) throw new Error('no script #' + id);
  const isText = /\.(json|js|txt)$/.test(file);
  const payload = isText ? fs.readFileSync(file, 'utf8') : fs.readFileSync(file).toString('base64');
  html = html.replace(re, (_, a, b, c) => a + (isText ? payload : '\n' + payload + '\n') + c);
  console.log('embedded', id, '<-', file, payload.length);
}
fs.writeFileSync(out, html);
console.log('wrote', out, fs.statSync(out).size);
