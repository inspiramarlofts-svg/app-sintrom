# Per-field score of what the app read from each photo, against the values printed on the sheet.
# usage: python3 avalua.py veritat.json res.json [res_abans.json]
# veritat.json (kept OUT of git, it holds a patient's data):
#   {"dies": ["YYYY-MM-DD", ...], "visita": {"fecha", "inr", "farmaco", "dosis"},
#    "historial": [{"fecha", "inr", "farmaco", "dosis", "proxima"}, ...], "control": {"fecha", "turno", "lugar"}}
# A field is OK (same value), BUIT (not read: the person types it) or MAL (a different value: the dangerous case).
import json, re, sys, unicodedata
from collections import defaultdict


def norm(s):
    s = unicodedata.normalize('NFD', str(s or '')).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^0-9a-z]', '', s.replace('.', ',').replace(',', ''))


def num(s):
    m = re.search(r'\d+(?:[.,]\d+)?', str(s or ''))
    return float(m.group(0).replace(',', '.')) if m else None


def cmp(field, got, want):
    if got in (None, '', []): return 'BUIT'
    if field in ('inr', 'dosis'): return 'OK' if num(got) == num(want) else 'MAL'
    # an incomplete value is not a wrong one: "Sintrom" for "SINTROM 4 mg", "nº 18" with no shift name
    if field == 'turno': return 'OK' if norm(want)[:6] in norm(got) else 'BUIT' if not re.search('[a-z]{3}', norm(got)) else 'MAL'
    if field == 'farmaco' and not re.search(r'\d', str(got)) and norm(want).startswith(norm(got)): return 'BUIT'
    return 'OK' if norm(got) == norm(want) else 'MAL'


def fields(r, V):
    """Every field of one photo: name -> OK / BUIT / MAL."""
    f = {}
    ex = r.get('extras') or {}
    f['dies'] = 'BUIT' if not r.get('days') else ('OK' if r['days'] == V['dies'] else 'MAL')
    vi = ex.get('inr') or {}
    got = {'fecha': vi.get('fecha'), 'inr': vi.get('valor'), 'farmaco': vi.get('farmaco'), 'dosis': vi.get('dosis')}
    for k, want in V['visita'].items(): f['visita.' + k] = cmp(k, got.get(k), want)
    hist = ex.get('historial') or []
    for i, h in enumerate(V['historial']):
        g = next((x for x in hist if x.get('fecha') == h['fecha']), None)
        for k, want in h.items():
            f[f'historial.{k}'] = f.get(f'historial.{k}', []) + [cmp(k, (g or {}).get('valor' if k == 'inr' else k), want) if g or k == 'fecha' else 'BUIT']
    # rows that are not on the sheet at all
    fechas = {h['fecha'] for h in V['historial']}
    f['historial.files_falses'] = ['MAL'] * sum(1 for x in hist if x.get('fecha') not in fechas)
    c = ex.get('control') or {}
    for k, want in V['control'].items(): f['control.' + k] = cmp(k, c.get(k), want)
    return f


def taula(res, V):
    tot = defaultdict(lambda: defaultdict(int))
    perfecte = 0
    per_tipus = defaultdict(lambda: [0, 0])
    for r in res:
        f = fields(r, V)
        tots_ok = True
        for k, v in f.items():
            for x in (v if isinstance(v, list) else [v]):
                tot[k][x] += 1
                if x != 'OK': tots_ok = False
        tots_ok = tots_ok and not f['historial.files_falses']
        perfecte += tots_ok
        per_tipus[r['tipus']][0] += tots_ok; per_tipus[r['tipus']][1] += 1
    return tot, perfecte, per_tipus


V = json.load(open(sys.argv[1]))
res = json.load(open(sys.argv[2]))
abans = json.load(open(sys.argv[3])) if len(sys.argv) > 3 else None
t, p, pt = taula(res, V)
if abans: ta, pa, pta = taula(abans, V)
print('%-26s %s' % ('camp', ('abans OK  ' if abans else '') + 'ara OK   BUIT   MAL'))
for k in t:
    if k == 'historial.files_falses':
        continue
    n = sum(t[k].values())
    pct = lambda d: 100 * d['OK'] / max(1, sum(d.values()))
    print('%-26s %s%6.1f%% %6d %5d' % (k, ('%6.1f%%   ' % pct(ta[k])) if abans else '', pct(t[k]), t[k]['BUIT'], t[k]['MAL']))
print('files inventades (historial):', ('abans %d, ' % ta['historial.files_falses']['MAL']) if abans else '', 'ara', t['historial.files_falses']['MAL'])
print('fotos amb TOT correcte: ' + (('abans %d/%d, ' % (pa, len(abans))) if abans else '') + 'ara %d/%d' % (p, len(res)))
print('\nper tipus de foto (tot correcte):')
for k in sorted(pt): print('  %-12s %s%d/%d' % (k, ('abans %d/%d, ara ' % tuple(pta[k])) if abans else '', pt[k][0], pt[k][1]))
