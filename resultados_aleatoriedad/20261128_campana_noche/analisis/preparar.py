"""Prepara las tablas del Excel de la etapa 2 a partir de los paquetes de la campaña del 28-11-2026.

Uso: python preparar.py <dir_resultados> <bks.csv> <datos.pkl> <dir_salida_de_protocolo_y_secundarios>
"""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd
from scipy.stats import wilcoxon

R = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('/home/claude/noche_res')
BKS = Path(sys.argv[2]) if len(sys.argv) > 2 else Path('/home/claude/scip_ref/bks.csv')
OUT = Path(sys.argv[3]) if len(sys.argv) > 3 else Path('/home/claude/analisis_e2/datos.pkl')
S = Path(sys.argv[4]) if len(sys.argv) > 4 else R / 'salida'
TOL = 1e-6


def leer(n):
    d = 'e1' if n.startswith('etapa1') else 'e2'
    return pd.read_csv(R / d / n / f'{n}_ligero.csv.gz', low_memory=False)


bks = pd.read_csv(BKS).set_index('instancia')
cpu, work = leer('etapa2_cpu'), leer('etapa2_grilla')
vcpu, vwork = leer('val_cpu'), leer('val_grilla')

# ---------- detalle por instancia (calibración) ----------
base = cpu[cpu.A == 1].groupby('instance').agg(L=('L', 'first'), P=('P', 'first'), C=('C', 'first'),
                                                replica=('replica', 'first'), lb=('analytic_lb', 'first'))
base['fam'] = 'L' + base.L.astype(str) + '_P' + base.P.astype(str) + '_C' + base.C.astype(str)
base = base.join(bks[['bks', 'dual_max', 'optimo_probado']])
base['cota'] = np.fmax(base.lb, base.dual_max)
base = base.sort_values(['L', 'P', 'C', 'replica'])
det = base[['fam', 'L', 'P', 'C', 'replica', 'lb', 'cota', 'bks', 'optimo_probado']].copy()
for tag, x, a in [('c1', cpu, 1), ('c10', cpu, 10), ('w1', work, 1), ('w10', work, 10)]:
    s = x[x.A == a].copy()
    s['cert'] = (s.fo <= s.instance.map(base.cota) + TOL).astype(int)
    g = s.groupby('instance').agg(fo=('fo', 'mean'), mn=('fo', 'min'), mx=('fo', 'max'), f1=('f1', 'mean'), T=('T', 'mean'),
                                  cert=('cert', 'sum'), cpu=('cpu_total', 'mean'), cpumax=('cpu_total', 'max'),
                                  ces=('transfers', 'mean'))
    g.columns = [f'{tag}_{c}' for c in g.columns]
    det = det.join(g)

# ---------- por A ----------
def por_a(x, cota):
    x = x.copy(); x['cota'] = x.instance.map(cota) if cota is not None else x.analytic_lb
    x['cert'] = (x.fo <= x.cota + TOL).astype(int)
    filas = []
    for a, s in x.groupby('A'):
        i = s.groupby('instance')
        fo = i.fo.mean()
        f = dict(A=int(a), corridas=len(s), infactibles=int((s.feasible != 1).sum()),
                 fo_media=fo.mean(), fo_mediana=fo.median(), fo_de=fo.std(), de_semillas=i.fo.std().mean(),
                 mejor_semilla=i.fo.min().mean(), peor_semilla=i.fo.max().mean(),
                 f1=s.f1.mean(), T=s['T'].mean(), entrada=s.entry_fo.mean(),
                 cert_corridas=int(s.cert.sum()), cert_inst=int((i.cert.mean() == 1).sum()),
                 ces_constr=(s.transfers / s.starts_attempted).mean(), fallos_constr=int(s.start_failures.sum()),
                 gana_D=float((s.winner == 0).mean()), arranques=s.starts_attempted.mean(),
                 t_constr=s.construction_cpu.mean(), t_mejora=s.improvement_cpu.mean(), t_total=s.cpu_total.mean(),
                 t_max=s.cpu_total.max(), para_cert=float((s.stop == 'certificate').mean()))
        if cota is not None:
            b = bks.bks.reindex(fo.index); po = bks.optimo_probado.reindex(fo.index)
            f.update(gana_scip=int((fo < b - TOL).sum()), empata_scip=int(((fo - b).abs() <= TOL).sum()),
                     pierde_scip=int((fo > b + TOL).sum()), opt_alcanzado=int(((po == 1) & (fo <= b + TOL)).sum()),
                     gap_media=float((100 * (fo - b) / b).mean()), gap_mediana=float((100 * (fo - b) / b).median()))
        filas.append(f)
    return pd.DataFrame(filas)

porA = {'cal_cpu': por_a(cpu, base.cota), 'cal_work': por_a(work, base.cota),
        'val_cpu': por_a(vcpu, None), 'val_work': por_a(vwork, None)}

# ---------- contrastes ----------
con = pd.read_csv(S / 'contrastes_vs_A1.csv')
sel = pd.read_csv(S / 'comparacion_con_mejor_A.csv')
cal = json.load(open(S / 'calibracion.json'))
val = {a: json.load(open(S / f'val_A{a}' / 'validacion.json')) for a in (10, 4)}

# ---------- sensibilidad ----------
sens = pd.read_csv(S / 'sensibilidad.csv')

# ---------- variantes (250k intentos) ----------
otros = leer('etapa2_otros')
v = pd.concat([work, otros]); v.loc[v.A == 1, 'method'] = 'D'
var_fo = v.groupby(['A', 'method']).fo.mean().unstack()
var_f1 = v.groupby(['A', 'method']).f1.mean().unstack()
pruebas = []
for a in [2, 10, 100]:
    wc = work[work.A == a].groupby('instance').fo.mean()
    for m in ['ties', 'both', 'K3']:
        wm = otros[(otros.A == a) & (otros.method == m)].groupby('instance').fo.mean()
        d = (wm - wc).dropna(); nz = d[d.abs() > TOL]
        pruebas.append(dict(A=a, metodo=m, dif=d.mean(), p=wilcoxon(nz).pvalue, gana_cursos=int((d > TOL).sum()),
                            empatan=int((d.abs() <= TOL).sum()), gana_metodo=int((d < -TOL).sum())))
pruebas = pd.DataFrame(pruebas)

# ---------- etapa 1 ----------
e1 = pd.read_csv(S / 'etapa1_8metodos.csv'); curvas = pd.read_csv(S / 'etapa1_curvas.csv', index_col=0)

# ---------- reinicios de la mejora (exploratorio) ----------
a1 = cpu[cpu.A == 1].groupby('instance')
c15 = leer('etapa2_cpu_15s'); c15 = c15[c15.A == 1].groupby('instance')
reinicios = dict(un_banco_5s=a1.fo.mean().mean(), mejor_5_bancos_5s=a1.fo.min().mean(), cpu_5_bancos=a1.cpu_total.sum().mean(),
                 un_banco_15s=c15.fo.mean().mean(), cpu_15s=c15.cpu_total.mean().mean(), mejor_5_bancos_15s=c15.fo.min().mean())

# ---------- ruido del criterio 2 ----------
p1 = cpu[cpu.A == 1].pivot(index='instance', columns='rep', values='fo'); p10 = cpu[cpu.A == 10].pivot(index='instance', columns='rep', values='fo')
D = (p10 - p1).values; rng = np.random.default_rng(7)
nulo = [int(((D * rng.choice([-1, 1], size=D.shape)).mean(axis=1) > 1 + TOL).sum()) for _ in range(2000)]
ruido = dict(observado=int((D.mean(axis=1) > 1 + TOL).sum()), nulo_media=float(np.mean(nulo)),
             nulo_p5=float(np.percentile(nulo, 5)), nulo_p95=float(np.percentile(nulo, 95)))

pd.to_pickle(dict(det=det, porA=porA, con=con, sel=sel, cal=cal, val=val, sens=sens, var_fo=var_fo, var_f1=var_f1,
                  pruebas=pruebas, e1=e1, curvas=curvas, reinicios=reinicios, ruido=ruido), OUT)
print('ok', det.shape, {k: v.shape for k, v in porA.items()}, reinicios, ruido)
