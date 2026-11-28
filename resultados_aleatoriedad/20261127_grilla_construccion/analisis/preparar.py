"""Prepara los insumos de excel.py a partir de grilla_sin_asignaciones.csv.gz y bks_scip.csv.
Uso (desde la carpeta 20261127_grilla_construccion):  python analisis/preparar.py && python analisis/excel.py"""
import json
import pandas as pd
exec(open('analisis/base.py').read())
inst = df.drop_duplicates('instance')[['instance', 'fam', 'L', 'P', 'C', 'lb']].set_index('instance')
inst['bks'] = bks.bks; inst['scip_opt'] = bks.optimo_probado
inst['D_fo'] = D.fo; inst['D_f1'] = D.f1; inst['D_T'] = D['T']; inst['D_ces'] = D.transfers; inst['D_blo'] = D.blocks; inst['D_t'] = D.t
for m in ['courses', 'K3', 'F3']:
    s = df[df.method == m]; o = s[s.feasible == 1]; g = o.groupby('instance')
    inst[m + '_fact'] = s.groupby('instance').feasible.sum()
    inst[m + '_mean'] = g.fo.mean(); inst[m + '_med'] = g.fo.median(); inst[m + '_sd'] = g.fo.std()
    inst[m + '_min'] = g.fo.min(); inst[m + '_max'] = g.fo.max()
    inst[m + '_ces'] = s.groupby('instance').transfers.mean(); inst[m + '_pblo'] = s.groupby('instance').blocks.apply(lambda x: (x > 0).mean())
    inst[m + '_t'] = s.groupby('instance').t.sum()
inst['rep'] = inst.index.str.extract(r'_i_(\d+)$', expand=False).astype(int).values
inst.sort_values(['L', 'P', 'C', 'rep']).to_pickle('inst.pkl')
G = {}
for m in ['D', 'courses', 'K3', 'F3']:
    s = df[df.method == m]; o = s[s.feasible == 1]
    G[m] = dict(corridas=len(s), fallos=int((s.feasible == 0).sum()), fo_media=o.fo.mean(), fo_med=o.fo.median(), fo_sd=o.fo.std(),
                ces=s.transfers.mean(), pblo=(s.blocks > 0).mean(), t=s.t.mean(), tmax=s.t.max(), turns=s.turns.mean(), skips=s.window_skips.mean())
json.dump(G, open('global.json', 'w'), indent=1)
cur = {}
for m in ['courses', 'K3', 'F3']:
    p = df[df.method == m].pivot(index='instance', columns='rep', values='fo'); p = p[sorted(p.columns)]
    cm = p.cummin(axis=1).ffill(axis=1)   # una corrida fallida conserva el mejor valor previo
    cur[m] = cm.mean(axis=0).tolist()
    dd = D.fo.reindex(p.index)
    cur[m + '_conD'] = [pd.concat([dd, cm[k]], axis=1).min(axis=1).mean() for k in cm.columns]
json.dump(cur, open('curvas.json', 'w'))
print('listo: inst.pkl, global.json, curvas.json')
