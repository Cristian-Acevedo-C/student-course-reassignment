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
