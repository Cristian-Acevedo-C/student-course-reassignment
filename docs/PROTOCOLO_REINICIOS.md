# Protocolo: reinicios de la mejora (fijado el 28-11-2026, antes de correr)

**Pregunta.** Con el mismo número total de intentos de mejora, ¿reiniciar la mejora R veces desde el constructivo determinista y quedarse con la mejor baja la FO frente a una sola mejora larga?

**Por qué.** En la campaña del 28-11, la heurística final (D + mejora) pierde contra SCIP sobre todo con P = 3 (99 de 120 derrotas) y la mejor de 5 semillas de mejora bajó la FO de 7,78 a 7,26, pero sin igualar el presupuesto. Este experimento iguala el presupuesto en intentos, que no depende de la máquina.

## Diseño
- Motor `experimentos/aleatoriedad` commit `f42429b` + `reinicios.py` (sin tocar `engine.py`). D se construye una vez; cada reinicio aplica `improve` desde D con W/R intentos y una semilla propia; se guarda la mejor solución. Si un reinicio alcanza la cota, se detiene.
- W ∈ {250.000, 1.000.000} intentos en total; R ∈ {1, 2, 5, 10}; 5 bancos por instancia. 40 corridas por instancia.
- Calibración: las 480 instancias del benchmark. Validación: las 480 instancias nuevas (réplicas 10 a 19), corridas en la misma campaña y abiertas solo después de congelar R.
- Control: R = 1 con W = 250.000 usa la misma semilla que A = 1 de la etapa 2 y debe reproducir exactamente `etapa2_grilla` y `val_grilla` con A = 1.

## Análisis (script `analisis_reinicios.py`, fijado antes de ver resultados)
- Unidad: instancia (promedio de 5 bancos). Wilcoxon de rangos con signo bilateral; IC 95 % bootstrap remuestreando dentro de las 48 familias; Holm sobre los 6 contrastes R ∈ {2, 5, 10} contra R = 1 en los dos presupuestos.
- **Contraste principal: R = 5 contra R = 1 con W = 250.000.**

## Criterio de adopción (con W = 250.000)
1. baja la FO media en los cuatro valores de L;
2. baja la FO media en P = 3;
3. cero soluciones infactibles;
4. diferencia significativa tras Holm (α = 0,05) e IC bootstrap entero bajo 0.

El criterio "ninguna instancia empeora más de 1" de la etapa 2 se reemplaza por el 2: con 5 semillas ese criterio no discriminaba (el ruido solo producía unas 17 instancias así).

**Elección de R:** el menor R cuya FO no difiere significativamente (Holm) de la del mejor R con W = 250.000 y que cumple los criterios 1 a 3. Si R = 5 no cumple los cuatro criterios, no se adoptan reinicios.

**Validación:** el R elegido contra R = 1 con W = 250.000 en las 480 instancias nuevas, α = 0,05 sin corrección, más los criterios 1 a 3. Si no se adoptan reinicios, se repite R = 5 contra R = 1.

Se reportan además f1, T, certificados, tiempo de CPU y comparación con SCIP. La comparación a igual tiempo de CPU es secundaria: con el mismo W, R no cambia el número de intentos y el tiempo de construir D es despreciable.

## Decisión de calibración (registrada el 30-11-2026, antes de abrir `reinicios_val`)
Análisis: `experimentos/aleatoriedad/analisis_reinicios.py`, fijado en el commit `f52a9d3` antes de correr. Control: R = 1 con 250.000 intentos reproduce las 2.400 corridas de A = 1 de la etapa 2.

- **Contraste principal (R = 5 vs R = 1, W = 250.000):** la FO sube 0,141 (IC 95 % +0,102 a +0,180; Holm p = 0,006). Repartir 250.000 intentos en 5 reinicios empeora, sobre todo con L = 36 (7,63 → 8,24). No cumple los criterios 1, 2 ni 4.
- Con W = 250.000, R = 2 no difiere de R = 1 (−0,024; p = 0,087) y R = 10 empeora 0,51.
- Con W = 1.000.000 los reinicios sí mejoran: R = 2 −0,156, R = 5 −0,175, R = 10 −0,107 (Holm p < 0,001 en los tres). Solo R = 2 baja la FO en los cuatro valores de L. En P = 3 la FO baja de 9,10 a 8,66 (R = 2) y 8,61 (R = 5).
- **Configuración congelada: R = 1 con W = 250.000 (no se adoptan reinicios a ese presupuesto).**
- **Validación pre-especificada:** (i) principal: R = 5 vs R = 1 con W = 250.000; (ii) secundaria y exploratoria: R = 2 vs R = 1 con W = 1.000.000, la única combinación que cumplió los cuatro criterios en calibración. Se reporta tal como salga.

## Resultado de la validación (abierta después del commit `a3a59ff`)
- **Principal (R = 5 vs R = 1, W = 250.000):** la FO sube 0,123 (IC 95 % +0,089 a +0,157; p < 0,001). Confirma que a ese presupuesto los reinicios empeoran.
- **Secundario (R = 2 vs R = 1, W = 1.000.000):** −0,145 (IC −0,171 a −0,120; p < 0,001), con FO más baja en los cuatro valores de L y en P = 3 (9,00 → 8,60). Se repite lo de la calibración.
- Control: R = 1 con 250.000 reproduce las 2.400 corridas de A = 1 de `val_grilla`.
- Resultados: `resultados_aleatoriedad/20261130_reinicios_mejora/`.
