"""Análisis secundarios de la campaña del 28-11-2026 (sensibilidad al presupuesto y etapa 1 con 8 mecanismos).

Uso: python secundarios.py <dir_resultados> <salida>
<dir_resultados> tiene e1/ y e2/ con los paquetes de paquetes/ descomprimidos.
Escribe sensibilidad.csv, etapa1_8metodos.csv y etapa1_curvas.csv.
"""
import sys
from pathlib import Path
import numpy as np, pandas as pd
from scipy.stats import wilcoxon

R, OUT = Path(sys.argv[1]), Path(sys.argv[2])


def leer(n):
    d = 'e1' if n.startswith('etapa1') else 'e2'
    return pd.read_csv(R / d / n / f'{n}_ligero.csv.gz', low_memory=False)


# Sensibilidad: A = 10 y A = 100 contra A = 1 en cada presupuesto (Wilcoxon sin corregir).
fuentes = {'50k intentos': 'etapa2_presup_50k', '250k intentos': 'etapa2_grilla', '1M intentos': 'etapa2_presup_1M',
           '5 s CPU': 'etapa2_cpu', '15 s CPU': 'etapa2_cpu_15s'}
filas = []
for nombre, exp in fuentes.items():
    x = leer(exp); w = x.groupby(['instance', 'A']).fo.mean().unstack()
    for a in [10, 100]:
        d = w[a] - w[1]; nz = d[d.abs() > 1e-6]
        filas.append(dict(presupuesto=nombre, A=a, fo_A1=w[1].mean(), fo_A=w[a].mean(), dif=d.mean(), pct=100 * d.mean() / w[1].mean(),
                          p=wilcoxon(nz).pvalue, mejora=int((d < -1e-6).sum()), empeora=int((d > 1e-6).sum()),
                          cpu_A1=x[x.A == 1].cpu_total.mean(), cpu_A=x[x.A == a].cpu_total.mean(),
                          cert_A1=int((x[x.A == 1].fo <= x[x.A == 1].analytic_lb + 1e-6).sum()),
                          f1_A1=x[x.A == 1].f1.mean(), f1_A=x[x.A == a].f1.mean(), T_A1=x[x.A == 1]['T'].mean(), T_A=x[x.A == a]['T'].mean()))
pd.DataFrame(filas).to_csv(OUT / 'sensibilidad.csv', index=False)

# Etapa 1: una corrida, mejor/peor de k, fallos, cesiones y tiempo por mecanismo.
g = leer('etapa1_8metodos'); D = g[g.method == 'D'].set_index('instance').fo
filas, curvas = [], {}
for m in ['D', 'courses', 'ties', 'both', 'K2', 'K3', 'F2', 'F3']:
    x = g[g.method == m].copy(); ok = x[x.status == 'ok']
    base = dict(metodo=m, corridas=len(x), fallos=int((x.status != 'ok').sum()), fo_1=ok.fo.mean(), fo_mediana=ok.fo.median(), de=ok.fo.std(),
                f1_1=ok.f1.mean(), T_1=ok['T'].mean(), cesiones=ok.transfers.mean(), bloqueo=100 * (ok.blocks > 0).mean(), t=ok.construction_cpu.mean())
    if m == 'D':
        base.update(mejor10=D.mean(), mejor100=D.mean(), peor100=D.mean(), gana_D=np.nan, p1=np.nan); filas.append(base); continue
    x['v'] = np.where(x.status == 'ok', x.fo, np.nan)
    p = x.pivot(index='instance', columns='rep', values='v').sort_index(axis=1)
    c = p.cummin(axis=1).ffill(axis=1); curvas[m] = c.mean()
    d1 = (ok.groupby('instance').fo.mean().reindex(D.index) - D).dropna(); nz = d1[d1.abs() > 1e-9]
    base.update(mejor10=c[10].mean(), mejor100=c[100].mean(), peor100=p.max(axis=1).mean(),
                gana_D=int((c[100].reindex(D.index) < D - 1e-9).sum()), p1=wilcoxon(nz).pvalue)
    filas.append(base)
cols = ['metodo', 'corridas', 'fallos', 'fo_1', 'fo_mediana', 'de', 'mejor10', 'mejor100', 'peor100', 'f1_1', 'T_1', 'gana_D', 'cesiones', 'bloqueo', 't', 'p1']
pd.DataFrame(filas)[cols].to_csv(OUT / 'etapa1_8metodos.csv', index=False)
C = pd.DataFrame(curvas); C.index.name = 'k'; C.to_csv(OUT / 'etapa1_curvas.csv')
print('ok')
