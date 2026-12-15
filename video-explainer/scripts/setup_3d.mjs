#!/usr/bin/env node
// Prepare a work folder for 3D / Hybrid explainer videos:
//   node setup_3d.mjs <work_dir> [--html <work_dir/slug.html>] [--preset dark-neon|clean-studio] [--fx standard|rich] [--force]
// Resolves Three.js r170 (SHA-256 verified), writes <work_dir>/vendor/three.global.js + THREE-LICENSE.txt,
// and optionally copies assets/template_engine_3d.html into <work_dir>.

import crypto from 'node:crypto';
import fs from 'node:fs';
import https from 'node:https';
import os from 'node:os';
import path from 'node:path';
import vm from 'node:vm';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const SKILL_DIR = path.resolve(HERE, '..');
const THREE_TAG = 'r170';
const THREE_SHA256 = '08fd7545d13d2c7fb65ab691530a802dafefd638596501854f267d0fb13c39e7';
const THREE_URLS = [
  `https://raw.githubusercontent.com/mrdoob/three.js/${THREE_TAG}/build/three.module.min.js`,
  `https://cdn.jsdelivr.net/gh/mrdoob/three.js@${THREE_TAG}/build/three.module.min.js`,
];
const THREE_LICENSE = `The MIT License

Copyright © 2010-2024 three.js authors (https://threejs.org/)

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
THE SOFTWARE.
`;

function parseArgs(argv) {
  const o = { _: [] };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a.startsWith('--')) {
      const k = a.slice(2), nx = argv[i + 1];
      if (nx === undefined || nx.startsWith('--')) o[k] = true;
      else { o[k] = nx; i++; }
    } else o._.push(a);
  }
  return o;
}

function sha256(buf) {
  return crypto.createHash('sha256').update(buf).digest('hex');
}

function fetchBytes(url, redirects = 4) {
  return new Promise((resolve, reject) => {
    https.get(url, { headers: { 'User-Agent': 'video-explainer-setup' } }, res => {
      if (res.statusCode >= 300 && res.statusCode < 400 && res.headers.location && redirects > 0) {
        res.resume();
        return resolve(fetchBytes(new URL(res.headers.location, url).href, redirects - 1));
      }
      if (res.statusCode !== 200) {
        res.resume();
        return reject(new Error(`HTTP ${res.statusCode} for ${url}`));
      }
      const chunks = [];
      res.on('data', c => chunks.push(c));
      res.on('end', () => resolve(Buffer.concat(chunks)));
      res.on('error', reject);
    }).on('error', reject);
  });
}

async function resolveThreeBytes(workDir) {
  if (process.env.XV_THREE) {
    const ov = path.resolve(process.env.XV_THREE);
    if (!fs.existsSync(ov)) throw new Error(`XV_THREE file not found: ${ov}`);
    const buf = fs.readFileSync(ov);
    const got = sha256(buf);
    if (got !== THREE_SHA256) throw new Error(`XV_THREE SHA-256 mismatch (expected Three.js ${THREE_TAG} ${THREE_SHA256}, got ${got})`);
    return buf;
  }
  const localNm = path.join(workDir, 'node_modules', 'three', 'build', 'three.module.min.js');
  if (fs.existsSync(localNm)) {
    const buf = fs.readFileSync(localNm);
    if (sha256(buf) === THREE_SHA256) return buf;
  }

  const cacheBase = process.env.LOCALAPPDATA || process.env.XDG_CACHE_HOME || path.join(os.homedir(), '.cache');
  const cacheDir = path.join(cacheBase, 'video-explainer', `three-${THREE_TAG}`);
  const cached = path.join(cacheDir, 'three.module.min.js');
  if (fs.existsSync(cached)) {
    const buf = fs.readFileSync(cached);
    if (sha256(buf) === THREE_SHA256) return buf;
  }

  let lastErr = null;
  for (const url of THREE_URLS) {
    try {
      const buf = await fetchBytes(url);
      const got = sha256(buf);
      if (got !== THREE_SHA256) throw new Error(`SHA-256 mismatch from ${url}: got ${got}`);
      fs.mkdirSync(cacheDir, { recursive: true });
      fs.writeFileSync(cached, buf);
      return buf;
    } catch (e) {
      lastErr = e;
    }
  }
  throw new Error(`Could not download Three.js (${THREE_TAG}). Set XV_THREE to a local three.module.min.js path. Last error: ${lastErr ? lastErr.message : 'unknown'}`);
}

function buildGlobalBundle(src) {
  const expMatch = /\bexport\s*\{([^}]+)\}\s*;?\s*$/.exec(src);
  if (!expMatch) throw new Error('Unexpected ESM footer in verified Three.js module');
  const pairs = expMatch[1].split(',').map(s => s.trim()).filter(Boolean).map(tok => {
    const m = /^(\S+)\s+as\s+(\S+)$/.exec(tok);
    return m ? `${JSON.stringify(m[2])}:${m[1]}` : `${JSON.stringify(tok)}:${tok}`;
  });
  const body = src.slice(0, expMatch.index);
  const globalJs = `/* Three.js ${THREE_TAG} (MIT) - classic script wrapper generated by setup_3d.mjs */\n(function(__xv_global__){\n{\n${body}\n__xv_global__.THREE = Object.freeze({${pairs.join(',')}});\n}\n})(typeof globalThis !== 'undefined' ? globalThis : window);\n`;

  // Verify in an isolated VM context that key classes exist on globalThis.THREE.
  const ctx = vm.createContext({ console, Math, Array, Object, Float32Array, Uint16Array, Uint32Array, Uint8Array, Int32Array, Map, WeakMap, Set, Symbol, Promise, Number, String, RegExp, Error, TypeError, RangeError, Date });
  ctx.globalThis = ctx;
  vm.runInContext(globalJs, ctx);
  for (const k of ['Scene', 'PerspectiveCamera', 'WebGLRenderer', 'Mesh', 'Vector3', 'Color']) {
    if (typeof ctx.THREE?.[k] !== 'function') throw new Error(`Bundle verification failed: THREE.${k} missing`);
  }
  return { globalJs, exportCount: pairs.length };
}

async function main() {
  const a = parseArgs(process.argv.slice(2));
  const workDir = a._[0] ? path.resolve(a._[0]) : '';
  if (!workDir) {
    console.error('Usage: node setup_3d.mjs <work_dir> [--html <work_dir/slug.html>] [--preset dark-neon|clean-studio] [--fx standard|rich] [--force]');
    process.exit(2);
  }
  const preset = a.preset || 'dark-neon';
  if (!['dark-neon', 'clean-studio'].includes(preset)) {
    console.error(`Invalid --preset "${preset}". Expected dark-neon or clean-studio.`);
    process.exit(2);
  }
  const fx = a.fx || 'standard';
  if (!['standard', 'rich'].includes(fx)) {
    console.error(`Invalid --fx "${fx}". Expected standard or rich.`);
    process.exit(2);
  }

  fs.mkdirSync(path.join(workDir, 'vendor'), { recursive: true });
  const verifiedBuf = await resolveThreeBytes(workDir);
  const { globalJs, exportCount } = buildGlobalBundle(verifiedBuf.toString('utf8'));

  const outGlobal = path.join(workDir, 'vendor', 'three.global.js');
  const outLic = path.join(workDir, 'vendor', 'THREE-LICENSE.txt');
  fs.writeFileSync(outGlobal, globalJs, 'utf8');
  fs.writeFileSync(outLic, THREE_LICENSE, 'utf8');
  console.log(`Prepared Three.js ${THREE_TAG} (${exportCount} exports) -> ${outGlobal}`);

  if (a.html && a.html !== true) {
    const htmlOut = path.resolve(a.html);
    if (fs.existsSync(htmlOut) && !a.force) {
      console.log(`Skipped HTML copy (already exists, pass --force to overwrite): ${htmlOut}`);
    } else {
      const tpl = path.join(SKILL_DIR, 'assets', 'template_engine_3d.html');
      let html = fs.readFileSync(tpl, 'utf8');
      html = html.replace(/const LOOK = '(dark-neon|clean-studio)';/, `const LOOK = '${preset}';`);
      html = html.replace(/const FX\s*=\s*'(standard|rich)';/, `const FX   = '${fx}';`);
      fs.mkdirSync(path.dirname(htmlOut), { recursive: true });
      fs.writeFileSync(htmlOut, html, 'utf8');
      console.log(`Copied 3D template (LOOK='${preset}', FX='${fx}') -> ${htmlOut}`);
    }
  }
}

main().catch(e => { console.error('ERROR: ' + e.message); process.exit(1); });
