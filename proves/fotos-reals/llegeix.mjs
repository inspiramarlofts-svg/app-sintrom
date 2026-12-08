// Runs the app's own photo-reading code (taken from src/app.html as it is) on precomputed text recognition, in the
// order the installed app follows: the photo as it is, then turned 90, 270 and 180 degrees until the days are read.
// usage: node llegeix.mjs <app.html> <dir with vNNN[.gNN].ocr.json and variants.json> <out.json> [YYYY-MM-DD today]
// FILES=vNNN prints the lines and the table of past visits as the app rebuilds them for that photo.
import { readFileSync, writeFileSync, existsSync } from 'node:fs';

const [, , appPath, dir, outPath, hoy = '2026-12-07'] = process.argv;
const src = readFileSync(appPath, 'utf8');
const tros = (a, b) => { const i = src.indexOf(a), j = src.indexOf(b, i); if (i < 0 || j < 0) throw new Error('no trobe ' + a); return src.slice(i, j); };
const codi = [
  src.match(/ {2}const MESES = .*\n/)[0],
  tros('  function leerEtiqueta(', '  // Days at the start whose label')
].join('\n');
const [Y, M, D] = hoy.split('-').map(Number);
const make = new Function('HOY', `
  const pad = (n) => String(n).padStart(2, '0');
  const iso = (d) => d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
  const parseIso = (s) => { const [y, m, d] = s.split('-').map(Number); return new Date(y, m - 1, d); };
  const today = () => new Date(HOY);
  const mondayOf = (d) => { const x = new Date(d); x.setDate(x.getDate() - ((x.getDay() + 6) % 7)); return x; };
  ${codi}
  return { parseFotoCalendar, filasTexto: typeof filasTexto === 'function' ? (w, r) => { const ws = palabrasRectas(w, r); return filasTexto(ws).map((f) => f.t).concat(['--- taula'], tablaVisitas(ws, today()) || []); } : null };`);
const { parseFotoCalendar, filasTexto } = make(new Date(Y, M - 1, D).getTime());

const variants = JSON.parse(readFileSync(dir + '/variants.json', 'utf8'));
const out = [];
for (const v of variants) {
  const r = { id: v.id, font: v.font, tipus: v.tipus, deg: v.deg };
  for (const g of [0, 90, 270, 180]) {
    const f = `${dir}/${v.id}${g ? '.g' + g : ''}.ocr.json`;
    if (!existsSync(f)) continue;
    const ocr = JSON.parse(readFileSync(f, 'utf8'));
    let W = v.mida[0], H = v.mida[1];
    if (g === 90 || g === 270) [W, H] = [H, W];
    let p = null;
    try { p = parseFotoCalendar(ocr, W, H); } catch (e) { r.error = String(e); }
    if (p && process.env.FILES === v.id && filasTexto) {
      const words = [];
      ocr.blocks.forEach((b) => b.lines.forEach((l) => l.elements.forEach((e) => { const q = e.boundingBox; words.push({ s: e.text.trim(), x: q.left, y: q.top, w: q.right - q.left, h: q.bottom - q.top }); })));
      console.log(filasTexto(words, Math.atan2(p.u.y, p.u.x)).join('\n'));
    }
    if (p) { r.gir = g; r.days = p.days.map((d) => d.date); r.extras = p.extras; break; }
  }
  out.push(r);
}
writeFileSync(outPath, JSON.stringify(out, null, 1));
console.log(out.filter((r) => r.days).length + '/' + out.length + ' llegides');
