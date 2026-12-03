// usage: node rebuild.mjs <orig.glb> <deformedDir> <out.glb> [newNormalMap.webp]
// Replaces POSITION/NORMAL of every mesh with model-space arrays from <deformedDir>, optionally the normal map,
// then re-applies the original compression (KHR_mesh_quantization + EXT_meshopt_compression).
import fs from 'node:fs';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';
import { dequantize, quantize, reorder } from '@gltf-transform/functions';
const [inp, dir, out, tex] = process.argv.slice(2);
await MeshoptDecoder.ready; await MeshoptEncoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
const doc = await io.read(inp);
await doc.transform(dequantize());
for (const node of doc.getRoot().listNodes()) {
  const mesh = node.getMesh(); if (!mesh) continue;
  const name = node.getName(), prim = mesh.listPrimitives()[0];
  const P = new Float32Array(fs.readFileSync(`${dir}/${name}.pos.bin`).buffer.slice(0));
  const N = new Float32Array(fs.readFileSync(`${dir}/${name}.nrm.bin`).buffer.slice(0));
  const pa = prim.getAttribute('POSITION'), na = prim.getAttribute('NORMAL');
  if (P.length !== pa.getCount() * 3) throw new Error('count mismatch ' + name);
  pa.setArray(P).setNormalized(false); na.setArray(N).setNormalized(false);
  node.setTranslation([0, 0, 0]).setScale([1, 1, 1]).setRotation([0, 0, 0, 1]);
}
if (tex) for (const t of doc.getRoot().listTextures()) t.setImage(new Uint8Array(fs.readFileSync(tex)));
await doc.transform(
  reorder({ encoder: MeshoptEncoder, target: 'size' }),
  quantize({ quantizePosition: 16, quantizeNormal: 8, quantizeTexcoord: 16, quantizeGeneric: 16, normalizeWeights: false }),
);
doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER });
await io.write(out, doc);
console.log('wrote', out, fs.statSync(out).size);
