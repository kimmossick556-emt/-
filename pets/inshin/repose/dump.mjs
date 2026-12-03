// Dump every mesh of a GLB as model-space float arrays (+ indices, uv, flow) to <outdir>/<name>.*.bin and meta.json
import fs from 'node:fs';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';
import { dequantize } from '@gltf-transform/functions';
const [inp, outdir] = process.argv.slice(2);
await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const doc = await io.read(inp);
await doc.transform(dequantize());
fs.mkdirSync(outdir, { recursive: true });
const meta = {};
for (const node of doc.getRoot().listNodes()) {
  const mesh = node.getMesh(); if (!mesh) continue;
  const prim = mesh.listPrimitives()[0];
  const M = node.getWorldMatrix();
  const name = node.getName();
  const pos = prim.getAttribute('POSITION'), nrm = prim.getAttribute('NORMAL');
  const n = pos.getCount(), P = new Float32Array(n * 3), N = new Float32Array(n * 3), v = [0, 0, 0];
  for (let i = 0; i < n; i++) {
    pos.getElement(i, v);
    P[i*3] = M[0]*v[0]+M[4]*v[1]+M[8]*v[2]+M[12]; P[i*3+1] = M[1]*v[0]+M[5]*v[1]+M[9]*v[2]+M[13]; P[i*3+2] = M[2]*v[0]+M[6]*v[1]+M[10]*v[2]+M[14];
    nrm.getElement(i, v); const l = Math.hypot(...v) || 1; N[i*3] = v[0]/l; N[i*3+1] = v[1]/l; N[i*3+2] = v[2]/l;
  }
  fs.writeFileSync(`${outdir}/${name}.pos.bin`, Buffer.from(P.buffer));
  fs.writeFileSync(`${outdir}/${name}.nrm.bin`, Buffer.from(N.buffer));
  fs.writeFileSync(`${outdir}/${name}.idx.bin`, Buffer.from(new Uint32Array(prim.getIndices().getArray()).buffer));
  const uv = prim.getAttribute('TEXCOORD_0');
  if (uv) fs.writeFileSync(`${outdir}/${name}.uv.bin`, Buffer.from(new Float32Array(uv.getArray()).buffer));
  const fl = prim.getAttribute('_FLOW');
  if (fl) fs.writeFileSync(`${outdir}/${name}.flow.bin`, Buffer.from(new Float32Array(fl.getArray()).buffer));
  meta[name] = { count: n, tris: prim.getIndices().getCount() / 3, uv: !!uv, flow: !!fl, uvNorm: uv?.getNormalized(), flowNorm: fl?.getNormalized(), uvType: uv?.getComponentType(), flowType: fl?.getComponentType() };
}
for (const t of doc.getRoot().listTextures()) { fs.writeFileSync(`${outdir}/${t.getName() || 'tex'}.${t.getMimeType().split('/')[1]}`, t.getImage()); meta.tex = { name: t.getName(), mime: t.getMimeType(), size: t.getSize() }; }
fs.writeFileSync(`${outdir}/meta.json`, JSON.stringify(meta, null, 1));
console.log(JSON.stringify(meta, null, 1));
