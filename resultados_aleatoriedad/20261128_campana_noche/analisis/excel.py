"""Arma Resultados_etapa2_heuristica_completa.xlsx a partir de datos.pkl (preparar.py).

Uso: python excel.py <datos.pkl> <salida.xlsx>
"""
import sys
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter as CL
from openpyxl.chart import LineChart, Reference, Series

D = pd.read_pickle(sys.argv[1] if len(sys.argv) > 1 else '/home/claude/analisis_e2/datos.pkl')
SAL = sys.argv[2] if len(sys.argv) > 2 else '/home/claude/analisis_e2/Resultados_etapa2_heuristica_completa.xlsx'
AR = 'Arial'
fH = Font(name=AR, bold=True, color='FFFFFF'); fB = Font(name=AR, bold=True); fN = Font(name=AR); fI = Font(name=AR, color='0000FF')
fT = Font(name=AR, bold=True, size=14); fS = Font(name=AR, italic=True, color='555555', size=9); fSec = Font(name=AR, bold=True, size=12)
fillH = PatternFill('solid', fgColor='1F3864'); fillF = PatternFill('solid', fgColor='375623'); fillOK = PatternFill('solid', fgColor='E2EFDA')
fillNO = PatternFill('solid', fgColor='FCE4D6'); fillDec = PatternFill('solid', fgColor='FFF2CC')
thin = Side(style='thin', color='BFBFBF'); box = Border(bottom=thin)
FP = '[<0.0001]"< 0.0001";0.0000'


def n(x, d=2, signo=False):
    t = f'{x:+.{d}f}' if signo else f'{x:.{d}f}'
    return t.replace('-', '−').replace('.', ',')
wb = Workbook()


def head(ws, r, c0, cols, fill=fillH, h=None):
    for j, t in enumerate(cols, c0):
        c = ws.cell(r, j, t); c.font = fH; c.fill = fill; c.alignment = Alignment(wrap_text=True, vertical='center', horizontal='center')
    if h: ws.row_dimensions[r].height = h


def put(ws, r, c, v, fmt=None, blue=False, bold=False, center=True):
    if hasattr(v, 'item'): v = v.item()
    c_ = ws.cell(r, c, v); c_.font = fB if bold else (fI if blue else fN)
    if fmt: c_.number_format = fmt
    if center: c_.alignment = Alignment(horizontal='center')
    return c_


def sino(ws, r, c, ok):
    x = put(ws, r, c, 'Sí' if ok else 'No', blue=True); x.fill = fillOK if ok else fillNO


def widths(ws, w, first=None):
    for j in range(1, ws.max_column + 1): ws.column_dimensions[CL(j)].width = w
    if first: ws.column_dimensions['A'].width = first


# =============== Detalle por instancia ===============
det = D['det'].reset_index().rename(columns={'index': 'instance'})
ws = wb.active; ws.title = 'Detalle por instancia'
cols = [('instance', 'Instancia'), ('fam', 'Familia'), ('L', 'L'), ('P', 'P'), ('C', 'C'), ('replica', 'Réplica'),
        ('lb', 'Cota analítica'), ('cota', 'Cota (máx. analítica, dual SCIP)'), ('bks', 'BKS SCIP 1 h'), ('optimo_probado', 'SCIP óptimo probado')]
cfg = [('c1', '5 s, A = 1'), ('c10', '5 s, A = 10'), ('w1', '250k, A = 1'), ('w10', '250k, A = 10')]
for t, nm in cfg:
    cols += [(f'{t}_fo', f'{nm}: FO media (5 semillas)'), (f'{t}_mn', f'{nm}: FO mejor'), (f'{t}_mx', f'{nm}: FO peor'),
             (f'{t}_f1', f'{nm}: f1'), (f'{t}_T', f'{nm}: T'), (f'{t}_cert', f'{nm}: semillas certificadas (de 5)'),
             (f'{t}_cpu', f'{nm}: tiempo medio (s)'), (f'{t}_cpumax', f'{nm}: tiempo máx. (s)')]
C = {}
head(ws, 1, 1, [h for _, h in cols], h=58)
for j, (k, _) in enumerate(cols, 1): C[k] = CL(j)
N = len(det); R0, R1 = 2, N + 1
for i, row in enumerate(det.itertuples(index=False), R0):
    d = row._asdict()
    for j, (k, _) in enumerate(cols, 1):
        v = d[k]; c = ws.cell(i, j, v.item() if hasattr(v, 'item') else v); c.font = fN
        if k.endswith(('_fo', '_mn', '_mx', '_f1', '_T')) or k in ('lb', 'cota', 'bks'): c.number_format = '0.00'
        if k.endswith(('_cpu', '_cpumax')): c.number_format = '0.000'
nx = len(cols) + 1
fcols = [('g_c1', 'Gap a BKS, 5 s, A = 1', lambda i: f'=({C["c1_fo"]}{i}-{C["bks"]}{i})/ABS({C["bks"]}{i})', '0.0%'),
         ('g_c10', 'Gap a BKS, 5 s, A = 10', lambda i: f'=({C["c10_fo"]}{i}-{C["bks"]}{i})/ABS({C["bks"]}{i})', '0.0%'),
         ('d_c', '5 s: A = 10 − A = 1', lambda i: f'={C["c10_fo"]}{i}-{C["c1_fo"]}{i}', '0.00;-0.00;0'),
         ('d_w', '250k: A = 10 − A = 1', lambda i: f'={C["w10_fo"]}{i}-{C["w1_fo"]}{i}', '0.00;-0.00;0'),
         ('opt_c1', '5 s, A = 1: certifica en las 5 semillas', lambda i: f'=IF({C["c1_cert"]}{i}=5,1,0)', '0')]
for j, (k, h, f, fmt) in enumerate(fcols, nx):
    C[k] = CL(j); c = ws.cell(1, j, h); c.font = fH; c.fill = fillF; c.alignment = Alignment(wrap_text=True, vertical='center', horizontal='center')
    for i in range(R0, R1 + 1):
        c = ws.cell(i, j, f(i)); c.font = fN; c.number_format = fmt
widths(ws, 11, 20); ws.column_dimensions['B'].width = 12
ws.freeze_panes = 'C2'; ws.auto_filter.ref = f'A1:{CL(ws.max_column)}{R1}'
DT = "'Detalle por instancia'!"
rg = lambda k: f'{DT}${C[k]}${R0}:${C[k]}${R1}'

# =============== Resumen ===============
rs = wb.create_sheet('Resumen', 0)
rs['A1'] = 'Heurística completa: ¿conviene barajar los cursos antes de la mejora?'; rs['A1'].font = fT
rs['A2'] = ('Campaña del 28-11-2026 en Leftraru (NLHPC), commit f42429b; todas las tareas en el mismo modelo de CPU (AMD EPYC 9754). '
            'Calibración: 480 instancias del benchmark. Validación: 480 instancias nuevas del mismo generador (réplicas 10 a 19). '
            '5 semillas por instancia. Protocolo y análisis fijados antes de ver resultados (docs/PROTOCOLO_ETAPA2.md).'); rs['A2'].font = fS
rs['A4'] = 'Decisión'; rs['A4'].font = fSec
rs['A5'] = ('No se adopta el multi-arranque de construcción. Heurística final: constructivo determinista + mejora por intercambios (A = 1). '
            'Con el mismo tiempo de CPU, barajar los cursos no cambia la FO final; con el mismo número de intentos de mejora gana alrededor de 1 %, '
            'pero esa ventaja viene de gastar más tiempo en construir.')
rs['A5'].font = fB; rs['A5'].fill = fillDec; rs['A5'].alignment = Alignment(wrap_text=True, vertical='top'); rs.merge_cells('A5:Q5'); rs.row_dimensions[5].height = 34
rs['A7'] = 'Contraste del protocolo: A = 10 (D + 9 construcciones con cursos barajados) contra A = 1 (solo D), ambos con la misma mejora'; rs['A7'].font = fSec
hd = ['Conjunto', 'Presupuesto', 'FO A = 1', 'FO A = 10', 'Diferencia media', 'IC 95 % bajo', 'IC 95 % alto', 'p (Wilcoxon)', 'p Holm',
      'Instancias que mejoran', 'Empatan', 'Empeoran', 'Empeoran más de 1', '1. Baja en los 4 valores de L', '2. Ninguna empeora más de 1',
      '3. Cero infactibles', '4. Significativo y IC < 0']
head(rs, 8, 1, hd, h=58)
con = D['con']; v10 = D['val'][10]
filas = []
for k, nm in [('cpu', '5 s de CPU (principal)'), ('work', '250.000 intentos')]:
    c = con[(con.presupuesto == k) & (con.A == 10)].iloc[0]
    filas.append(('Calibración (480)', nm, c.media_base, c.media_A, c.ic_bajo, c.ic_alto, c.p, c.p_holm, c.mejora_inst, c.empata_inst, c.empeora_inst,
                  c.empeora_mas_de_1, c.baja_en_todo_L, c.empeora_mas_de_1 == 0, c.criterio3, c.criterio4))
for k, nm in [('cpu', '5 s de CPU (principal)'), ('work', '250.000 intentos')]:
    c = v10[k]
    filas.append(('Validación (480 nuevas)', nm, c['media_base'], c['media_A'], c['ic_bajo'], c['ic_alto'], c['p'], None, c['mejora_inst'], c['empata_inst'],
                  c['empeora_inst'], c['empeora_mas_de_1'], c['baja_en_todo_L'], c['empeora_mas_de_1'] == 0, c['criterio3'], c['significativo']))
for i, f in enumerate(filas, 9):
    put(rs, i, 1, f[0], bold=True, center=False); put(rs, i, 2, f[1], center=False)
    put(rs, i, 3, f[2], '0.000', True); put(rs, i, 4, f[3], '0.000', True); put(rs, i, 5, f'=D{i}-C{i}', '0.000;-0.000;0')
    put(rs, i, 6, f[4], '0.000;-0.000;0', True); put(rs, i, 7, f[5], '0.000;-0.000;0', True); put(rs, i, 8, f[6], FP, True)
    put(rs, i, 9, f[7] if f[7] is not None else '—', FP, True)
    for j, v in zip(range(10, 14), f[8:12]): put(rs, i, j, int(v), '0', True)
    for j, v in zip(range(14, 18), f[12:16]): sino(rs, i, j, bool(v))
    for j in range(1, 18): rs.cell(i, j).border = box
rs['A13'] = ('p Holm: corrección sobre los 14 contrastes A ∈ {2, 4, 6, 10, 20, 50, 100} contra A = 1 en los dos presupuestos. En validación hay un solo contraste pre-especificado y no se corrige. '
             'En azul: calculado sobre los CSV de la campaña (no caben en este libro). En negro: fórmulas.'); rs['A13'].font = fS
rs['A15'] = 'Hallazgos'; rs['A15'].font = fSec
pa = D['porA']; c1 = pa['cal_cpu'].set_index('A'); w1 = pa['cal_work'].set_index('A'); sens = D['sens']; e1 = D['e1'].set_index('metodo')
ru = D['ruido']; rei = D['reinicios']; pr = D['pruebas']
k3 = pr[(pr.A == 10) & (pr.metodo == 'K3')].iloc[0]
hall = [
 f'1. Decisión. Con 5 s de CPU, A = 10 contra A = 1: {n(c1.fo_media[10]-c1.fo_media[1], 3, True)} de FO (p = {n(con[(con.presupuesto=="cpu")&(con.A==10)].p.iloc[0], 2)}) en calibración y {n(v10["cpu"]["dif_media"], 3, True)} (p = {n(v10["cpu"]["p"], 2)}) en las 480 instancias nuevas. No se cumple el criterio de adopción.',
 f'2. La mejora borra la ventaja del arranque. FO al entrar a la mejora: {n(c1.entrada[1], 2)} con A = 1 y {n(c1.entrada[10], 2)} con A = 10; FO final: {n(c1.fo_media[1], 2)} y {n(c1.fo_media[10], 2)}. La mejora hace casi todo el trabajo (baja la FO cerca de 70 %).',
 f'3. A tiempo igual, construir más le quita tiempo a la mejora: la FO sube a {n(c1.fo_media[20], 2)} con A = 20, {n(c1.fo_media[50], 2)} con A = 50 y {n(c1.fo_media[100], 2)} con A = 100. Lo mejor es A = 2 a 6 ({n(c1.fo_media[4], 2)} con A = 4), pero esa ganancia chica no se repite en validación (A = 4: {n(D["val"][4]["cpu"]["dif_media"], 3, True)}, p = {n(D["val"][4]["cpu"]["p"], 2)}).',
 f'4. Con intentos de mejora iguales (sin descontar el tiempo de construir) hay una ganancia chica y consistente: {n(w1.fo_media[10]-w1.fo_media[1], 3, True)} con A = 10 ({n(100*(w1.fo_media[10]/w1.fo_media[1]-1), 1)} %) y {n(w1.fo_media[100]-w1.fo_media[1], 3, True)} con A = 100 ({n(100*(w1.fo_media[100]/w1.fo_media[1]-1), 1)} %). Se repite en validación ({n(v10["work"]["dif_media"], 3, True)}, p = {n(v10["work"]["p"], 3)}). A = 100 cuesta {n(w1.t_constr[100], 1)} s extra de construcción.',
 f'5. La ganancia se achica cuando la mejora tiene más presupuesto: con A = 10 es {n(sens.query("A==10").pct.iloc[0], 1)} % con 50.000 intentos, {n(sens.query("A==10").pct.iloc[1], 1)} % con 250.000 y {n(sens.query("A==10").pct.iloc[2], 1)} % con 1.000.000.',
 f'6. Lo que sobrevive está en f1 (estudiantes sin compañero preferido), no en T: con 250.000 intentos, f1 baja de {n(w1.f1[1], 2)} a {n(w1.f1[100], 2)} (A = 100) y T queda igual ({n(w1["T"][1], 2)} y {n(w1["T"][100], 2)}). En la construcción era al revés: el 86 % de la ganancia estaba en T, que es justo lo que arregla la mejora.',
 f'7. Mecanismo de azar. En la construcción, la ganancia viene del orden de los cursos (mejor de 100: cursos {n(e1.mejor100["courses"], 2)}, solo desempates {n(e1.mejor100["ties"], 2)}, ambos {n(e1.mejor100["both"], 2)}, K3 {n(e1.mejor100["K3"], 2)}). Tras la mejora, desempates y ambos quedan iguales a cursos, y K3 queda peor (+{n(k3.dif, 2)} con A = 10, p < 0,001).',
 f'8. Lo que sí mueve la FO es el presupuesto de la mejora: con A = 1, {n(sens.query("A==10").fo_A1.iloc[0], 2)} con 50.000 intentos, {n(sens.query("A==10").fo_A1.iloc[1], 2)} con 250.000 y {n(sens.query("A==10").fo_A1.iloc[2], 2)} con 1.000.000; {n(c1.fo_media[1], 2)} con 5 s y {n(sens.query("A==10").fo_A1.iloc[4], 2)} con 15 s. Exploratorio: quedarse con la mejor de 5 semillas de mejora da {n(rei["mejor_5_bancos_5s"], 2)} (no está medido a igual tiempo).',
 f'9. Heurística final (A = 1, 5 s, promedio de 5 semillas) contra SCIP en 1 h: mejor en {int(c1.gana_scip[1])} instancias, igual en {int(c1.empata_scip[1])} y peor en {int(c1.pierde_scip[1])}; alcanza el óptimo probado en {int(c1.opt_alcanzado[1])} de 247 y certifica optimalidad (FO = cota) en las 5 semillas en {int(c1.cert_inst[1])} de 480. Tiempo medio {n(c1.t_total[1], 1)} s, máximo {n(c1.t_max[1], 1)} s; 0 infactibles en 2.400 corridas.',
 f'10. El criterio 2 ("ninguna instancia empeora más de 1") no discrimina con 5 semillas: solo por la semilla de la mejora se esperan unas {n(ru["nulo_media"], 0)} instancias así (entre {n(ru["nulo_p5"], 0)} y {n(ru["nulo_p95"], 0)}); se observaron {ru["observado"]}. La decisión se apoya en los criterios 1 y 4.']
for k, t in enumerate(hall, 16):
    c = rs.cell(k, 1, t); c.font = fN; c.alignment = Alignment(wrap_text=True, vertical='top'); rs.merge_cells(start_row=k, start_column=1, end_row=k, end_column=17)
    rs.row_dimensions[k].height = 30
rs.column_dimensions['A'].width = 25; rs.column_dimensions['B'].width = 21
for j in range(3, 18): rs.column_dimensions[CL(j)].width = 11.5

# =============== Protocolo ===============
pt = wb.create_sheet('Protocolo')
pt['A1'] = 'Contrastes pre-especificados (docs/PROTOCOLO_ETAPA2.md; script protocolo.py, commit 6a9f133)'; pt['A1'].font = fSec
pt['A2'] = ('Unidad: instancia (promedio de 5 semillas). Wilcoxon de rangos con signo bilateral; IC 95 % bootstrap remuestreando dentro de las 48 familias (10.000 réplicas); '
            'Holm sobre los 14 contrastes. Adopción con 5 s de CPU: 1) baja la FO en los 4 valores de L; 2) ninguna instancia empeora más de 1; 3) cero infactibles; 4) significativo tras Holm e IC < 0.'); pt['A2'].font = fS
pt['A4'] = 'Calibración: cada A contra A = 1'; pt['A4'].font = fB
hd = ['Presupuesto', 'A', 'FO A = 1', 'FO A', 'Diferencia media', 'Diferencia mediana', 'IC 95 % bajo', 'IC 95 % alto', 'p', 'p Holm', 'Mejoran', 'Empatan', 'Empeoran',
      'Empeoran más de 1', 'Peor diferencia', '1. Baja en los 4 L', '2. Ninguna > 1', '3. Cero infactibles', '4. Signif. e IC < 0', 'Cumple todo']
head(pt, 5, 1, hd, h=45)
for i, c in enumerate(con.itertuples(index=False), 6):
    put(pt, i, 1, '5 s de CPU' if c.presupuesto == 'cpu' else '250.000 intentos', center=False); put(pt, i, 2, int(c.A), '0')
    for j, v, f in [(3, c.media_base, '0.000'), (4, c.media_A, '0.000'), (6, c.dif_mediana, '0.000;-0.000;0'), (7, c.ic_bajo, '0.000;-0.000;0'), (8, c.ic_alto, '0.000;-0.000;0'),
                    (9, c.p, FP), (10, c.p_holm, FP), (11, c.mejora_inst, '0'), (12, c.empata_inst, '0'), (13, c.empeora_inst, '0'), (14, c.empeora_mas_de_1, '0'), (15, c.peor_dif, '0.00')]:
        put(pt, i, j, v, f, True)
    put(pt, i, 5, f'=D{i}-C{i}', '0.000;-0.000;0')
    for j, v in [(16, c.baja_en_todo_L), (17, c.empeora_mas_de_1 == 0), (18, c.criterio3), (19, c.criterio4), (20, c.cumple_todo)]: sino(pt, i, j, bool(v))
r = 6 + len(con) + 1
pt.cell(r, 1, f'Elección de A con 5 s de CPU: cada A contra el mejor (A = {D["cal"]["mejor_A_cpu"]}); Holm sobre estas comparaciones').font = fB
head(pt, r + 1, 1, ['A', 'Contra', 'FO A', 'FO mejor A', 'Diferencia media', 'IC 95 % bajo', 'IC 95 % alto', 'p', 'p Holm', 'Difiere del mejor'], h=32)
for i, c in enumerate(D['sel'].itertuples(index=False), r + 2):
    put(pt, i, 1, int(c.A), '0'); put(pt, i, 2, int(c.base), '0')
    for j, v, f in [(3, c.media_A, '0.000'), (4, c.media_base, '0.000'), (6, c.ic_bajo, '0.000;-0.000;0'), (7, c.ic_alto, '0.000;-0.000;0'), (8, c.p, FP), (9, c.p_holm, FP)]:
        put(pt, i, j, v, f, True)
    put(pt, i, 5, f'=C{i}-D{i}', '0.000;-0.000;0'); put(pt, i, 10, 'Sí' if c.difiere_del_mejor else 'No', blue=True)
r = r + 2 + len(D['sel']) + 1
pt.cell(r, 1, 'Como A = 10 no cumple los cuatro criterios, la regla 7 del script congela A = 1 y la validación repite el contraste A = 10 contra A = 1. A = 4 se agregó como contraste secundario antes de abrir la validación (commit ec5bb72).').font = fS
r += 2
pt.cell(r, 1, 'Validación fuera de muestra (480 instancias nuevas, réplicas 10 a 19)').font = fB
head(pt, r + 1, 1, ['Presupuesto', 'A', 'FO A = 1', 'FO A', 'Diferencia media', 'Diferencia mediana', 'IC 95 % bajo', 'IC 95 % alto', 'p', 'Mejoran', 'Empatan', 'Empeoran',
                    'Empeoran más de 1', '1. Baja en los 4 L', '3. Cero infactibles', 'Significativo e IC < 0'], h=45)
i = r + 2
for a in (10, 4):
    for k in ('cpu', 'work'):
        c = D['val'][a][k]
        put(pt, i, 1, '5 s de CPU' if k == 'cpu' else '250.000 intentos', center=False); put(pt, i, 2, a, '0')
        for j, v, f in [(3, c['media_base'], '0.000'), (4, c['media_A'], '0.000'), (6, c['dif_mediana'], '0.000;-0.000;0'), (7, c['ic_bajo'], '0.000;-0.000;0'), (8, c['ic_alto'], '0.000;-0.000;0'),
                        (9, c['p'], FP), (10, c['mejora_inst'], '0'), (11, c['empata_inst'], '0'), (12, c['empeora_inst'], '0'), (13, c['empeora_mas_de_1'], '0')]:
            put(pt, i, j, v, f, True)
        put(pt, i, 5, f'=D{i}-C{i}', '0.000;-0.000;0')
        sino(pt, i, 14, c['baja_en_todo_L']); sino(pt, i, 15, c['criterio3']); sino(pt, i, 16, c['significativo'])
        i += 1
pt.cell(i + 1, 1, f'Ruido del criterio 2 (A = 10 contra A = 1, 5 s): solo por la semilla de la mejora se esperan {ru["nulo_media"]:.1f} instancias que empeoran más de 1 (percentiles 5 y 95: {ru["nulo_p5"]:.0f} y {ru["nulo_p95"]:.0f}; 2.000 inversiones de signo por semilla). Observadas: {ru["observado"]}.').font = fS
widths(pt, 11, 17)

# =============== Por A ===============
pa_ = wb.create_sheet('Por A')
pa_['A1'] = 'Heurística completa por número de arranques A (A = 1 es solo D; A > 1 es D + (A − 1) construcciones con cursos barajados; una mejora sobre la mejor)'; pa_['A1'].font = fSec
pa_['A2'] = 'FO por instancia = promedio de 5 semillas. "Certificadas" = FO igual a la cota (máx. de la analítica y el dual de SCIP) en las 5 semillas. Tiempo = CPU por corrida, construcción incluida.'; pa_['A2'].font = fS
cols = [('fo_media', 'FO media', '0.000'), ('fo_mediana', 'FO mediana', '0.000'), ('fo_de', 'FO desv. (entre instancias)', '0.000'), ('de_semillas', 'Desv. entre semillas', '0.000'),
        ('mejor_semilla', 'Media de la mejor semilla', '0.000'), ('peor_semilla', 'Media de la peor semilla', '0.000'), ('entrada', 'FO al entrar a la mejora', '0.00'),
        ('f1', 'f1 (sin compañero)', '0.000'), ('T', 'T (dispersión)', '0.000'), ('cert_inst', 'Instancias certificadas', '0'), ('cert_corridas', 'Corridas certificadas (de 2.400)', '#,##0'),
        ('infactibles', 'Infactibles', '0'), ('ces_constr', 'Cesiones por construcción', '0.00'), ('fallos_constr', 'Construcciones fallidas', '#,##0'), ('gana_D', 'Gana el arranque D', '0%'),
        ('t_constr', 'Construcción (s)', '0.000'), ('t_mejora', 'Mejora (s)', '0.000'), ('t_total', 'Tiempo medio (s)', '0.000'), ('t_max', 'Tiempo máx. (s)', '0.00'),
        ('gana_scip', 'Mejor que SCIP', '0'), ('empata_scip', 'Igual a SCIP', '0'), ('pierde_scip', 'Peor que SCIP', '0'), ('opt_alcanzado', 'Óptimos probados alcanzados (de 247)', '0'),
        ('gap_media', 'Gap medio a BKS (%)', '0.0')]
r = 4
pos = {}
for key, tit in [('cal_cpu', 'Calibración, 5 s de CPU'), ('cal_work', 'Calibración, 250.000 intentos'), ('val_cpu', 'Validación, 5 s de CPU'), ('val_work', 'Validación, 250.000 intentos')]:
    t = pa[key]; pa_.cell(r, 1, tit).font = fB
    cc = [c for c in cols if c[0] in t.columns]
    head(pa_, r + 1, 1, ['A'] + [h for _, h, _ in cc], h=45)
    pos[key] = r + 2
    for i, row in enumerate(t.itertuples(index=False), r + 2):
        d = row._asdict(); put(pa_, i, 1, int(d['A']), '0', bold=True)
        for j, (k, _, f) in enumerate(cc, 2): put(pa_, i, j, d[k], f, True)
    r += len(t) + 4
pa_.cell(r - 1, 1, 'En validación no hay corridas de SCIP: la certificación usa solo la cota analítica.').font = fS
ch = LineChart(); ch.title = 'FO media final según A (calibración)'; ch.y_axis.title = 'FO media'; ch.x_axis.title = 'A (arranques)'
for key, nm in [('cal_cpu', '5 s de CPU'), ('cal_work', '250.000 intentos')]:
    p0 = pos[key]; ref = Reference(pa_, min_col=2, min_row=p0, max_row=p0 + 7)
    s = Series(ref, title=nm); ch.series.append(s)
ch.set_categories(Reference(pa_, min_col=1, min_row=pos['cal_cpu'], max_row=pos['cal_cpu'] + 7))
ch.height = 9; ch.width = 18; ch.roundedCorners = False; ch.legend.overlay = False; ch.title.overlay = False
ch.x_axis.delete = False; ch.y_axis.delete = False; ch.y_axis.scaling.min = 7; ch.y_axis.scaling.max = 15
pa_.add_chart(ch, f'B{r + 1}')
widths(pa_, 10.5, 9)

# =============== Tablas por familia (formato del profesor) ===============
fams = list(dict.fromkeys(det['fam']))
FR = f'{DT}${C["fam"]}${R0}:${C["fam"]}${R1}'


def fam_sheet(title, cap, tkey, gkey, note):
    s = wb.create_sheet(title)
    s['A1'] = cap; s['A1'].font = fSec
    s.merge_cells('C3:E3'); s.merge_cells('F3:H3'); s['C3'] = 'Time (s)'; s['F3'] = 'Gap to BKS (%)'
    for c in ('C3', 'F3'): s[c].font = fB; s[c].alignment = Alignment(horizontal='center')
    head(s, 4, 1, ['Instance family', 'Instances', 'Mean', 'Min.', 'Max.', 'Mean', 'Min.', 'Max.'])
    for i, fm in enumerate(fams, 5):
        s.cell(i, 1, fm).font = fN
        s.cell(i, 2, f'=COUNTIF({FR},A{i})')
        s.cell(i, 3, f'=AVERAGEIFS({rg(tkey)},{FR},A{i})'); s.cell(i, 4, f'=_xlfn.MINIFS({rg(tkey)},{FR},A{i})'); s.cell(i, 5, f'=_xlfn.MAXIFS({rg(tkey)},{FR},A{i})')
        s.cell(i, 6, f'=AVERAGEIFS({rg(gkey)},{FR},A{i})'); s.cell(i, 7, f'=_xlfn.MINIFS({rg(gkey)},{FR},A{i})'); s.cell(i, 8, f'=_xlfn.MAXIFS({rg(gkey)},{FR},A{i})')
        for j in range(2, 9):
            c = s.cell(i, j); c.font = fN; c.number_format = '0' if j == 2 else ('0.000' if j < 6 else '0.00%')
        if (i - 5) % 4 == 3:
            for j in range(1, 9): s.cell(i, j).border = box
    e = 5 + len(fams)
    s.cell(e, 1, 'All').font = fB; s.cell(e, 2, f'=SUM(B5:B{e-1})')
    s.cell(e, 3, f'=AVERAGE({rg(tkey)})'); s.cell(e, 4, f'=MIN({rg(tkey)})'); s.cell(e, 5, f'=MAX({rg(tkey)})')
    s.cell(e, 6, f'=AVERAGE({rg(gkey)})'); s.cell(e, 7, f'=MIN({rg(gkey)})'); s.cell(e, 8, f'=MAX({rg(gkey)})')
    for j in range(2, 9):
        c = s.cell(e, j); c.font = fB; c.number_format = '0' if j == 2 else ('0.000' if j < 6 else '0.00%')
    s.cell(e + 2, 1, 'Notas.').font = Font(name=AR, bold=True, italic=True, size=9)
    s.cell(e + 3, 1, note).font = fS
    s.cell(e + 4, 1, 'Gap = (z_H − z_BKS) / |z_BKS|, con z_H = FO media de las 5 semillas y z_BKS = mejor valor de SCIP (light o baseline, 3600 s). Gaps negativos = la heurística mejora el BKS. Mismo cálculo que la tabla de la Sección 4.5.').font = fS
    s.cell(e + 5, 1, 'La tabla actual de la Sección 4.5 viene de la versión de octubre (forzado + reparación, tiempo máx. 410,6 s). Esta es la versión vigente del motor (commit f42429b).').font = fS
    s.column_dimensions['A'].width = 16
    for j in range(2, 9): s.column_dimensions[CL(j)].width = 11
    s.freeze_panes = 'A5'


fam_sheet('Familias heurística final', 'Heurística final (constructivo determinista + mejora, 5 s de CPU) por familia', 'c1_cpu', 'g_c1',
          'Tiempo = CPU medio por corrida en la instancia (5 semillas), construcción incluida; la mejora se detiene antes si alcanza la cota.')
fam_sheet('Familias A = 10', 'A = 10 (D + 9 construcciones con cursos barajados) + mejora, 5 s de CPU, por familia', 'c10_cpu', 'g_c10',
          'Mismo presupuesto total de 5 s de CPU que la heurística final, construcción incluida.')

# =============== Comparación por familia ===============
cf = wb.create_sheet('Comparación por familia')
cf['A1'] = 'FO media por familia: A = 1 contra A = 10, en los dos presupuestos'; cf['A1'].font = fSec
hd = ['Familia', 'BKS SCIP', 'Cota', '5 s: A = 1', '5 s: A = 10', '5 s: diferencia', '250k: A = 1', '250k: A = 10', '250k: diferencia', 'A = 1, 5 s: certificadas', 'A = 1, 5 s: gap medio']
head(cf, 3, 1, hd, h=32)
for i, fm in enumerate(fams + ['Todas'], 4):
    cf.cell(i, 1, fm).font = fB if fm == 'Todas' else fN
    for j, k in enumerate(['bks', 'cota', 'c1_fo', 'c10_fo'], 2):
        cf.cell(i, j, f'=AVERAGEIFS({rg(k)},{FR},$A{i})' if fm != 'Todas' else f'=AVERAGE({rg(k)})').number_format = '0.00'
    cf.cell(i, 6, f'=E{i}-D{i}').number_format = '0.00;-0.00;0'
    for j, k in [(7, 'w1_fo'), (8, 'w10_fo')]:
        cf.cell(i, j, f'=AVERAGEIFS({rg(k)},{FR},$A{i})' if fm != 'Todas' else f'=AVERAGE({rg(k)})').number_format = '0.00'
    cf.cell(i, 9, f'=H{i}-G{i}').number_format = '0.00;-0.00;0'
    cf.cell(i, 10, f'=SUMIFS({rg("opt_c1")},{FR},$A{i})' if fm != 'Todas' else f'=SUM({rg("opt_c1")})').number_format = '0'
    cf.cell(i, 11, f'=AVERAGEIFS({rg("g_c1")},{FR},$A{i})' if fm != 'Todas' else f'=AVERAGE({rg("g_c1")})').number_format = '0.0%'
    for j in range(2, 12): cf.cell(i, j).font = fB if fm == 'Todas' else fN
widths(cf, 12, 14); cf.freeze_panes = 'B4'

# =============== Por L, P y C ===============
lp = wb.create_sheet('Por L, P y C')
lp['A1'] = 'Heurística completa por factor, 5 s de CPU (promedio de 5 semillas)'; lp['A1'].font = fSec
r = 3
for fac in ['L', 'P', 'C']:
    vals = sorted(det[fac].unique())
    head(lp, r, 1, [fac, 'Instancias', 'FO A = 1', 'FO A = 10', 'Diferencia', 'f1 A = 1', 'f1 A = 10', 'T A = 1', 'T A = 10', 'FO A = 1 (250k)', 'FO A = 10 (250k)', 'Diferencia (250k)', 'Certificadas A = 1'], h=32)
    for v in vals:
        r += 1; lp.cell(r, 1, int(v)).font = fB; fc = rg(fac)
        lp.cell(r, 2, f'=COUNTIF({fc},A{r})')
        for j, k in [(3, 'c1_fo'), (4, 'c10_fo'), (6, 'c1_f1'), (7, 'c10_f1'), (8, 'c1_T'), (9, 'c10_T'), (10, 'w1_fo'), (11, 'w10_fo')]:
            lp.cell(r, j, f'=AVERAGEIFS({rg(k)},{fc},$A{r})').number_format = '0.000'
        lp.cell(r, 5, f'=D{r}-C{r}').number_format = '0.000;-0.000;0'; lp.cell(r, 12, f'=K{r}-J{r}').number_format = '0.000;-0.000;0'
        lp.cell(r, 13, f'=SUMIFS({rg("opt_c1")},{fc},$A{r})')
        for j in range(2, 14): lp.cell(r, j).font = fN
    r += 3
widths(lp, 11.5, 8)

# =============== Sensibilidad ===============
se = wb.create_sheet('Sensibilidad')
se['A1'] = 'Sensibilidad al presupuesto de la mejora (calibración, A = 1, 10 y 100)'; se['A1'].font = fSec
head(se, 3, 1, ['Presupuesto', 'A', 'FO A = 1', 'FO A', 'Diferencia', 'Diferencia (%)', 'p (Wilcoxon, sin corregir)', 'Mejoran', 'Empeoran', 'Tiempo A = 1 (s)', 'Tiempo A (s)',
                 'f1 A = 1', 'f1 A', 'T A = 1', 'T A', 'Corridas en la cota analítica, A = 1 (de 2.400)'], h=45)
for i, c in enumerate(sens.itertuples(index=False), 4):
    put(se, i, 1, c.presupuesto, center=False); put(se, i, 2, int(c.A), '0')
    for j, v, f in [(3, c.fo_A1, '0.000'), (4, c.fo_A, '0.000'), (7, c.p, FP), (8, c.mejora, '0'), (9, c.empeora, '0'), (10, c.cpu_A1, '0.00'), (11, c.cpu_A, '0.00'),
                    (12, c.f1_A1, '0.000'), (13, c.f1_A, '0.000'), (14, c.T_A1, '0.000'), (15, c.T_A, '0.000'), (16, c.cert_A1, '#,##0')]:
        put(se, i, j, v, f, True)
    put(se, i, 5, f'=D{i}-C{i}', '0.000;-0.000;0'); put(se, i, 6, f'=D{i}/C{i}-1', '0.0%;-0.0%;0')
r = 4 + len(sens) + 2
se.cell(r, 1, 'Exploratorio: reiniciar la mejora con otra semilla (A = 1). No está medido a igual tiempo.').font = fB
head(se, r + 1, 1, ['Variante', 'FO media', 'Tiempo medio total (s)'], h=30)
for i, (nm, fo, t) in enumerate([('Una semilla, 5 s', rei['un_banco_5s'], None), ('Mejor de 5 semillas, 5 s cada una', rei['mejor_5_bancos_5s'], rei['cpu_5_bancos']),
                                  ('Una semilla, 15 s', rei['un_banco_15s'], rei['cpu_15s']), ('Mejor de 5 semillas, 15 s cada una', rei['mejor_5_bancos_15s'], None)], r + 2):
    put(se, i, 1, nm, center=False); put(se, i, 2, fo, '0.000', True); put(se, i, 3, t if t is not None else '—', '0.00', True)
put(se, r + 2, 3, f'=C{r+3}/5', '0.00')
se.cell(r + 7, 1, 'Con 5 s y 15 s el tiempo es CPU por corrida; la mejora se detiene antes si alcanza la cota, por eso el tiempo medio es menor que el tope.').font = fS
widths(se, 11, 30)

# =============== Variantes ===============
va = wb.create_sheet('Variantes')
va['A1'] = 'Mecanismos de azar en la construcción, con la mejora incluida (250.000 intentos, calibración)'; va['A1'].font = fSec
nom = {'D': 'D (A = 1)', 'courses': 'Cursos barajados', 'ties': 'Desempates barajados', 'both': 'Cursos + desempates', 'K3': 'K3 (GRASP, 3 mejores)'}
orden = ['D', 'courses', 'ties', 'both', 'K3']
for r0, tabla, tit, f in [(3, D['var_fo'], 'FO media final', '0.000'), (14, D['var_f1'], 'f1 medio final (estudiantes sin compañero preferido)', '0.000')]:
    va.cell(r0, 1, tit).font = fB
    head(va, r0 + 1, 1, ['A'] + [nom[m] for m in orden], h=32)
    for i, (a, row) in enumerate(tabla.iterrows(), r0 + 2):
        put(va, i, 1, int(a), '0', bold=True)
        for j, m in enumerate(orden, 2):
            v = row.get(m)
            if pd.notna(v): put(va, i, j, float(v), f, True)
r = 25
va.cell(r, 1, 'Cada mecanismo contra cursos barajados, mismo A (pareado por instancia)').font = fB
head(va, r + 1, 1, ['A', 'Mecanismo', 'Diferencia (mecanismo − cursos)', 'p (Wilcoxon)', 'Gana cursos', 'Empatan', 'Gana el mecanismo'], h=32)
for i, c in enumerate(pr.itertuples(index=False), r + 2):
    put(va, i, 1, int(c.A), '0'); put(va, i, 2, nom[c.metodo], center=False)
    for j, v, f in [(3, c.dif, '+0.000;-0.000;0'), (4, c.p, FP), (5, c.gana_cursos, '0'), (6, c.empatan, '0'), (7, c.gana_metodo, '0')]: put(va, i, j, v, f, True)
widths(va, 15, 10); va.column_dimensions['B'].width = 22

# =============== Etapa 1 ===============
et = wb.create_sheet('Etapa 1 (8 mecanismos)')
et['A1'] = 'Solo construcción: 8 mecanismos, 480 instancias × 100 repeticiones (336.480 construcciones)'; et['A1'].font = fSec
et['A2'] = 'Reproduce exacto la grilla del 27-11 en D, cursos, K3 y F3 (144.480 de 144.480 corridas iguales).'; et['A2'].font = fS
nom1 = {'D': 'D (determinista)', 'courses': 'Cursos barajados', 'ties': 'Desempates barajados', 'both': 'Cursos + desempates', 'K2': 'K2 (2 mejores)', 'K3': 'K3 (3 mejores)',
        'F2': 'F2 (ventana de 2)', 'F3': 'F3 (ventana de 3)'}
cols1 = [('corridas', 'Corridas', '#,##0'), ('fallos', 'Fallos', '0'), ('fo_1', 'FO media por corrida', '0.00'), ('fo_mediana', 'FO mediana', '0.00'), ('de', 'FO desv.', '0.00'),
         ('p1', 'p una corrida vs D', FP), ('mejor10', 'Mejor de 10', '0.00'), ('mejor100', 'Mejor de 100', '0.00'), ('peor100', 'Peor de 100', '0.00'),
         ('gana_D', 'Mejor de 100 gana a D (instancias)', '0'), ('f1_1', 'f1 por corrida', '0.00'), ('T_1', 'T por corrida', '0.00'),
         ('cesiones', 'Cesiones por corrida', '0.000'), ('bloqueo', '% corridas con bloqueo', '0.0'), ('t', 'Tiempo por corrida (s)', '0.0000')]
head(et, 4, 1, ['Mecanismo'] + [h for _, h, _ in cols1], h=45)
e1r = D['e1']
for i, row in enumerate(e1r.itertuples(index=False), 5):
    d = row._asdict(); put(et, i, 1, nom1[d['metodo']], bold=True, center=False)
    for j, (k, _, f) in enumerate(cols1, 2):
        v = d[k]; put(et, i, j, '—' if pd.isna(v) else v, f, True)
cv = D['curvas']; r = 15
et.cell(r - 1, 1, 'FO media del mejor de k construcciones').font = fB
mets = ['courses', 'ties', 'both', 'K2', 'K3', 'F2', 'F3']
head(et, r, 1, ['k', 'D'] + [nom1[m] for m in mets], h=32)
dfo = float(e1r.set_index('metodo').fo_1['D'])
for k in range(1, 101):
    i = r + k; put(et, i, 1, k, '0'); put(et, i, 2, '=$D$5', '0.00')
    for j, m in enumerate(mets, 3): put(et, i, j, float(cv.loc[k, m]), '0.00', True)
ch = LineChart(); ch.title = 'Mejor de k construcciones (sin mejora)'; ch.y_axis.title = 'FO media'; ch.x_axis.title = 'k'
ch.add_data(Reference(et, min_col=2, max_col=7, min_row=r, max_row=r + 100), titles_from_data=True)
ch.set_categories(Reference(et, min_col=1, min_row=r + 1, max_row=r + 100))
ch.height = 10; ch.width = 20; ch.roundedCorners = False; ch.legend.overlay = False; ch.title.overlay = False
ch.x_axis.delete = False; ch.y_axis.delete = False; ch.x_axis.tickLblSkip = 9; ch.y_axis.scaling.min = 15; ch.y_axis.scaling.max = 32
et.add_chart(ch, f'K{r}')
widths(et, 11, 24)

# =============== Notas ===============
nt = wb.create_sheet('Notas')
notas = [
 ('Qué se corrió', ''),
 ('Motor', 'experimentos/aleatoriedad, rama exp/constructivo-aleatoriedad-20261126, commit f42429b. Etapa 2: construcción + una mejora por intercambios sobre la mejor construcción.'),
 ('Arranques', 'A = 1 es solo D. Con A > 1, el primer arranque es D y los demás barajan el orden de los cursos (Algoritmo 5). Prefijos anidados: con la misma semilla, A = 10 contiene las construcciones de A = 6.'),
 ('Semillas', '5 bancos por instancia. La semilla de la mejora depende solo de (instancia, banco): A = 1 y A = 10 parten la mejora con la misma semilla.'),
 ('Presupuestos', '5 s de CPU por corrida, construcción incluida (contraste principal). 250.000 intentos de mejora, sin contar la construcción. Sensibilidad: 50.000 y 1.000.000 intentos, 15 s de CPU.'),
 ('Parada de la mejora', 'Se detiene antes si la FO alcanza la cota analítica (certificado de optimalidad), si se acaba el tiempo o si se agotan los intentos.'),
 ('Instancias', 'Calibración: las 480 del benchmark (L ∈ {9,18,27,36}, P ∈ {3,5,7}, C ∈ {4,5,6,7}, 10 réplicas). Validación: 480 nuevas del mismo generador, réplicas 10 a 19. No es validación en colegios reales.'),
 ('Cluster', 'Leftraru (NLHPC), partición main, 1 CPU por tarea, nodo mn004 excluido. Todas las tareas corrieron en AMD EPYC 9754.'),
 ('Controles', 'La etapa 1 reproduce exacto las 144.480 corridas del 27-11. Las 904 corridas que se alcanzaron a hacer en otra máquina con 250.000 intentos coinciden una por una con las de Leftraru.'),
 ('Integridad', 'Los 9 experimentos completos: filas esperadas, 480 instancias, 0 duplicados, SHA-256 de originales y livianos en resumen_noche.txt.'),
 ('Medidas', ''),
 ('FO', 'J1 = λ0·f1 + λ1·T con λ0 = λ1 = 1; f1 = estudiantes sin compañero preferido; T = dispersión máxima. Menor es mejor.'),
 ('Unidad de análisis', 'Instancia: promedio de las 5 semillas. Comparaciones pareadas contra A = 1.'),
 ('Cota y certificado', 'Cota = máx. entre la cota analítica y el mejor dual de SCIP. Certificada = FO igual a la cota.'),
 ('BKS', 'Mejor primal de SCIP en 3600 s (light o baseline), hoja Detalle de resumen_resultados; 247 de 480 con óptimo probado.'),
 ('Límites', ''),
 ('Criterio 2', 'Con 5 semillas, el ruido de la semilla de mejora basta para que unas 17 instancias "empeoren más de 1" aunque no haya efecto. El criterio no discrimina; la decisión se apoya en los criterios 1 y 4.'),
 ('Tabla 4.5', 'La tabla actual del paper viene de la versión de octubre (forzado + reparación). Las hojas "Familias" de este libro corresponden al motor vigente.'),
 ('Reinicios de la mejora', 'La comparación "mejor de 5 semillas" es exploratoria: no está hecha a igual tiempo y no estaba en el protocolo.'),
]
for i, (a, b) in enumerate(notas, 1):
    ca = nt.cell(i, 1, a); cb = nt.cell(i, 2, b)
    if b == '': ca.font = fSec
    else: ca.font = fB; cb.font = fN; cb.alignment = Alignment(wrap_text=True, vertical='top')
nt.column_dimensions['A'].width = 22; nt.column_dimensions['B'].width = 130

wb.save(SAL); print('ok', SAL)
