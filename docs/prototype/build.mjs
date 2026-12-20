// scene.js + template.html → prototype.html (three.js를 포함한 단일 파일)
//   npm install && npm run build
import * as esbuild from 'esbuild';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const dir = path.dirname(fileURLToPath(import.meta.url));
const r = await esbuild.build({
  entryPoints: [path.join(dir, 'scene.js')],
  bundle: true, minify: true, format: 'esm', write: false, legalComments: 'none',
});
const js = r.outputFiles[0].text.replace(/<\/script/g, '<\\/script');
const tpl = fs.readFileSync(path.join(dir, 'template.html'), 'utf8');
fs.writeFileSync(path.join(dir, 'prototype.html'), tpl.split('/*BUNDLE*/').join(js).replace('<!--FONT-->', ''));
console.log('prototype.html 생성 완료');
