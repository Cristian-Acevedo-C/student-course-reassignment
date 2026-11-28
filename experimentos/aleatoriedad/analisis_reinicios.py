#!/usr/bin/env python3
"""Análisis pre-especificado de los reinicios de la mejora (docs/PROTOCOLO_REINICIOS.md).

Uso:
  python analisis_reinicios.py calibracion <dir_reinicios_cal> <bks.csv> <salida> [--control <etapa2_grilla_ligero.csv.gz>]
  python analisis_reinicios.py validacion  <dir_reinicios_val> <salida> --R <R congelado> [--control <val_grilla_ligero.csv.gz>]
Lee <dir>/individual.csv (o reinicios_ligero.csv.gz). Mismas convenciones que protocolo.py de la etapa 2.
"""
import argparse, json
from pathlib import Path
import numpy as np, pandas as pd
from scipy.stats import wilcoxon

ALPHA, B, SEED, TOL = 0.05, 10_000, 20261129, 1e-6
W0, RS = 250_000, (2, 5, 10)


def cargar(d):
    d = Path(d)
    p = d / 'individual.csv' if (d / 'individual.csv').exists() else d / 'reinicios_ligero.csv.gz'
    return pd.read_csv(p, low_memory=False)


def holm(p):
    p = np.asarray(p, float); o = np.argsort(p); m = len(p)
    adj = np.minimum(1, np.maximum.accumulate((m - np.arange(m)) * p[o])); h = np.empty(m); h[o] = adj
    return h


def boot(d, fam, rng):
    acc = np.zeros(B); tot = 0
    for f in np.unique(fam):
        v = d[fam == f]; acc += v[rng.integers(0, len(v), size=(B, len(v)))].sum(axis=1); tot += len(v)
    return np.percentile(acc / tot, [2.5, 97.5])


def contraste(x, w, r, base, rng):
    s = x[x.budget == w].groupby(['instance', 'L', 'P', 'C', 'R']).fo.mean().unstack('R').reset_index()
    d = (s[r] - s[base]).values
    fam = (s.L.astype(str) + '_' + s.P.astype(str) + '_' + s.C.astype(str)).values
    nz = d[np.abs(d) > TOL]
    lo, hi = boot(d, fam, rng)
    porL = s.groupby('L')[[base, r]].mean(); porP = s.groupby('P')[[base, r]].mean()
    return dict(W=int(w), R=int(r), base=int(base), media_base=float(s[base].mean()), media_R=float(s[r].mean()),
                dif=float(d.mean()), ic_bajo=float(lo), ic_alto=float(hi), p=float(wilcoxon(nz).pvalue) if len(nz) else 1.0,
                mejora=int((d < -TOL).sum()), empata=int((np.abs(d) <= TOL).sum()), empeora=int((d > TOL).sum()),
                baja_en_todo_L=bool((porL[r] < porL[base]).all()), baja_en_P3=bool(porP.loc[3, r] < porP.loc[3, base]),
                infactibles=int((x[(x.budget == w) & (x.R == r)].feasible != 1).sum()),
                porL={int(k): [float(v[base]), float(v[r])] for k, v in porL.iterrows()},
                porP={int(k): [float(v[base]), float(v[r])] for k, v in porP.iterrows()})


def control(x, ctrl):
    if not ctrl: return None
    e = pd.read_csv(ctrl, low_memory=False); e = e[e.A == 1][['instance', 'rep', 'fo']]
    r = x[(x.budget == W0) & (x.R == 1)][['instance', 'rep', 'fo']].merge(e, on=['instance', 'rep'], suffixes=('', '_e2'))
    return dict(filas=len(r), iguales=int(np.isclose(r.fo, r.fo_e2).sum()))


def resumen(x, bks=None):
    g = []
    for (w, r), s in x.groupby(['budget', 'R']):
        i = s.groupby('instance'); fo = i.fo.mean()
        f = dict(W=int(w), R=int(r), fo=fo.mean(), mediana=fo.median(), f1=s.f1.mean(), T=s['T'].mean(), certificadas=int((i.certified.mean() == 1).sum()),
                 corridas_cert=int(s.certified.sum()), infactibles=int((s.feasible != 1).sum()), cpu=s.cpu_total.mean(), cpu_max=s.cpu_total.max(),
                 reinicios=s.restarts_run.mean(), gana_primero=float((s.winner == 0).mean()))
        for P in (3, 5, 7): f[f'fo_P{P}'] = fo[s.groupby('instance').P.first() == P].mean()
        if bks is not None:
            b = bks.set_index('instancia').reindex(fo.index)
            f.update(gana_scip=int((fo < b.bks - TOL).sum()), empata_scip=int(((fo - b.bks).abs() <= TOL).sum()), pierde_scip=int((fo > b.bks + TOL).sum()),
                     opt_alcanzado=int(((b.optimo_probado == 1) & (fo <= b.bks + TOL)).sum()))
        g.append(f)
    return pd.DataFrame(g)


def calibracion(a):
    rng = np.random.default_rng(SEED); x = cargar(a.dir); out = Path(a.salida); out.mkdir(parents=True, exist_ok=True)
    con = [contraste(x, w, r, 1, rng) for w in sorted(x.budget.unique()) for r in RS]
    for c, q in zip(con, holm([c['p'] for c in con])):
        c['p_holm'] = float(q); c['criterio4'] = bool(q < ALPHA and c['ic_alto'] < 0)
        c['cumple_1a3'] = bool(c['baja_en_todo_L'] and c['baja_en_P3'] and c['infactibles'] == 0); c['cumple_todo'] = c['cumple_1a3'] and c['criterio4']
    prin = next(c for c in con if c['W'] == W0 and c['R'] == 5); adopta = prin['cumple_todo']
    s = x[x.budget == W0].groupby(['instance', 'R']).fo.mean().unstack(); mejor = int(s.mean().idxmin())
    sel = [contraste(x, W0, r, mejor, rng) for r in sorted(s.columns) if r != mejor]
    for c, q in zip(sel, holm([c['p'] for c in sel])): c['p_holm'] = float(q); c['difiere'] = bool(q < ALPHA)
    nodif = {c['R']: not c['difiere'] for c in sel}; nodif[mejor] = True
    cumple = {c['R']: c['cumple_1a3'] for c in con if c['W'] == W0}
    elegido = min(r for r in s.columns if r > 1 and nodif[r] and cumple.get(r, False)) if adopta else 1
    res = dict(adopta=adopta, principal=prin, mejor_R=mejor, R_elegido=int(elegido), contrastes=con, con_mejor=sel, control=control(x, a.control))
    (out / 'calibracion.json').write_text(json.dumps(res, indent=1, ensure_ascii=False))
    resumen(x, pd.read_csv(a.bks)).to_csv(out / 'resumen_cal.csv', index=False)
    return res


def validacion(a):
    rng = np.random.default_rng(SEED + 1); x = cargar(a.dir); out = Path(a.salida); out.mkdir(parents=True, exist_ok=True)
    res = {f'W{w}': contraste(x, w, a.R, 1, rng) for w in sorted(x.budget.unique())}
    c = res[f'W{W0}']; c['significativo'] = bool(c['p'] < ALPHA and c['ic_alto'] < 0)
    res['confirma'] = bool(c['significativo'] and c['baja_en_todo_L'] and c['baja_en_P3'] and c['infactibles'] == 0)
    res['control'] = control(x, a.control)
    (out / 'validacion.json').write_text(json.dumps(res, indent=1, ensure_ascii=False))
    resumen(x).to_csv(out / 'resumen_val.csv', index=False)
    return res


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('modo', choices=['calibracion', 'validacion']); p.add_argument('dir')
    p.add_argument('rest', nargs='+'); p.add_argument('--R', type=int); p.add_argument('--control')
    a = p.parse_args()
    if a.modo == 'calibracion': a.bks, a.salida = a.rest
    else: a.salida = a.rest[0]
    r = calibracion(a) if a.modo == 'calibracion' else validacion(a)
    print(json.dumps({k: v for k, v in r.items() if k not in ('contrastes', 'con_mejor')}, indent=1, ensure_ascii=False, default=str)[:3000])
