import json, pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter as L_
from openpyxl.chart import LineChart, Reference
from openpyxl.comments import Comment
inst = pd.read_pickle('inst.pkl'); G = json.load(open('global.json')); CUR = json.load(open('curvas.json'))
N = len(inst); R0, R1 = 2, N + 1
AR = 'Arial'
fH = Font(name=AR, bold=True, color='FFFFFF'); fB = Font(name=AR, bold=True); fN = Font(name=AR); fI = Font(name=AR, color='0000FF'); fT = Font(name=AR, bold=True, size=14); fS = Font(name=AR, italic=True, color='555555', size=9)
fillH = PatternFill('solid', fgColor='1F3864'); fillS = PatternFill('solid', fgColor='D9E1F2'); fillG = PatternFill('solid', fgColor='E2EFDA')
thin = Side(style='thin', color='BFBFBF'); box = Border(bottom=thin)
wb = Workbook()
MET = [('courses', 'Cursos barajados'), ('K3', 'K3'), ('F3', 'F3')]
# ---------------- Detalle ----------------
ws = wb.active; ws.title = 'Detalle por instancia'
cols = [('instancia', 'Instancia'), ('fam', 'Familia'), ('L', 'L'), ('P', 'P'), ('C', 'C'), ('rep', 'Réplica'), ('lb', 'Cota analítica'), ('bks', 'BKS SCIP'), ('scip_opt', 'SCIP óptimo probado'),
        ('D_fo', 'D: FO'), ('D_f1', 'D: f1'), ('D_T', 'D: T'), ('D_ces', 'D: cesiones'), ('D_blo', 'D: bloqueos'), ('D_t', 'D: tiempo (s)')]
for m, nm in MET:
    cols += [(m+'_fact', nm+': factibles /100'), (m+'_mean', nm+': FO media'), (m+'_med', nm+': FO mediana'), (m+'_sd', nm+': FO desv.'), (m+'_min', nm+': FO mejor'), (m+'_max', nm+': FO peor'),
             (m+'_ces', nm+': cesiones/corrida'), (m+'_pblo', nm+': % corridas con bloqueo'), (m+'_t', nm+': tiempo 100 corridas (s)')]
C = {}
for j, (k, h) in enumerate(cols, 1):
    C[k] = L_(j); c = ws.cell(1, j, h); c.font = fH; c.fill = fillH; c.alignment = Alignment(wrap_text=True, vertical='center')
df = inst.reset_index()
for i, r in enumerate(df.itertuples(index=False), R0):
    d = r._asdict()
    for j, (k, h) in enumerate(cols, 1):
        v = d['instance'] if k == 'instancia' else d[k]
        c = ws.cell(i, j, float(v) if isinstance(v, float) else (int(v) if hasattr(v, 'item') and not isinstance(v, str) else v)); c.font = fN
nx = len(cols) + 1
fcols = [('gD', 'Gap D a BKS', lambda i: f'=({C["D_fo"]}{i}-{C["bks"]}{i})/ABS({C["bks"]}{i})')]
for m, nm in MET:
    fcols.append(('g'+m, f'Gap mejor {nm} a BKS', (lambda mm: lambda i: f'=({C[mm+"_min"]}{i}-{C["bks"]}{i})/ABS({C["bks"]}{i})')(m)))
for m, nm in MET:
    fcols.append(('dm'+m, f'{nm}: mejor − D', (lambda mm: lambda i: f'={C[mm+"_min"]}{i}-{C["D_fo"]}{i}')(m)))
for m, nm in MET:
    fcols.append(('da'+m, f'{nm}: media − D', (lambda mm: lambda i: f'={C[mm+"_mean"]}{i}-{C["D_fo"]}{i}')(m)))
for j, (k, h, f) in enumerate(fcols, nx):
    C[k] = L_(j); c = ws.cell(1, j, h); c.font = fH; c.fill = PatternFill('solid', fgColor='375623'); c.alignment = Alignment(wrap_text=True, vertical='center')
    for i in range(R0, R1 + 1):
        c = ws.cell(i, j, f(i)); c.font = fN
        c.number_format = '0.0%' if k.startswith('g') else '0.00;-0.00;0'
for k in C:
    col = C[k]
    if k.endswith(('_mean', '_med', '_sd', '_min', '_max', '_ces')) or k in ('D_fo', 'D_T', 'lb', 'bks'):
        for i in range(R0, R1 + 1): ws[f'{col}{i}'].number_format = '0.00'
    if k.endswith('_pblo'):
        for i in range(R0, R1 + 1): ws[f'{col}{i}'].number_format = '0%'
    if k.endswith('_t') or k == 'D_t':
        for i in range(R0, R1 + 1): ws[f'{col}{i}'].number_format = '0.000'
ws.freeze_panes = 'C2'; ws.row_dimensions[1].height = 48
for j in range(1, ws.max_column + 1): ws.column_dimensions[L_(j)].width = 11
ws.column_dimensions['A'].width = 20; ws.column_dimensions['B'].width = 12
ws.auto_filter.ref = f'A1:{L_(ws.max_column)}{R1}'
DT = "'Detalle por instancia'!"
rng = lambda k: f"{DT}${C[k]}${R0}:${C[k]}${R1}"
# ---------------- Resumen ----------------
rs = wb.create_sheet('Resumen', 0)
rs['A1'] = 'Constructivo determinista vs aleatorizado — 480 instancias × 100 repeticiones'; rs['A1'].font = fT
rs['A2'] = 'Solo construcción (sin la etapa de mejora). Corrida en Leftraru (NLHPC) el 27-11-2026, commit f42429b. BKS = mejor valor de SCIP en 3600 s (light o baseline).'; rs['A2'].font = fS
hd = ['Método', 'Corridas', 'Fallos', 'Factibilidad', 'FO media por corrida', 'FO mediana', 'FO desv. estándar', 'Media del mejor por instancia', 'Media del peor por instancia',
      'Mejor gana a D (instancias)', 'Empata', 'Pierde', 'Gap medio del mejor a BKS', 'Mejor que SCIP (instancias)', 'Cesiones por corrida', '% corridas con bloqueo', 'Tiempo por corrida (s)']
for j, h in enumerate(hd, 1):
    c = rs.cell(4, j, h); c.font = fH; c.fill = fillH; c.alignment = Alignment(wrap_text=True, vertical='center', horizontal='center')
rs.row_dimensions[4].height = 45
rows = [('D', 'D (determinista)'), ('courses', 'Cursos barajados'), ('K3', 'K3: sorteo entre los 3 mejores'), ('F3', 'F3: ventana de 3 en la fila')]
for i, (m, nm) in enumerate(rows, 5):
    g = G[m]
    rs.cell(i, 1, nm).font = fB
    for j, v in [(2, g['corridas']), (3, g['fallos']), (5, g['fo_media']), (6, g['fo_med']), (7, g['fo_sd']), (15, g['ces']), (16, g['pblo']), (17, g['t'])]:
        c = rs.cell(i, j, v); c.font = fI
    rs.cell(i, 4, f'=1-C{i}/B{i}')
    if m == 'D':
        rs.cell(i, 8, f'=AVERAGE({rng("D_fo")})'); rs.cell(i, 9, f'=AVERAGE({rng("D_fo")})')
        for j in (10, 11, 12): rs.cell(i, j, '—')
        rs.cell(i, 13, f'=AVERAGE({rng("gD")})'); rs.cell(i, 14, f'=SUMPRODUCT(--({rng("D_fo")}<{rng("bks")}))')
    else:
        rs.cell(i, 8, f'=AVERAGE({rng(m+"_min")})'); rs.cell(i, 9, f'=AVERAGE({rng(m+"_max")})')
        rs.cell(i, 10, f'=COUNTIF({rng("dm"+m)},"<0")'); rs.cell(i, 11, f'=COUNTIF({rng("dm"+m)},0)'); rs.cell(i, 12, f'=COUNTIF({rng("dm"+m)},">0")')
        rs.cell(i, 13, f'=AVERAGE({rng("g"+m)})'); rs.cell(i, 14, f'=SUMPRODUCT(--({rng(m+"_min")}<{rng("bks")}))')
    for j in range(2, 18):
        c = rs.cell(i, j); c.font = fI if c.font == fI else fN
        c.number_format = {4: '0.00%', 5: '0.00', 6: '0.00', 7: '0.00', 8: '0.00', 9: '0.00', 13: '0.0%', 15: '0.000', 16: '0.0%', 17: '0.0000'}.get(j, '#,##0')
        c.alignment = Alignment(horizontal='center'); c.border = box
rs.cell(9, 1, 'En azul: calculado sobre las 144.480 corridas de individual.csv (no cabe en este libro). En negro: fórmulas sobre la hoja Detalle por instancia.').font = fS
rs.cell(11, 1, 'Hallazgos').font = Font(name=AR, bold=True, size=12)
hall = [
 '1. Factibilidad: D construye 480/480. Las variantes aleatorias fallan en 0,05 % a 0,13 % de las corridas, siempre en instancias donde otras repeticiones sí son factibles.',
 '2. Una sola corrida: barajar cursos rinde igual que D (25,57 vs 25,75; Wilcoxon por instancia p = 0,37). K3 empeora 18 % (30,39) y F3 triplica la FO (78,08).',
 '3. Mejor de 100: barajar cursos baja la FO media a 16,65 (−35 % vs D) y le gana a D en 465 de 480 instancias. K3 llega a 19,88 (−23 %), 424 de 480. F3 nunca alcanza a D.',
 '4. Arranques: D + 1 construcción con cursos barajados ya baja de 25,75 a 23,34; K3 necesita 4 sorteos solo para empatar a D.',
 '5. El mejor de cursos mejora a D entre 31 % y 39 % en todos los tamaños; en unidades de FO la ganancia crece con L (5,5 con L = 9; 12,2 con L = 36).',
 '6. Frente a SCIP (sin mejora): gap medio del mejor de cursos 90 % (D 200 %). Aun así, en 42 instancias grandes (L ≥ 27, C ≥ 6) la sola construcción supera el mejor valor de SCIP en 1 h.',
 '7. Costo: unos 0,06 s por construcción; 100 construcciones toman cerca de 6 s por instancia.',
 '8. Límite: son valores de construcción. La comparación justa con la tabla del paper exige correr la heurística completa (construcción + mejora).']
for k, t in enumerate(hall, 12):
    rs.cell(k, 1, t).font = fN
rs.column_dimensions['A'].width = 30
for j in range(2, 18): rs.column_dimensions[L_(j)].width = 12.5
# ---------------- Tablas por familia (formato del profesor) ----------------
fams = list(dict.fromkeys(inst['fam']))
def fam_sheet(title, cap, tkey, gkey, note):
    s = wb.create_sheet(title)
    s['A1'] = cap; s['A1'].font = Font(name=AR, bold=True, size=12)
    s.merge_cells('C3:E3'); s.merge_cells('F3:H3')
    s['C3'] = 'Time (s)'; s['F3'] = 'Gap to BKS (%)'
    for c in ('C3', 'F3'): s[c].font = fB; s[c].alignment = Alignment(horizontal='center')
    for j, h in enumerate(['Instance family', 'Instances', 'Mean', 'Min.', 'Max.', 'Mean', 'Min.', 'Max.'], 1):
        c = s.cell(4, j, h); c.font = fH; c.fill = fillH; c.alignment = Alignment(horizontal='center')
    fr = f"{DT}$B${R0}:$B${R1}"
    for i, fm in enumerate(fams, 5):
        s.cell(i, 1, fm.replace('_', '_')).font = fN
        s.cell(i, 2, f'=COUNTIF({fr},A{i})')
        s.cell(i, 3, f'=AVERAGEIFS({rng(tkey)},{fr},A{i})'); s.cell(i, 4, f'=_xlfn.MINIFS({rng(tkey)},{fr},A{i})'); s.cell(i, 5, f'=_xlfn.MAXIFS({rng(tkey)},{fr},A{i})')
        s.cell(i, 6, f'=AVERAGEIFS({rng(gkey)},{fr},A{i})'); s.cell(i, 7, f'=_xlfn.MINIFS({rng(gkey)},{fr},A{i})'); s.cell(i, 8, f'=_xlfn.MAXIFS({rng(gkey)},{fr},A{i})')
        for j in range(2, 9):
            c = s.cell(i, j); c.font = fN; c.number_format = '0' if j == 2 else ('0.000' if j < 6 else '0.00%')
        if (i - 5) % 4 == 3:
            for j in range(1, 9): s.cell(i, j).border = box
    e = 5 + len(fams)
    s.cell(e + 1, 1, 'Notas.').font = Font(name=AR, bold=True, italic=True, size=9)
    s.cell(e + 2, 1, note).font = fS
    s.cell(e + 3, 1, 'Gap = (z_H − z_BKS) / |z_BKS|, donde z_BKS es el mejor valor de SCIP (light o baseline, 3600 s) en resumen_resultados. Gaps negativos = la heurística mejora el BKS. Mismo cálculo que la tabla de la Sección 4.5.').font = fS
    s.column_dimensions['A'].width = 16
    for j in range(2, 9): s.column_dimensions[L_(j)].width = 11
    s.freeze_panes = 'A5'
fam_sheet('Familias D', 'Constructivo determinista (D) por familia — una construcción por instancia', 'D_t', 'gD', 'Solo construcción, sin mejora. Tiempo = una construcción.')
for m, nm in MET:
    fam_sheet('Familias ' + nm.split()[0], f'{nm}: mejor de 100 construcciones por familia', m + '_t', 'g' + m, 'Solo construcción, sin mejora. FO = mejor de 100 repeticiones. Tiempo = las 100 construcciones de la instancia.')
# ---------------- Comparación por familia ----------------
cf = wb.create_sheet('Comparación por familia')
cf['A1'] = 'FO media por familia: D contra el mejor y el promedio de 100 corridas'; cf['A1'].font = Font(name=AR, bold=True, size=12)
hd2 = ['Familia', 'D', 'Cursos: mejor', 'Cursos: promedio', 'K3: mejor', 'K3: promedio', 'F3: mejor', 'F3: promedio', 'Cursos mejor vs D', 'K3 mejor vs D', 'Cursos: instancias que mejoran a D']
for j, h in enumerate(hd2, 1):
    c = cf.cell(3, j, h); c.font = fH; c.fill = fillH; c.alignment = Alignment(wrap_text=True, horizontal='center')
cf.row_dimensions[3].height = 32
fr = f"{DT}$B${R0}:$B${R1}"
for i, fm in enumerate(fams, 4):
    cf.cell(i, 1, fm).font = fN
    for j, k in enumerate(['D_fo', 'courses_min', 'courses_mean', 'K3_min', 'K3_mean', 'F3_min', 'F3_mean'], 2):
        cf.cell(i, j, f'=AVERAGEIFS({rng(k)},{fr},$A{i})').number_format = '0.00'
    cf.cell(i, 9, f'=C{i}/B{i}-1').number_format = '0.0%'; cf.cell(i, 10, f'=E{i}/B{i}-1').number_format = '0.0%'
    cf.cell(i, 11, f'=COUNTIFS({fr},$A{i},{rng("dmcourses")},"<0")')
    for j in range(2, 12): cf.cell(i, j).font = fN
cf.column_dimensions['A'].width = 14
for j in range(2, 12): cf.column_dimensions[L_(j)].width = 11.5
cf.freeze_panes = 'B4'
# ---------------- Por L, P, C ----------------
lp = wb.create_sheet('Por L, P y C')
lp['A1'] = 'FO media por factor (mejor de 100 para los métodos aleatorizados)'; lp['A1'].font = Font(name=AR, bold=True, size=12)
r = 3
for fac, vals, col in [('L', [9, 18, 27, 36], 'L'), ('P', [3, 5, 7], 'P'), ('C', [4, 5, 6, 7], 'C')]:
    for j, h in enumerate([fac, 'Instancias', 'D', 'Cursos: mejor', 'Cursos: promedio', 'K3: mejor', 'K3: promedio', 'F3: mejor', 'Cursos mejor vs D', 'K3 mejor vs D'], 1):
        c = lp.cell(r, j, h); c.font = fH; c.fill = fillH; c.alignment = Alignment(horizontal='center', wrap_text=True)
    for v in vals:
        r += 1; lp.cell(r, 1, v).font = fB
        fc = rng(col)
        lp.cell(r, 2, f'=COUNTIF({fc},A{r})')
        for j, k in enumerate(['D_fo', 'courses_min', 'courses_mean', 'K3_min', 'K3_mean', 'F3_min'], 3):
            lp.cell(r, j, f'=AVERAGEIFS({rng(k)},{fc},$A{r})').number_format = '0.00'
        lp.cell(r, 9, f'=D{r}/C{r}-1').number_format = '0.0%'; lp.cell(r, 10, f'=F{r}/C{r}-1').number_format = '0.0%'
        for j in range(2, 11): lp.cell(r, j).font = fN
    r += 2
for j in range(1, 11): lp.column_dimensions[L_(j)].width = 12.5
# ---------------- Mejor de k ----------------
mk = wb.create_sheet('Mejor de k')
mk['A1'] = 'FO media del mejor de k construcciones (promedio sobre 480 instancias)'; mk['A1'].font = Font(name=AR, bold=True, size=12)
mk['A2'] = 'Las columnas "D + (k−1)" usan la construcción determinista como primer arranque, como el Algoritmo 5 del paper.'; mk['A2'].font = fS
hd3 = ['k', 'D', 'Cursos barajados', 'K3', 'F3', 'D + (k−1) cursos', 'D + (k−1) K3']
for j, h in enumerate(hd3, 1):
    c = mk.cell(4, j, h); c.font = fH; c.fill = fillH; c.alignment = Alignment(horizontal='center', wrap_text=True)
for k in range(1, 101):
    i = 4 + k
    mk.cell(i, 1, k); mk.cell(i, 2, "=Resumen!$H$5")
    mk.cell(i, 3, CUR['courses'][k-1]).font = fI; mk.cell(i, 4, CUR['K3'][k-1]).font = fI; mk.cell(i, 5, CUR['F3'][k-1]).font = fI
    if k == 1:
        mk.cell(i, 6, "=Resumen!$H$5"); mk.cell(i, 7, "=Resumen!$H$5")
    else:
        mk.cell(i, 6, CUR['courses_conD'][k-2]).font = fI; mk.cell(i, 7, CUR['K3_conD'][k-2]).font = fI
    for j in range(1, 8):
        mk.cell(i, j).number_format = '0' if j == 1 else '0.00'
        if mk.cell(i, j).font != fI: mk.cell(i, j).font = fN
for j in range(1, 8): mk.column_dimensions[L_(j)].width = 13
ch = LineChart(); ch.title = 'Mejor de k construcciones'; ch.y_axis.title = 'FO media'; ch.x_axis.title = 'k (construcciones)'
ch.add_data(Reference(mk, min_col=2, max_col=4, min_row=4, max_row=104), titles_from_data=True)
ch.set_categories(Reference(mk, min_col=1, min_row=5, max_row=104))
ch.height = 10; ch.width = 20; ch.roundedCorners = False; ch.legend.overlay = False; ch.title.overlay = False
ch.x_axis.delete = False; ch.y_axis.delete = False; ch.x_axis.tickLblSkip = 9
mk.add_chart(ch, 'I4')
# ---------------- Notas ----------------
nt = wb.create_sheet('Notas')
notas = [
 ('Qué se corrió', ''),
 ('Motor', 'experimentos/aleatoriedad (rama exp/constructivo-aleatoriedad-20261126, commit f42429b), etapa 1: solo construcción, sin mejora.'),
 ('Instancias', '480 de la grilla oficial: L ∈ {9,18,27,36}, P ∈ {3,5,7}, C ∈ {4,5,6,7}, 10 réplicas por familia.'),
 ('Repeticiones', 'D: 1 por instancia (es determinista). Cursos, K3 y F3: 100 por instancia. Total 144.480 construcciones.'),
 ('Semillas', 'SHA-256 de campos fijos (instancia, método, repetición): la corrida es reproducible. El piloto de 4 instancias dio en Leftraru exactamente lo mismo que en local.'),
 ('Cluster', 'Leftraru (NLHPC), partición main, 1 CPU por tarea. 105 tareas fallaron en el nodo mn004 (sin git) y se relanzaron excluyendo ese nodo.'),
 ('Métodos', ''),
 ('D', 'Constructivo determinista del Algoritmo 1: cursos en orden de índice, el curso toma al mejor candidato por (demanda, afinidad, ajuste, popularidad); cesión ante bloqueo.'),
 ('Cursos barajados', 'Igual que D, pero el orden de los cursos se sortea de nuevo en cada turno (Algoritmo 4 del paper).'),
 ('K3', 'El curso sortea uniformemente entre los 3 mejores candidatos admisibles según la regla lexicográfica (lista restringida tipo GRASP).'),
 ('F3', 'El curso solo mira los 3 primeros de la fila global F y sortea entre los que calzan; si ninguno calza, el curso pierde el turno.'),
 ('Medidas', ''),
 ('FO', 'J1 = λ0·(estudiantes sin compañero preferido) + λ1·T, con λ0 = λ1 = 1. Menor es mejor.'),
 ('Mejor / peor', 'Mínima y máxima FO entre las 100 repeticiones factibles de la instancia.'),
 ('Gap a BKS', '(FO − BKS) / |BKS|, con BKS = mejor primal de SCIP en 3600 s (light o baseline), hoja Detalle de resumen_resultados.'),
 ('Cesiones / bloqueos', 'Bloqueo = turno en que ningún curso puede recibir a nadie; cesión = el movimiento que lo resuelve.'),
 ('Fallo', 'Construcción que se bloquea y no encuentra cesión. Su FO queda vacía y no entra en los promedios.'),
 ('Límites', ''),
 ('Sin mejora', 'Todo es FO al salir del constructivo. La tabla de la Sección 4.5 incluye la etapa de mejora (5 s); estos gaps no se comparan directamente con esa tabla.'),
 ('Tiempos', 'Tiempo de pared por construcción en nodos de Leftraru que no son idénticos entre sí; sirven como orden de magnitud.'),
 ('Estadística', 'Unidad de análisis = instancia. Wilcoxon de rangos con signo sobre la diferencia por instancia contra D.'),
]
for i, (a, b) in enumerate(notas, 1):
    ca = nt.cell(i, 1, a); cb = nt.cell(i, 2, b)
    if b == '': ca.font = Font(name=AR, bold=True, size=12)
    else: ca.font = fB; cb.font = fN; cb.alignment = Alignment(wrap_text=True, vertical='top')
nt.column_dimensions['A'].width = 20; nt.column_dimensions['B'].width = 120
wb.save('Resultados_constructivo_aleatorizado_regenerado.xlsx')
print('ok')
