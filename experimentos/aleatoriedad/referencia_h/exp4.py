# Experimento 4: azar en el ORDEN DE LOS CURSOS dentro del turno (linea 5), y en la eleccion de cesion.
import sys, os, glob, json, random
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import h
CARP = os.path.expanduser("~/w/zip/student-course-reassignment-main/instancias")
SEM = 10
def una(ruta):
    I = h.cargar(ruta); n, m = I["n"], I["m"]
    out = dict(nombre=I["nombre"], L=I["L"], P=I["P"], n=n)
    R = h.construir(I, "cesion")
    out["det"] = dict(bloq=R["bloqueos"] > 0, ces=R["cesiones"], fo=h.evaluar(I, R["sig"])[0] / m)
    for nom, ca, cz, pr in (("cur", True, False, False), ("ces", False, True, False), ("cur_fila", True, False, True)):
        res = []
        for s in range(1, SEM + 1):
            rng = random.Random(hash((I["nombre"], nom, s)) & 0xffffffff)
            pi = rng.sample(range(n), n) if pr else None
            R2 = h.construir(I, "cesion", pi=pi, rng=rng, cursos_azar=ca, ces_azar=cz)
            res.append(dict(bloq=R2["bloqueos"] > 0, ces=R2["cesiones"], fallo=R2["fallo"],
                            fo=(h.evaluar(I, R2["sig"])[0] / m) if R2["sig"] else None))
        out[nom] = res
    return out
if __name__ == "__main__":
    rutas = sorted(glob.glob(os.path.join(CARP, "c_n_*.txt")))
    with Pool(2) as p: todo = p.map(una, rutas, chunksize=4)
    json.dump(todo, open(os.path.expanduser("~/w/exp4.json"), "w")); print("listo", len(todo))
