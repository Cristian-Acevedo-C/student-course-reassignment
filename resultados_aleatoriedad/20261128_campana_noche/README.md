# Campaña del 28-11-2026: heurística completa (etapa 2) y etapa 1 con 8 mecanismos

Corrida en Leftraru (NLHPC) con el motor `experimentos/aleatoriedad`, commit `f42429b`. Script de lanzamiento: `experimentos/aleatoriedad/campana_noche_20261128/bloque_leftraru.sh`. Protocolo: `docs/PROTOCOLO_ETAPA2.md`.

## Resultado

**No se adopta el multi-arranque de construcción. Heurística final: constructivo determinista + mejora por intercambios (A = 1).**

| Conjunto | Presupuesto | FO A = 1 | FO A = 10 | Diferencia | IC 95 % | p |
|---|---|---|---|---|---|---|
| Calibración (480) | 5 s de CPU (principal) | 7,785 | 7,776 | −0,008 | −0,055 a +0,039 | 0,87 |
| Calibración (480) | 250.000 intentos | 7,645 | 7,557 | −0,089 | −0,131 a −0,045 | 0,001 |
| Validación (480 nuevas) | 5 s de CPU | 7,777 | 7,772 | −0,005 | −0,059 a +0,047 | 0,91 |
| Validación (480 nuevas) | 250.000 intentos | 7,661 | 7,585 | −0,076 | −0,123 a −0,029 | 0,003 |

- La mejora borra la ventaja del arranque: entra con 25,75 (A = 1) o 19,76 (A = 10) y sale con 7,78 en ambos casos.
- Con el mismo tiempo de CPU, más arranques le quitan tiempo a la mejora: la FO sube a 8,06 con A = 20 y a 14,37 con A = 100. La ganancia chica de A = 2 a 6 en calibración no se repite en validación (A = 4: −0,024, p = 0,43).
- Con los mismos intentos de mejora hay una ganancia chica y consistente (≈ 1 % con A = 10), que se achica cuando la mejora tiene más presupuesto (−1,9 % con 50.000 intentos, −0,9 % con 1.000.000). Viene de gastar más tiempo en construir.
- Lo que sobrevive está en f1, no en T: la mejora arregla la dispersión, no los estudiantes sin compañero.
- Heurística final contra SCIP en 1 h (5 s, promedio de 5 semillas): mejor en 183, igual en 177, peor en 120; óptimo probado alcanzado en 177 de 247; 0 infactibles.
- Etapa 1: reproduce exacto la grilla del 27-11. La ganancia de la construcción viene del orden de los cursos (mejor de 100: cursos 16,65; desempates 17,61; ambos 16,40; K3 19,88).

## Qué hay aquí

| Archivo | Contenido |
|---|---|
| `paquetes/resultados_noche_etapa2.tar.gz` | 8 experimentos de la etapa 2 tal como salieron de Leftraru: CSV livianos, manifiestos y registro de nodo por tarea. SHA-256 `74c3522d…039f8c`. |
| `paquetes/resultados_noche_etapa1.tar.gz` | Etapa 1 con 8 mecanismos (336.480 construcciones). SHA-256 `a633b39b…4a238`. |
| `resumen_noche.txt`, `jobs.tsv` | Verificación del empaquetado en el cluster (filas, instancias, duplicados, SHA-256) y trabajos de SLURM. |
| `Resultados_etapa2_heuristica_completa.xlsx` | Tablas para el paper, incluidas las tablas por familia en el formato de la Sección 4.5. |
| `analisis/protocolo.py` | Análisis pre-especificado, fijado en el commit `6a9f133` antes de abrir los resultados. |
| `analisis/secundarios.py` | Sensibilidad al presupuesto y etapa 1 con 8 mecanismos. |
| `analisis/preparar.py`, `analisis/excel.py` | Arman el libro Excel. |
| `analisis/salida/` | Salidas de los scripts. |

Los CSV livianos no traen las asignaciones ni las semillas de construcción: las semillas se reconstruyen con el manifiesto, y los originales completos quedan en `~/piloto_aleatoriedad/` en Leftraru.

## Reproducir

```bash
mkdir -p /tmp/r/e1 /tmp/r/e2
tar -xzf paquetes/resultados_noche_etapa2.tar.gz -C /tmp/r/e2
tar -xzf paquetes/resultados_noche_etapa1.tar.gz -C /tmp/r/e1
B=../20261127_grilla_construccion/bks_scip.csv
python analisis/protocolo.py calibracion /tmp/r/e2 $B /tmp/r/salida
python analisis/protocolo.py validacion /tmp/r/e2 $B /tmp/r/salida/val_A10 --A 10
python analisis/protocolo.py validacion /tmp/r/e2 $B /tmp/r/salida/val_A4 --A 4
python analisis/secundarios.py /tmp/r /tmp/r/salida
python analisis/preparar.py /tmp/r $B /tmp/r/datos.pkl /tmp/r/salida
python analisis/excel.py /tmp/r/datos.pkl /tmp/r/Resultados.xlsx
```

Reproducido desde esta carpeta: los JSON de calibración y validación salen idénticos y el libro coincide celda por celda (29.358 celdas).

## Controles

- La etapa 1 reproduce exacto las 144.480 corridas de la grilla del 27-11 (D, cursos, K3 y F3).
- Las 904 corridas con 250.000 intentos que se alcanzaron a hacer fuera del cluster coinciden una por una con las de Leftraru.
- Todas las tareas corrieron en el mismo modelo de CPU (AMD EPYC 9754), con el nodo `mn004` excluido.
