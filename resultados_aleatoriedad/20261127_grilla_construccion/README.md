# Grilla de construcción: determinista vs aleatorizado (27-11-2026)

Etapa 1 del motor de `experimentos/aleatoriedad` (solo construcción, **sin la etapa de mejora**), corrida en Leftraru (NLHPC).

| | |
|---|---|
| Código | rama `exp/constructivo-aleatoriedad-20261126`, commit `f42429b` |
| Instancias | las 480 de `instancias/` (L ∈ {9,18,27,36}, P ∈ {3,5,7}, C ∈ {4,5,6,7}, 10 réplicas) |
| Métodos | `D` determinista (1 corrida), `courses` cursos barajados en cada turno, `K3` sorteo entre los 3 mejores candidatos, `F3` ventana de 3 en la fila (100 corridas cada uno) |
| Total | 144.480 construcciones |
| Comando | `lanzar_en_leftraru.sh` |

## Archivos

- `grilla_sin_asignaciones.csv.gz`: `individual.csv` completo sin las columnas `assignment`, `entry_assignment`, `construction_seeds` y `host_record` (el original, ~200 MB, queda en Leftraru en `~/piloto_aleatoriedad/grilla_D_F3_K3_cursos/`).
- `piloto_4_instancias_individual.csv`: piloto de 4 instancias (D, F3, K3; 804 filas). En Leftraru dio exactamente lo mismo que en local.
- `bks_scip.csv`: mejor primal y mejor cota dual de SCIP por instancia (light y baseline, 3600 s), tomados de la hoja Detalle de `resumen_resultados`.
- `Resultados_constructivo_aleatorizado.xlsx`: resumen, tablas por familia en el formato de la tabla 4.5 del manuscrito (una por método), comparación por familia, por L/P/C, mejor de k y detalle por instancia.
- `analisis/`: `python analisis/preparar.py && python analisis/excel.py` regenera el Excel (comprobado: 0 celdas distintas).

## Resultados principales (FO al salir del constructivo, λ0 = λ1 = 1)

| Método | 1 corrida | Mejor de 100 | Gana / empata / pierde vs D | Fallos | Gap medio del mejor a BKS |
|---|---:|---:|---:|---:|---:|
| D | 25,75 | — | — | 0 / 480 | 200 % |
| Cursos barajados | 25,57 | 16,65 | 465 / 6 / 9 | 62 / 48 000 | 90 % |
| K3 | 30,39 | 19,88 | 424 / 5 / 51 | 42 / 48 000 | 123 % |
| F3 | 78,08 | 60,93 | 17 / 2 / 461 | 26 / 48 000 | 516 % |

- Una corrida con cursos barajados no difiere de D (Wilcoxon por instancia, p = 0,37); la ganancia viene de repetir y quedarse con la mejor.
- D + 1 construcción con cursos barajados: 23,34. K3 necesita 4 sorteos para empatar a D.
- El mejor de cursos supera al mejor valor de SCIP en 1 h en 42 instancias (L ≥ 27, C ≥ 6; ninguna con óptimo probado).
- Estos gaps son solo de construcción; la tabla del manuscrito incluye la mejora y no se compara directamente. Siguiente paso: etapa 2 (construcción + mejora).
