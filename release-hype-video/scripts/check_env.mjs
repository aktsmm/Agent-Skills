// Preflight for the release hype video toolchain. Exit 0 = ready, 1 = something required is missing.
//   node check_env.mjs [--project <dir>]
// --project also checks that dependencies are installed (puppeteer-core) in that folder.
import { spawnSync } from 'node:child_process';
import { existsSync } from 'node:fs';
import { join } from 'node:path';

const args = process.argv.slice(2);
const projectIndex = args.indexOf('--project');
const project = projectIndex >= 0 ? args[projectIndex + 1] : null;

const rows = [];
const check = (name, ok, detail, fix) => rows.push({ name, ok, detail, fix });

const [major, minor] = process.versions.node.split('.').map(Number);
check('node >= 22.12', major > 22 || (major === 22 && minor >= 12), process.version, 'Install Node.js 22.12 or later.');

for (const tool of ['ffmpeg', 'ffprobe']) {
  const run = spawnSync(tool, ['-version'], { encoding: 'utf8' });
  const found = run.status === 0;
  check(tool, found, found ? run.stdout.split('\n')[0] : 'not found on PATH', `Install FFmpeg and put ${tool} on PATH.`);
}

const home = process.env.LOCALAPPDATA;
const browsers = [
  process.env.BROWSER_PATH,
  ...(home ? [join(home, 'Google', 'Chrome', 'Application', 'chrome.exe')] : []),
  '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge',
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  '/Applications/Chromium.app/Contents/MacOS/Chromium',
  'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
  'C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe',
  'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
  '/usr/bin/google-chrome',
  '/usr/bin/chromium',
  '/usr/bin/microsoft-edge',
].filter(Boolean);
const browser = browsers.find((p) => existsSync(p));
check('Chromium-based browser', Boolean(browser), browser ?? 'none found', 'Install Edge or Chrome, or set BROWSER_PATH.');

if (project) {
  const installed = existsSync(join(project, 'node_modules', 'puppeteer-core'));
  check('puppeteer-core installed', installed, installed ? 'yes' : 'missing', `Run npm install in ${project}. If the registry is blocked, install from an unrestricted environment.`);
}

for (const row of rows) console.log(`${row.ok ? 'OK     ' : 'MISSING'}  ${row.name.padEnd(26)} ${row.detail}`);
const missing = rows.filter((row) => !row.ok);
for (const row of missing) console.log(`  fix: ${row.fix}`);
process.exit(missing.length ? 1 : 0);
