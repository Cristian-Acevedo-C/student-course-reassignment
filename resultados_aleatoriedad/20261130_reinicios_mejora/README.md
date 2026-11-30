# Reinicios de la mejora a igual número de intentos (campaña del 28-11-2026, analizada el 30-11)

Leftraru, motor `f42429b` + `experimentos/aleatoriedad/reinicios.py`. Protocolo y decisiones: `docs/PROTOCOLO_REINICIOS.md`. Script de lanzamiento: `experimentos/aleatoriedad/campana_reinicios_20261128/bloque_leftraru.sh`.

**Qué se comparó.** D + una mejora con W intentos (R = 1) contra D + R mejoras independientes de W/R intentos, quedándose con la mejor. W ∈ {250.000, 1.000.000}, R ∈ {1, 2, 5, 10}, 5 semillas, 480 instancias del benchmark y 480 de validación. 19.200 corridas por conjunto, 0 infactibles. Control: R = 1 con 250.000 reproduce exacto las 2.400 corridas de A = 1 de la etapa 2 en ambos conjuntos.

## Resultado

| W | R | FO calibración | Diferencia vs R = 1 | FO validación | Diferencia vs R = 1 |
|---|---|---|---|---|---|
| 250.000 | 1 | 7,645 | | 7,661 | |
| 250.000 | 2 | 7,621 | −0,024 (p = 0,087) | 7,616 | −0,046 (p = 0,006) |
| 250.000 | 5 | 7,786 | **+0,141** (Holm p = 0,006) | 7,784 | **+0,123** (p < 0,001) |
| 250.000 | 10 | 8,158 | +0,513 | 8,128 | +0,467 |
| 1.000.000 | 1 | 7,384 | | 7,409 | |
| 1.000.000 | 2 | 7,229 | **−0,156** (Holm p < 0,001) | 7,264 | **−0,145** (p < 0,001) |
| 1.000.000 | 5 | 7,209 | −0,175 | 7,233 | −0,176 |
| 1.000.000 | 10 | 7,277 | −0,107 | 7,292 | −0,117 |

- **Contraste principal (R = 5 vs R = 1 con 250.000): los reinicios empeoran.** No se adoptan a ese presupuesto; la validación lo confirma.
- **Con 1.000.000 de intentos los reinicios sí mejoran,** y R = 2 es el único que baja la FO en los cuatro valores de L, en calibración y en validación.
- La clave es cuántos intentos recibe cada reinicio: con L = 9 más reinicios siempre ayudan (7,95 → 7,60 con R = 5 y 250.000); con L = 36 cada reinicio necesita del orden de 500.000 intentos para no empeorar.
- En P = 3 (calibración): 9,83 con 250.000 y R = 1; 9,10 con 1.000.000 y R = 1; 8,66 con 1.000.000 y R = 2.
- Contra SCIP en 1 h (calibración, mejor / igual / peor): 187 / 179 / 114 con 250.000 y R = 1; 202 / 204 / 74 con 1.000.000 y R = 2. Óptimos probados alcanzados: 179 → 204 de 247.
- Costo: 1.000.000 de intentos toma 8,1 s de CPU en promedio y 31 s como máximo, contra 2,8 s y 9 s con 250.000.

## Archivos
- `paquetes/resultados_reinicios.tar.gz`: CSV livianos, manifiestos y registro de nodo, tal como salieron de Leftraru (SHA-256 en `resumen_reinicios.txt`).
- `salida/`: salidas de `analisis_reinicios.py` (calibración, validación con R = 5 y con R = 2).

## Reproducir
```bash
mkdir -p /tmp/rr && tar -xzf paquetes/resultados_reinicios.tar.gz -C /tmp/rr
A=../../experimentos/aleatoriedad/analisis_reinicios.py
python $A calibracion /tmp/rr/reinicios_cal ../20261127_grilla_construccion/bks_scip.csv /tmp/rr/salida --control /tmp/rr/etapa2_grilla/etapa2_grilla_ligero.csv.gz
python $A validacion /tmp/rr/reinicios_val /tmp/rr/salida/val_R5 --R 5 --control /tmp/rr/val_grilla/val_grilla_ligero.csv.gz
python $A validacion /tmp/rr/reinicios_val /tmp/rr/salida/val_R2 --R 2 --control /tmp/rr/val_grilla/val_grilla_ligero.csv.gz
```
