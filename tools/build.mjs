// node build.mjs DATA_DIR OUT.html [SITE_URL]  - puts data, library and scripts into one page
// With SITE_URL it also adds the sharing preview, which needs a full address for its picture.
import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
const here = path.dirname(fileURLToPath(import.meta.url)), src = fs.existsSync(path.join(here, 'page.html')) ? here : path.join(here, '../src');
const [, , D, OUT, SITE] = process.argv, code = f => fs.readFileSync(path.join(src, f), 'utf8'), b64 = f => fs.readFileSync(path.join(D, f)).toString('base64');
const three = [path.join(D, 'three.min.js'), path.join(src, 'three.min.js')].find(f => fs.existsSync(f));
const share = SITE ? `<link rel="canonical" href="${SITE}/">\n<meta property="og:type" content="website"><meta property="og:title" content="Bible Galaxy"><meta property="og:description" content="Every verse of the Bible is a star. Search any word, in English, Hebrew or Greek, to see everywhere it reaches."><meta property="og:url" content="${SITE}/"><meta property="og:image" content="${SITE}/share.jpg"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image">` : '';
const parts = {
  __SHARE__: share, __DATA__: fs.readFileSync(path.join(D, 'data.json'), 'utf8').replace(/</g, '\\u003c'),
  __TEXT__: b64('text.gz'), __XREF__: b64('xref.gz'), __WORDS__: b64('words.gz'), __ORIG__: b64('orig.gz'), __HEB__: b64('heb.gz'), __GRK__: b64('grk.gz'),
  __THREE__: fs.readFileSync(three, 'utf8').replace(/<\/script/gi, '<\\/script'), __ENGINE__: code('engine.js'), __INDEX__: code('words.js'), __ORIGINAL__: code('original.js'), __UI__: code('ui.js'),
};
let page = code('page.html'); for (const k in parts) page = page.split(k).join(parts[k]);
fs.mkdirSync(path.dirname(path.resolve(OUT)), { recursive: true }); fs.writeFileSync(OUT, page);
const extra = path.join(here, '../static'); if (fs.existsSync(extra)) fs.cpSync(extra, path.dirname(path.resolve(OUT)), { recursive: true }); // headers and the sharing picture
 console.log(OUT, (page.length / 1e6).toFixed(2) + ' MB');
