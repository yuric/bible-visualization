// Runs every check side by side:  npm test
import { spawn } from 'node:child_process'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
const here = path.dirname(fileURLToPath(import.meta.url)), jobs = [['recount.mjs'], ['english.mjs'], ['library-recount.mjs'], ['library-index.mjs'], ['library-titles.mjs'], ['library-senses.mjs'], ['library-loader.mjs'], ['page.mjs']];
for (const ONLY of ['heb', 'grk']) jobs.push(['original.mjs', { ONLY }]);
const done = await Promise.all(jobs.map(([file, env = {}]) => new Promise(end => {
  const p = spawn(process.execPath, [path.join(here, file)], { env: { ...process.env, ...env } }); let out = '';
  p.stdout.on('data', x => out += x); p.stderr.on('data', x => out += x);
  p.on('close', code => { const name = [file, ...Object.values(env)].join(' '); console.log(code ? `FAILED ${name}\n${out}` : `${name}: ${out.trim().split('\n').pop()}`); end(code); });
})));
process.exitCode = done.some(Boolean) ? 1 : 0;
