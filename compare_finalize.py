# -*- coding: utf-8 -*-
# Cross-session comparison + canonical dataset from sweep4 (fresh single session).
import csv, glob, os, json

D = r'C:\kruko\autosplit-sweep'

def read_text(path):
    b = open(path, 'rb').read()
    if b.startswith(b'\xff\xfe'):
        return b.decode('utf-16', errors='replace').lstrip('\ufeff')
    if b.startswith(b'\xef\xbb\xbf'):
        return b.decode('utf-8-sig', errors='replace')
    try:
        return b.decode('utf-8')
    except Exception:
        return b.decode('cp1251', errors='replace')

def parse_run(path):
    txt = read_text(path)
    lines = [l for l in txt.splitlines() if l.strip()]
    rdr = csv.DictReader(lines)
    out = {}
    for r in rdr:
        nprompt = int(float(r.get('n_prompt') or 0))
        ngen = int(float(r.get('n_gen') or 0))
        if nprompt > 0:
            out['pp'] = dict(n=nprompt, ts=float(r['avg_ts']), sd=float(r['stddev_ts']), ns=float(r['avg_ns']))
        elif ngen > 0:
            out['tg'] = dict(n=ngen, ts=float(r['avg_ts']), sd=float(r['stddev_ts']), ns=float(r['avg_ns']))
    return out

def mstok(rec):
    return rec['ns'] / rec['n'] / 1e6

def load(prefix):
    out = {}
    for f in sorted(glob.glob(os.path.join(D, 'run_' + prefix + '_*.csv'))):
        name = os.path.basename(f)[4:-4]
        out[name] = parse_run(f)
    return out

s3 = load('s3'); s3b = load('s3b'); s4 = load('s4'); r2 = load('r2')

def get(d, tag, key):
    for name in d:
        nm = name.replace('s3b_', 's3_')
        if nm == tag or name == tag:
            return d[name].get(key)
    return None

print('TG, ms/token (ниже = лучше). s3 = первая сессия, s3b = пересъёмка 60/50, s4 = свежая сессия')
print(f"{'share':>6} | {'s3':>7} | {'s3b':>7} | {'s4':>7}")
for tag, sh in [('s3_fast', 100), ('s3_90_10', 90), ('s3_80_20', 80), ('s3_70_30', 70), ('s3_60_40', 60), ('s3_50_50', 50), ('s3_30_70', 30), ('s3_slow', 0)]:
    v3 = get(s3, tag, 'tg'); vb = get(s3b, tag, 'tg'); v4 = get(s4, tag.replace('s3_', 's4_'), 'tg')
    f = lambda v: f"{mstok(v):7.2f}" if v else '      -'
    print(f"{sh:5}% | {f(v3)} | {f(vb)} | {f(v4)}")

print()
print('PP, ms/token. r2 = вторая сессия, s4 = свежая сессия')
print(f"{'share':>6} | {'r2':>7} | {'s4':>7}")
for tag, sh in [('r2_fast_a', 100), ('r2_90_10', 90), ('r2_80_20', 80), ('r2_70_30', 70), ('r2_60_40', 60), ('r2_50_50', 50), ('r2_30_70', 30), ('r2_slow_a', 0)]:
    v2 = get(r2, tag, 'pp'); v4 = get(s4, tag.replace('r2_', 's4_').replace('_a', '_a'), 'pp')
    f = lambda v: f"{mstok(v):7.2f}" if v else '      -'
    print(f"{sh:5}% | {f(v2)} | {f(v4)}")

print()
print('DRIFT s4 (start vs end):')
for key, lbl in (('pp', 'pp256'), ('tg', 'tg256')):
    fa = s4['s4_fast_a'][key]['ts']; fb = s4['s4_fast_b'][key]['ts']
    sa = s4['s4_slow_a'][key]['ts']; sb = s4['s4_slow_b'][key]['ts']
    print(f"  fast {lbl}: {fa:7.1f} -> {fb:7.1f} ({(fb/fa-1)*100:+5.1f}%)   slow {lbl}: {sa:7.1f} -> {sb:7.1f} ({(sb/sa-1)*100:+5.1f}%)")

# canonical: s4
tg_f = mstok(s4['s4_fast_a']['tg']) * 0.5 + mstok(s4['s4_fast_b']['tg']) * 0.5
tg_s = mstok(s4['s4_slow_a']['tg']) * 0.5 + mstok(s4['s4_slow_b']['tg']) * 0.5
pp_f = mstok(s4['s4_fast_a']['pp']) * 0.5 + mstok(s4['s4_fast_b']['pp']) * 0.5
pp_s = mstok(s4['s4_slow_a']['pp']) * 0.5 + mstok(s4['s4_slow_b']['pp']) * 0.5
s_tg = tg_s / (tg_f + tg_s)
s_pp = pp_s / (pp_f + pp_s)
print()
print(f"CANONICAL s4: tg fast {tg_f:.2f} slow {tg_s:.2f} ms/tok  balance {s_tg*100:.1f}% | pp fast {pp_f:.2f} slow {pp_s:.2f} balance {s_pp*100:.1f}%")

pairs = [0.90, 0.80, 0.70, 0.60, 0.50, 0.30]
points = []
print()
print(f"{'share':>6} | {'tg ms':>7} {'tg pred':>8} {'dev':>7} | {'pp ms':>7} {'pp pred':>8} {'dev':>7}")
for s in pairs:
    tn = 's4_' + str(int(s * 100)) + '_' + str(100 - int(s * 100))
    t_ms = mstok(s4[tn]['tg']); t_pred = s * tg_f + (1 - s) * tg_s
    p_ms = mstok(s4[tn]['pp']); p_pred = s * pp_f + (1 - s) * pp_s
    t_sd = s4[tn]['tg']['sd'] / s4[tn]['tg']['ts'] * 100
    p_sd = s4[tn]['pp']['sd'] / s4[tn]['pp']['ts'] * 100
    print(f"{s*100:5.0f}% | {t_ms:7.2f} {t_pred:8.2f} {(t_ms/t_pred-1)*100:+6.1f}% | {p_ms:7.2f} {p_pred:8.2f} {(p_ms/p_pred-1)*100:+6.1f}%")
    points.append(dict(share_f=s, tg_ms=t_ms, tg_pred=t_pred, tg_sd=t_sd, pp_ms=p_ms, pp_pred=p_pred, pp_sd=p_sd))

json.dump(dict(
    tg_fast_ms=tg_f, tg_slow_ms=tg_s, pp_fast_ms=pp_f, pp_slow_ms=pp_s,
    tg_fast_sd=s4['s4_fast_a']['tg']['sd'] / s4['s4_fast_a']['tg']['ts'] * 100,
    tg_slow_sd=s4['s4_slow_a']['tg']['sd'] / s4['s4_slow_a']['tg']['ts'] * 100,
    pp_fast_sd=s4['s4_fast_a']['pp']['sd'] / s4['s4_fast_a']['pp']['ts'] * 100,
    pp_slow_sd=s4['s4_slow_a']['pp']['sd'] / s4['s4_slow_a']['pp']['ts'] * 100,
    s_tg=s_tg, s_pp=s_pp, points=points),
    open(os.path.join(D, 'summary_final.json'), 'w'), indent=1)
print('\nsaved summary_final.json (canonical = sweep4)')
