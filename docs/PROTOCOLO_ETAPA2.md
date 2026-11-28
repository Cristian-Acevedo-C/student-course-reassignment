# Protocolo de la etapa 2 (fijado el 28-11-2026, 00:40, antes de ver resultados)

**Pregunta.** ¿La ventaja de barajar el orden de los cursos, observada en la construcción, se mantiene después de la mejora por intercambios bajo un presupuesto computacional comparable?

## Diseño
- Motor `experimentos/aleatoriedad`, commit `f42429b` (propuesto como versión oficial; pendiente de aprobación del equipo).
- 480 instancias del benchmark. A ∈ {1, 2, 4, 6, 10, 20, 50, 100} arranques; A = 1 es D. Prefijos anidados, 5 bancos independientes por instancia, una sola mejora sobre la mejor construcción, misma semilla de mejora entre los A de un banco.
- Presupuesto por intentos: 250.000 intentos de mejora; el costo de construir se reporta aparte. Reproducible en cualquier máquina.
- Presupuesto por tiempo (contraste principal de costo): 5 s de CPU por corrida, construcción incluida; solo partición `main` de Leftraru.
- Sensibilidad: 50.000 y 1.000.000 intentos, y 15 s de CPU, con A ∈ {1, 10, 100}. Variantes K3, fila barajada y cursos + fila bajo 250.000 intentos.

## Medidas
FO, f1 (estudiantes sin compañero preferido), T, factibilidad (auditor sobre cada solución), certificado (FO igual a la cota analítica), gap a BKS de SCIP y a la cota, tiempo de construcción y de mejora.

## Análisis
- Unidad: instancia (promedio de los 5 bancos). Comparaciones pareadas contra A = 1.
- **Contraste principal: A = 10 contra A = 1 con presupuesto de 5 s de CPU.** Secundarios: todos los A contra A = 1 en ambos presupuestos, con corrección de Holm.
- Wilcoxon de rangos con signo, tamaño del efecto (diferencia media y mediana de FO) e IC bootstrap al 95 % remuestreando instancias dentro de las 48 familias.

## Criterio de adopción (multi-arranque con cursos barajados)
Se adopta solo si, con presupuesto de 5 s de CPU:
1. baja la FO media en los cuatro valores de L;
2. ninguna instancia empeora más de 1 unidad de FO (promedio de bancos);
3. cero soluciones infactibles;
4. la diferencia es significativa tras Holm (α = 0,05) y el IC bootstrap excluye el 0.

Si gana con presupuesto por intentos pero no con tiempo igualado, la conclusión es que la ventaja viene de gastar más tiempo, y se reporta así. A se elige como el menor valor cuya FO no difiere significativamente (Holm) de la del mejor A.

## Controles
- Las corridas con presupuesto por intentos deben coincidir exactamente entre Leftraru y la corrida local en las instancias comunes.
- La etapa 1 completa (8 métodos) debe reproducir las cifras de la grilla del 27-11 en D, cursos, K3 y F3.

## Validación fuera de muestra (después, con la configuración congelada)
480 instancias nuevas del mismo generador con semillas nuevas. Es validación fuera de muestra, no validación en colegios reales.

## Enmienda 1 (registrada el 28-11-2026 a las 12:30, sin haber abierto ningún resultado de la etapa 2)
El script de la campaña (`experimentos/aleatoriedad/campana_noche_20261128/bloque_leftraru.sh`) se entregó el 28-11 a las 00:58.

- **Validación adelantada.** Las 480 instancias nuevas (mismo generador, réplicas 10 a 19) se corren en la misma campaña con la configuración ya especificada (cursos barajados, A ∈ {1, 2, 4, 6, 10, 20, 50, 100}, 5 s de CPU y 250.000 intentos). Sus resultados (`val_cpu`, `val_grilla`) no se abren hasta congelar A con el conjunto de calibración.
- **Filas esperadas.** `etapa2_cpu`, `etapa2_grilla`, `val_cpu` y `val_grilla`: 19.200 cada una. `etapa2_otros`: 52.800. `etapa2_presup_50k`, `etapa2_presup_1M` y `etapa2_cpu_15s`: 7.200 cada una. `etapa1_8metodos`: 336.480.
- **Operación.** Arreglos de 5 instancias por tarea (2 en `etapa2_otros`), nodo `mn004` excluido, cierre por experimento que repara las instancias incompletas y consolida aunque alguna tarea falle. El empaquetado verifica filas, instancias y duplicados, conserva el registro de nodo de cada corrida y guarda SHA-256 de los originales.
- **f1 y T por separado.** Se reportan para todos los A. En la construcción (grilla del 27-11), el mejor de 100 con cursos barajados baja f1 de 3,37 a 2,10 y T de 22,38 a 14,55: el 86 % de la ganancia está en T, que es lo que la mejora por intercambios también corrige.

## Decisión de calibración (registrada el 28-11-2026, antes de abrir `val_cpu` y `val_grilla`)
Análisis: `resultados_aleatoriedad/20261128_campana_noche/analisis/protocolo.py`, fijado en el commit `6a9f133` antes de abrir los resultados.

- **Contraste principal (A = 10 vs A = 1, 5 s de CPU):** diferencia media de FO −0,008 (IC 95 % −0,055 a +0,039), Wilcoxon p = 0,87; 18 instancias empeoran más de 1 unidad; con L = 36 la FO sube (7,92 → 8,02). No cumple los criterios 1, 2 ni 4.
- Con 5 s de CPU, A = 2, 4 y 6 mejoran poco pero de forma significativa (−0,06 a −0,07; Holm p = 0,033); A ≥ 20 empeora porque la construcción le quita tiempo a la mejora. Con 250.000 intentos todos los A mejoran (hasta −0,19 con A = 100). Ningún A cumple los cuatro criterios en ningún presupuesto: todos fallan el criterio 2.
- **Configuración congelada: A = 1 (constructivo determinista + mejora).** No se adopta el multi-arranque de construcción.
- **Validación pre-especificada:** (i) principal: A = 10 vs A = 1 con 5 s de CPU (regla 7 del script); (ii) secundaria y exploratoria: A = 4, el mejor A con 5 s en la calibración, vs A = 1, con 5 s y con 250.000 intentos. Se reporta tal como salga.

## Resultado de la validación (abierta después del commit `ec5bb72`)
- **Principal (A = 10 vs A = 1, 5 s de CPU):** −0,005 (IC 95 % −0,059 a +0,047), p = 0,91. Confirma que no hay ventaja a igual tiempo.
- **Secundario (A = 4 vs A = 1, 5 s de CPU):** −0,024 (IC −0,069 a +0,020), p = 0,43. La ganancia chica de la calibración no se repite.
- **Con 250.000 intentos:** A = 10 −0,076 (p = 0,003) y A = 4 −0,053 (p = 0,013), con la FO más baja en los cuatro valores de L. Se repite la ventaja con intentos iguales, que viene de gastar más tiempo en construir.
- **Criterio 2:** con 5 semillas, solo el ruido de la semilla de mejora produce unas 17 instancias que "empeoran más de 1" (percentiles 5 y 95: 11 y 23); se observaron 18. El criterio no discrimina y la decisión se apoya en los criterios 1 y 4.
- Resultados y análisis: `resultados_aleatoriedad/20261128_campana_noche/`.
