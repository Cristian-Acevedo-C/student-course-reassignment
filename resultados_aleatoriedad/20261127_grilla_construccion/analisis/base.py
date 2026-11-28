import pandas as pd, numpy as np
df = pd.read_csv('grilla_sin_asignaciones.csv.gz')
bks = pd.read_csv('bks_scip.csv').set_index('instancia')
df['bks'] = df['instance'].map(bks['bks']); df['scip_opt'] = df['instance'].map(bks['optimo_probado'])
df['fam'] = 'L' + df.L.astype(str) + '_P' + df.P.astype(str) + '_C' + df.C.astype(str)
df['t'] = df['wall_total']
MET = ['D', 'courses', 'K3', 'F3']
NOM = {'D': 'D (determinista)', 'courses': 'Cursos barajados', 'K3': 'K3 (sorteo entre 3 mejores)', 'F3': 'F3 (ventana de 3 en la fila)'}
ok = df[df.feasible == 1]
D = df[df.method == 'D'].set_index('instance')
