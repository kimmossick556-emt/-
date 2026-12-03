// 묵영보 3D 시연판을 HTML 한 파일로 묶는다.
//   cd demo && npm install && npm run build
// 결과물: ../묵영보_3D시연.html  (three.js와 텍스처가 전부 안에 들어 있어 인터넷 없이 열린다)
import { build } from "esbuild";
import { readFileSync, readdirSync, writeFileSync, statSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const root = join(here, "..");
const out = join(root, "묵영보_3D시연.html");

const result = await build({
	entryPoints: [join(here, "src/main.js")],
	bundle: true,
	minify: true,
	format: "iife",
	target: "es2020",
	write: false,
	legalComments: "none",
});
// HTML 안에 넣을 때 </script> 로 읽히지 않게 한다
const bundle = result.outputFiles[0].text.replace(/<\/script/gi, "<\\/script");

const textures = {};
for (const file of readdirSync(join(root, "textures")).sort()) {
	if (!file.endsWith(".png") || file.startsWith("00_")) continue; // 미리보기 시트는 뺀다
	textures[file] = "data:image/png;base64," + readFileSync(join(root, "textures", file)).toString("base64");
}

const template = readFileSync(join(here, "src/index.html"), "utf8");
const page = template
	.replace("/*__TEXTURES__*/{}", () => JSON.stringify(textures))
	.replace("/*__BUNDLE__*/", () => bundle);
writeFileSync(out, page);
console.log(`묵영보_3D시연.html: ${(statSync(out).size / 1024 / 1024).toFixed(2)} MB, 텍스처 ${Object.keys(textures).length}장`);
