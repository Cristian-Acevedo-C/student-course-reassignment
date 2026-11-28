#!/usr/bin/env python3
"""Análisis pre-especificado de la etapa 2 según docs/PROTOCOLO_ETAPA2.md.

Escrito y registrado en GitHub ANTES de abrir los resultados de la campaña del 28-11-2026
(solo se verificaron conteos, huellas SHA-256 y los dos controles del protocolo).

Uso:
  python protocolo.py calibracion <dir_resultados> <bks.csv> <salida>
  python protocolo.py validacion  <dir_resultados> <bks.csv> <salida> --A <A congelado>

'calibracion' lee solo etapa2_cpu y etapa2_grilla (las 480 instancias del benchmark).
'validacion' lee solo val_cpu y val_grilla, y se corre después de registrar la configuración congelada.

Lecturas fijadas aquí donde el protocolo no es explícito:
 1. Unidad de análisis: la instancia; su valor es el promedio de los 5 bancos.
 2. Wilcoxon de rangos con signo bilateral (scipy, zero_method='wilcox': descarta instancias sin diferencia).
 3. IC al 95 %: bootstrap percentil, 10 000 réplicas, remuestreando con reposición las 10 instancias
    de cada una de las 48 familias (L, P, C); semilla 20261128.
 4. Familia de Holm del criterio 4: los 14 contrastes A en {2,4,6,10,20,50,100} contra A = 1,
    con 5 s de CPU y con 250 000 intentos.
 5. "El IC excluye el 0" se lee como límite superior < 0 (A mejora a A = 1).
 6. Elección de A con 5 s de CPU, donde se define la adopción: mejor A = menor FO media; cada otro A se
    compara con el mejor (Wilcoxon, Holm sobre esas comparaciones); se elige el menor A cuya diferencia
    con el mejor no es significativa y que además cumple los criterios 1 a 3 contra A = 1.
 7. Si A = 10 no cumple los cuatro criterios, no se adopta el multi-arranque: la configuración
    congelada es A = 1 (constructivo determinista + mejora) y la validación repite el contraste A = 10 vs A = 1.
 8. Referencia SCIP: bks.csv (mejor primal de light o baseline en 3600 s, 247 óptimos probados).
    Cota = max(cota analítica, mejor dual de SCIP). "Certificado" = FO igual a esa cota.
 9. Validación: un solo contraste (A congelado vs A = 1, 5 s de CPU), alfa = 0,05 sin corrección,
    más los criterios 1 a 3 y el mismo IC bootstrap. Con 250 000 intentos se reporta como secundario.
"""
import argparse, json, sys
from pathlib import Path
import numpy as np, pandas as pd
from scipy.stats import wilcoxon

ALPHA, B, SEED, TOL = 0.05, 10_000, 20261128, 1e-6


def cargar(d, nombre, bks):
    x = pd.read_csv(Path(d) / nombre / f'{nombre}_ligero.csv.gz', low_memory=False)
    x = x.merge(bks, left_on='instance', right_on='instancia', how='left')
    if x.bks.isna().any() and not nombre.startswith('val'):
        raise ValueError(f'{nombre}: instancias sin BKS')
    x['cota'] = np.fmax(x.analytic_lb, x.dual_max.fillna(-np.inf))
    x['certificado'] = (x.fo <= x.cota + TOL).astype(int)
    x['gap_bks_pct'] = 100 * (x.fo - x.bks) / x.bks
    return x


def por_instancia(x):
    g = x.groupby(['instance', 'L', 'P', 'C', 'A'])
    r = g.agg(fo=('fo', 'mean'), f1=('f1', 'mean'), T=('T', 'mean'), fo_min=('fo', 'min'), fo_max=('fo', 'max'),
              factibles=('feasible', 'sum'), bancos=('feasible', 'size'), certificado=('certificado', 'mean'),
              cpu=('cpu_total', 'mean'), cpu_max=('cpu_total', 'max'), constr=('construction_cpu', 'mean'),
              mejora=('improvement_cpu', 'mean'), arranques=('starts_attempted', 'mean'),
              gana_D=('winner', lambda s: float((s == 0).mean())), bks=('bks', 'first'),
              optimo_probado=('optimo_probado', 'first'), cota=('cota', 'first')).reset_index()
    return r


def bootstrap(dif, fam, rng):
    """IC percentil de la diferencia media, remuestreando dentro de cada familia."""
    grupos = [np.asarray(dif[fam == f]) for f in np.unique(fam)]
    tot = sum(len(v) for v in grupos)
    acc = np.zeros(B)
    for v in grupos:
        idx = rng.integers(0, len(v), size=(B, len(v)))
        acc += v[idx].sum(axis=1)
    return np.percentile(acc / tot, [2.5, 97.5])


def holm(p):
    p = np.asarray(p, float); orden = np.argsort(p); m = len(p); adj = np.empty(m); mx = 0.
    for k, i in enumerate(orden):
        mx = max(mx, (m - k) * p[i]); adj[i] = min(1., mx)
    return adj


def contraste(r, a, base, rng):
    w = r.pivot(index='instance', columns='A', values='fo')
    meta = r.drop_duplicates('instance').set_index('instance')[['L', 'P', 'C']]
    d = (w[a] - w[base]).reindex(meta.index)
    fam = (meta.L.astype(str) + '_' + meta.P.astype(str) + '_' + meta.C.astype(str)).values
    nz = d[np.abs(d) > TOL]
    p = wilcoxon(nz.values).pvalue if len(nz) else 1.0
    lo, hi = bootstrap(d.values, fam, rng)
    porL = r[r.A.isin([a, base])].groupby(['L', 'A']).fo.mean().unstack()
    return dict(A=int(a), base=int(base), n=int(len(d)), n_no_cero=int(len(nz)), media_A=float(w[a].mean()),
                media_base=float(w[base].mean()), dif_media=float(d.mean()), dif_mediana=float(d.median()),
                ic_bajo=float(lo), ic_alto=float(hi), p=float(p), mejora_inst=int((d < -TOL).sum()),
                empata_inst=int((np.abs(d) <= TOL).sum()), empeora_inst=int((d > TOL).sum()),
                empeora_mas_de_1=int((d > 1 + TOL).sum()), peor_dif=float(d.max()),
                baja_en_todo_L=bool((porL[a] < porL[base]).all()),
                porL={int(k): [float(v[base]), float(v[a])] for k, v in porL.iterrows()})


def resumen_A(x, r):
    filas = []
    for a, s in r.groupby('A'):
        xa = x[x.A == a]
        filas.append(dict(A=int(a), fo_media=s.fo.mean(), fo_mediana=s.fo.median(), fo_de=s.fo.std(),
                          f1=s.f1.mean(), T=s['T'].mean(), certificadas=int((s.certificado == 1).sum()),
                          corridas_certificadas=int(xa.certificado.sum()), infactibles=int((xa.feasible != 1).sum()),
                          optimos_SCIP_alcanzados=int(((s.optimo_probado == 1) & (s.fo <= s.bks + TOL)).sum()),
                          gana_SCIP=int((s.fo < s.bks - TOL).sum()), empata_SCIP=int((np.abs(s.fo - s.bks) <= TOL).sum()),
                          pierde_SCIP=int((s.fo > s.bks + TOL).sum()), gap_bks_pct=float((100 * (s.fo - s.bks) / s.bks).mean()),
                          cpu_media=xa.cpu_total.mean(), cpu_max=xa.cpu_total.max(), constr_media=xa.construction_cpu.mean(),
                          mejora_media=xa.improvement_cpu.mean(), arranques_media=xa.starts_attempted.mean(),
                          gana_el_arranque_D=float((xa.winner == 0).mean())))
    return pd.DataFrame(filas)


def calibracion(d, bks, out):
    rng = np.random.default_rng(SEED)
    datos = {'cpu': cargar(d, 'etapa2_cpu', bks), 'work': cargar(d, 'etapa2_grilla', bks)}
    inst = {k: por_instancia(v) for k, v in datos.items()}
    con = []
    for k in ['cpu', 'work']:
        for a in [2, 4, 6, 10, 20, 50, 100]:
            c = contraste(inst[k], a, 1, rng); c['presupuesto'] = k; con.append(c)
    padj = holm([c['p'] for c in con])
    for c, q in zip(con, padj):
        c['p_holm'] = float(q)
        c['criterio4'] = bool(q < ALPHA and c['ic_alto'] < 0)
        c['criterio3'] = int((datos[c['presupuesto']].query('A == @c["A"]').feasible != 1).sum()) == 0
        c['cumple_1a3'] = bool(c['baja_en_todo_L'] and c['empeora_mas_de_1'] == 0 and c['criterio3'])
        c['cumple_todo'] = bool(c['cumple_1a3'] and c['criterio4'])
    prin = next(c for c in con if c['presupuesto'] == 'cpu' and c['A'] == 10)
    adopta = prin['cumple_todo']
    # elección de A con 5 s de CPU
    rc = inst['cpu']; medias = rc.groupby('A').fo.mean(); mejor = int(medias.idxmin())
    sel = []
    for a in sorted(medias.index):
        if a == mejor: continue
        c = contraste(rc, a, mejor, rng); sel.append(c)
    for c, q in zip(sel, holm([c['p'] for c in sel])):
        c['p_holm'] = float(q); c['difiere_del_mejor'] = bool(q < ALPHA)
    cumple = {c['A']: c['cumple_1a3'] for c in con if c['presupuesto'] == 'cpu'}; cumple[1] = False
    no_difiere = {c['A']: not c['difiere_del_mejor'] for c in sel}; no_difiere[mejor] = True
    elegido = 1
    if adopta:
        elegido = min(a for a in medias.index if no_difiere[a] and cumple.get(a, False))
    res = dict(adopta_multiarranque=adopta, contraste_principal=prin, mejor_A_cpu=mejor, A_elegido=int(elegido),
               contrastes_vs_A1=con, comparacion_con_mejor=sel)
    out.mkdir(parents=True, exist_ok=True)
    (out / 'calibracion.json').write_text(json.dumps(res, indent=1, ensure_ascii=False, default=float))
    pd.DataFrame([{k: v for k, v in c.items() if k != 'porL'} for c in con]).to_csv(out / 'contrastes_vs_A1.csv', index=False)
    pd.DataFrame([{k: v for k, v in c.items() if k != 'porL'} for c in sel]).to_csv(out / 'comparacion_con_mejor_A.csv', index=False)
    for k in ['cpu', 'work']:
        resumen_A(datos[k], inst[k]).to_csv(out / f'resumen_por_A_{k}.csv', index=False)
        inst[k].to_csv(out / f'por_instancia_{k}.csv', index=False)
    return res


def validacion(d, bks, out, A):
    rng = np.random.default_rng(SEED + 1)
    res = {}
    for k, nombre in [('cpu', 'val_cpu'), ('work', 'val_grilla')]:
        x = cargar(d, nombre, bks); r = por_instancia(x)
        c = contraste(r, A, 1, rng)
        c['criterio3'] = int((x[x.A == A].feasible != 1).sum()) == 0
        c['cumple_1a3'] = bool(c['baja_en_todo_L'] and c['empeora_mas_de_1'] == 0 and c['criterio3'])
        c['significativo'] = bool(c['p'] < ALPHA and c['ic_alto'] < 0)
        res[k] = c
        resumen_A(x, r).to_csv(out / f'val_resumen_por_A_{k}.csv', index=False)
        r.to_csv(out / f'val_por_instancia_{k}.csv', index=False)
    res['confirma'] = bool(res['cpu']['cumple_1a3'] and res['cpu']['significativo'])
    (out / 'validacion.json').write_text(json.dumps(res, indent=1, ensure_ascii=False, default=float))
    return res


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('modo', choices=['calibracion', 'validacion']); ap.add_argument('dir'); ap.add_argument('bks')
    ap.add_argument('salida'); ap.add_argument('--A', type=int)
    a = ap.parse_args(); bks = pd.read_csv(a.bks); out = Path(a.salida); out.mkdir(parents=True, exist_ok=True)
    r = calibracion(a.dir, bks, out) if a.modo == 'calibracion' else validacion(a.dir, bks, out, a.A)
    print(json.dumps(r if a.modo == 'validacion' else {k: v for k, v in r.items() if k in
          ('adopta_multiarranque', 'mejor_A_cpu', 'A_elegido', 'contraste_principal')}, indent=1, ensure_ascii=False, default=float))
