# Experimento de aleatoriedad en el constructivo

Implementación experimental independiente a partir de las reglas de noviembre, para la grilla TXT sintética. Construye desde cero. No lee testigos, ejecuta SCIP ni modifica el MILP. El módulo oficial de noviembre que produjo 535 cesiones en 323 instancias aún requiere identificación y comparación de trazas. El constructivo de octubre para warm starts es un antecedente distinto. La coincidencia en los pilotos permite reproducir esos controles particulares.

## Instalación y piloto local

Desde la raíz del repositorio, con Python 3.11 o superior y Git. El motor y el auditor usan solo la biblioteca estándar. Para las tablas y figuras, el entorno de referencia usa Python 3.11 o superior compatible con las ruedas de las versiones fijadas. En Windows usar la ruta del intérprete del entorno al invocar los comandos.

```bash
python src/validar_repositorio.py
python -m unittest discover -s experimentos/aleatoriedad -p 'test_experiment.py' -v
python experimentos/aleatoriedad/run.py corridas/piloto_construccion --workers 4
python -m pip install -r experimentos/aleatoriedad/analysis-requirements.txt
python experimentos/aleatoriedad/analyze.py corridas/piloto_construccion
```

El piloto por defecto usa cuatro instancias, dos semillas por brazo aleatorio y una corrida de D. Se pueden pasar nombres sin extensión con `--instances`. Para verificar las 100 repeticiones en una instancia se puede especificar `--instances c_n_9_l_3_s_4_i_0 --reps 100`. Una salida distinta conserva el primer piloto. `--scope grid` habilita las 480 y usa 100 repeticiones aleatorias en etapa 1. La grilla completa produce 336.480 filas. No está ejecutada por defecto.

| Método | Construcción |
|---|---|
| D | Mejor candidato admisible por demanda, afinidad, ajuste local y popularidad, con desempate por F. |
| F2/F3 | Ventana de los primeros dos/tres de F global; sorteo entre quienes pasan las guardas. Ventana vacía de admisibles deja pasar el turno del curso. |
| K2/K3 | Sorteo entre los primeros dos/tres de todos los admisibles ordenados por la clave del curso. |
| courses | Nuevo orden de cursos en cada turno. |
| ties | Permutar solo desempates finales de F, una vez por construcción. |
| both | Permutar cursos y desempates de F. |

Si un turno entero no progresa, se intenta una cesión a otro destino. El primer pendiente con cesión factible minimiza la FO parcial sobre sus triples; los índices desempatan. Si no existe, la corrida registra fallo. Las preferencias se puntúan como blandas. Se usa aritmética entera escalada por C para ordenar y certificar. El auditor recompone cobertura, restricciones y las tres dispersiones desde la asignación. Una infracción estructural interrumpe la ejecución y no se registra como fallo ordinario. El indicador window_skips cuenta visitas con algún admisible fuera de la ventana.

## Arranques y mejora

```bash
python experimentos/aleatoriedad/run.py corridas/piloto_mejora --stage 2 --methods courses ties both --starts 1 2 4 --work 1000 --seconds 0.5 --workers 4
python experimentos/aleatoriedad/analyze.py corridas/piloto_mejora
```

Con `--scope grid --stage 2` se consideran 1, 2, 4, 6, 10, 20, 50 y 100 arranques y 5 bancos. Todos incluyen D en la primera posición. A=1 se computa una vez por presupuesto y repetición. Los candidatos aleatorios forman prefijos anidados para cada método y banco. En cada grupo se conserva el de menor FO con primer índice en empate. Se aplica una única mejora. Cada prefijo se vuelve a ejecutar para medir su coste propio. Los dos presupuestos se pueden seleccionar con `--budgets work` o `--budgets cpu`.

- **work**. La mejora dispone del mismo número de unidades de búsqueda, por defecto 250.000. Un intercambio cuesta una unidad y uno doble dos, aun si se rechaza. Se acepta descenso o movimiento lateral factible. Un doble que excedería el tope no se inicia. El coste de construir se informa aparte y en el total.
- **cpu**. Tiempo de CPU de un proceso desde el inicio de la primera construcción, incluida la auditoría de candidatos. El remanente queda para la mejora, también en D. El control es cooperativo; se revisa el reloj durante turnos, cesión y movimientos. El coste indivisible y la auditoría de salida pueden exceder ligeramente el límite. Se registra overrun_cpu. Medir en el mismo hardware y examinar su magnitud; un presupuesto que impida terminar D no sirve para comparar calidad condicional. Lectura común, escritura y consolidación quedan fuera del reloj. Un resultado cronometrado puede cambiar entre máquinas aunque las semillas coincidan.
- **Semillas**. SHA-256 de campos serializados de forma estable. Construcción por instancia, método, banco e índice; mejora común a las alternativas de una instancia/banco e independiente de construcción. Los dos presupuestos comparten las mismas semillas. Para reproducción exacta con trabajo fijo usar las mismas versiones. Una asignación se almacena con sus IDs originales de estudiante y el curso destino.

## Guacolda-Leftraru y reanudación

Usar un checkout visible desde los nodos y ejecutar desde la raíz. Los scripts crean un array por instancia, una CPU por tarea y un trabajo dependiente para consolidar. El encolado es explícito. La cuenta, partición, horas y concurrencia se fijan según la asignación del usuario y los tiempos del piloto. El piloto del clúster puede iniciarse así:

```bash
PARTITION=main CONCURRENCY=4 bash experimentos/aleatoriedad/submit.sh corridas/hpc_piloto --scope pilot
```

Se puede exportar PYTHON con la ruta absoluta del entorno. WALLTIME, ACCOUNT y CONCURRENCY son opcionales. El piloto usa 4 índices, la grilla 480. Para la segunda etapa grande, dimensionar por método, número de bancos y A; usar `--methods`, `--instances` y carpetas de salida independientes si se necesitan lotes menores. Dimensionar también la memoria/tiempo del trabajo de consolidación según el piloto. Documentación del clúster: https://wiki.nlhpc.cl/Sumario.

Cada instancia tiene su propio SQLite. Cada corrida completa se confirma en una transacción con clave única. Un proceso interrumpido repite como máximo la corrida en curso para esa instancia. Reenviar el mismo array con los mismos parámetros reanuda las claves faltantes. El manifiesto vincula el directorio a datos, semillas, parámetros, versión Python, commit y hashes de implementación. Los nodos escriben SO, CPU, afinidad, paquetes y datos SLURM en host-*.json. En modo local se consolida al acabar. También puede ejecutarse:

```bash
python experimentos/aleatoriedad/run.py corridas/hpc_piloto --consolidate
```

La consolidación exige todas las claves previstas y publica individual.csv por reemplazo atómico. Incluye asignación, FO, f1, T, F por criterio, mejor origen del arranque, contadores, tiempos, cotas y certificado. Un fallo conserva su fila y deja FO vacía. Los contadores de etapa II acumulan intentos de construcción, incluidos los fallidos. Los archivos de salida contienen identificadores sintéticos de estudiantes; las muestras del repositorio corresponden a esta grilla.

## Referencias exactas y análisis

scip.csv agrupa mejores cotas inferiores y superiores compatibles tras auditar 124 asignaciones sobre 54 instancias. Los commits fuente están fijados en history.py. Para regenerarlo desde un clon con ese historial:

```bash
python experimentos/aleatoriedad/history.py corridas/referencias_recalculadas.csv
```

Para las entradas sin SCIP se usa la cota aritmética de T. Se guardan diferencias absolutas y porcentajes con respecto al óptimo documentado, al primal y a la cota inferior, con denominador igual al valor absoluto de referencia. Una mejora frente a un primal puede producir signo negativo. Los valores porcentuales con denominador cero se dejan vacíos.

analyze.py genera tablas por instancia, globales y por L/P/C, asignaciones ganadoras, contrastes y figuras vectoriales en PDF/SVG. La unidad de análisis es la instancia; la FO es condicional a una solución factible. Las tasas incluyen fallos. Las tablas de promedios dan igual peso a las instancias con datos y reportan cobertura. Los contrastes directos F2–K2 y F3–K3 comparan políticas con igual número de intentos. En la comparación con D, win_advantage es P(victoria)−P(derrota), con prioridad a factibilidad. La etapa II empareja también por banco. Se incluyen diferencias de media y mediana, IC bootstrap estratificado por L/P/C, prueba de signos bilateral y Holm conjunto por campaña. El piloto suprime IC y p-valores. Los IC son marginales y se interpretan para el generador sintético. Cuando una celda no tiene casos evaluables, revisar la cobertura antes de interpretar los contrastes. No combinar pilotos y campañas como observaciones independientes.

Para aceptar los resultados como evidencia del algoritmo del equipo falta cotejar la versión oficial de noviembre, sus asignaciones y trazas. También falta ejecutar el piloto en un nodo real del NLHPC. Los límites del piloto sirven para verificar el mecanismo y no para elegir el mejor A.
