# Código de referencia: aleatoriedad en el constructivo

Reimplementación del pseudocódigo usada para medir las propuestas del documento
"Aleatoriedad en el constructivo". NO es el código oficial del trabajo: sirve
para contrastar, no para reemplazarlo.

## Archivos

- `h.py` — el módulo. Funciones principales:
  - `cargar(ruta)` — lee una instancia `c_n_{L}_l_{P}_s_{C}_i_{rep}.txt`.
  - `evaluar(I, sig)` → `(FO*m, f1, T*m, [F_k*m], sin_companero)`.
    Aritmética entera escalada por m = |C| para evitar fracciones.
  - `violaciones(I, sig)` — auditor independiente de factibilidad.
  - `cota_m(I)` — cota inferior lb_T escalada.
  - `Estado` — asignación parcial con `poner`, `sacar`, `puede(i,c)`,
    `tupla(i,c)` (la clave lexicográfica) y `fo_parcial`.
  - `construir(I, bloqueo="cesion", pi=None, k_grasp=1, rng=None,
     cursos_azar=False, ces_azar=False)` — Algoritmo 1.
  - `mejorar(I, sig0, semilla, presupuesto, pares=True)` — Algoritmo 2b.

- `exp1.py` .. `exp5.py` — los experimentos que produjeron las tablas del
  documento. Cada uno escribe un JSON con una fila por corrida.

## Dónde está la aleatoriedad

En `construir`, dentro del bucle de turnos:

    orden_c = list(range(m))
    if cursos_azar: rng.shuffle(orden_c)
    for c in orden_c:

El shuffle va DENTRO del bucle de turnos (se re-sortea cada turno).

## Cómo correr

    python3 -I exp1.py <carpeta_de_instancias>

Requiere las 480 instancias en `instancias/`.

## Controles que debe reproducir

- 324 instancias bloquean con el orden determinista.
- 538 cesiones en total.
- FO media al salir del constructivo: 25,75.
- c_n_9_l_3_s_4_i_0 con semilla 1 y 250 000 intentos: FO 7,
  9 mejoras aceptadas, 248 movimientos laterales.

Si alguno de estos no calza, el módulo y el pseudocódigo divergieron.
