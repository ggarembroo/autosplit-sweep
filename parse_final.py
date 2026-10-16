# -*- coding: utf-8 -*-
# Final autosplit dataset: tg from sweep3 (firm, n=256 r=3) + s3b reruns for noisy points,
# pp from sweep2 (n=256 r=2). Emits summary_final.json for the chart.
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

tg = {}
for f in sorted(glob.glob(os.path.join(D, 'run_s3_*.csv'))):
    tg[os.path.basename(f)[4:-4]] = parse_run(f)
for f in sorted(glob.glob(os.path.join(D, 'run_s3b_*.csv'))):
    tg[os.path.basename(f)[4:-4]] = parse_run(f)
for k in ('s3b_60_40', 's3b_50_50'):
    if k in tg:
        tg[k.replace('s3b_', 's3_')] = tg[k]
pp = {}
for f in sorted(glob.glob(os.path.join(D, 'run_r2_*.csv'))):
    pp[os.path.basename(f)[4:-4]] = parse_run(f)

tg_f = mstok(tg['s3_fast']['tg']); tg_s = mstok(tg['s3_slow']['tg'])
pp_f = (mstok(pp['r2_fast_a']['pp']) + mstok(pp['r2_fast_b']['pp'])) / 2
pp_s = (mstok(pp['r2_slow_a']['pp']) + mstok(pp['r2_slow_b']['pp'])) / 2
tg_f_sd = tg['s3_fast']['tg']['sd'] / tg['s3_fast']['tg']['ts'] * 100
tg_s_sd = tg['s3_slow']['tg']['sd'] / tg['s3_slow']['tg']['ts'] * 100
pp_f_sd = pp['r2_fast_a']['pp']['sd'] / pp['r2_fast_a']['pp']['ts'] * 100
pp_s_sd = pp['r2_slow_a']['pp']['sd'] / pp['r2_slow_a']['pp']['ts'] * 100

s_tg = tg_s / (tg_f + tg_s)
s_pp = pp_s / (pp_f + pp_s)

print(f"TG baselines (ms/tok): fast {tg_f:.2f} (sd {tg_f_sd:.1f}%)  slow {tg_s:.2f} (sd {tg_s_sd:.1f}%)   balance s* = {s_tg*100:.1f}% on fast")
print(f"PP baselines (ms/tok): fast {pp_f:.2f} (sd {pp_f_sd:.1f}%)  slow {pp_s:.2f} (sd {pp_s_sd:.1f}%)   balance s* = {pp_s/(pp_f+pp_s)*100:.1f}% on fast")
print()

pairs = [0.90, 0.80, 0.70, 0.60, 0.50, 0.30]
hdr = f"{'share fast':>10} | {'tg ms':>7} {'tg model':>8} {'dev':>7} {'sd':>6} | {'pp ms':>7} {'pp model':>8} {'dev':>7} {'sd':>6}"
print(hdr); print('-' * len(hdr))
points = []
for s in pairs:
    tn = 's3_' + str(int(s * 100)) + '_' + str(100 - int(s * 100))
    pn = 'r2_' + str(int(s * 100)) + '_' + str(100 - int(s * 100))
    t_ms = mstok(tg[tn]['tg']); t_pred = s * tg_f + (1 - s) * tg_s
    p_ms = mstok(pp[pn]['pp']); p_pred = s * pp_f + (1 - s) * pp_s
    t_sd = tg[tn]['tg']['sd'] / tg[tn]['tg']['ts'] * 100
    p_sd = pp[pn]['pp']['sd'] / pp[pn]['pp']['ts'] * 100
    print(f"{s*100:9.0f}% | {t_ms:7.2f} {t_pred:8.2f} {(t_ms/t_pred-1)*100:+6.1f}% {t_sd:5.1f}% | {p_ms:7.2f} {p_pred:8.2f} {(p_ms/p_pred-1)*100:+6.1f}% {p_sd:5.1f}%")
    points.append(dict(share_f=s, tg_ms=t_ms, tg_pred=t_pred, tg_sd=t_sd, pp_ms=p_ms, pp_pred=p_pred, pp_sd=p_sd))

json.dump(dict(
    tg_fast_ms=tg_f, tg_slow_ms=tg_s, pp_fast_ms=pp_f, pp_slow_ms=pp_s,
    tg_fast_sd=tg_f_sd, tg_slow_sd=tg_s_sd, pp_fast_sd=pp_f_sd, pp_slow_sd=pp_s_sd,
    s_tg=s_tg, s_pp=s_pp,
    tg_fast_ts=tg['s3_fast']['tg']['ts'], tg_slow_ts=tg['s3_slow']['tg']['ts'],
    pp_fast_ts=(pp['r2_fast_a']['pp']['ts'] + pp['r2_fast_b']['pp']['ts']) / 2,
    pp_slow_ts=(pp['r2_slow_a']['pp']['ts'] + pp['r2_slow_b']['pp']['ts']) / 2,
    points=points), open(os.path.join(D, 'summary_final.json'), 'w'), indent=1)
print('\nsaved summary_final.json')
