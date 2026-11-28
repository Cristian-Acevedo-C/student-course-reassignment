# Experimento 1: solo construccion, las 480. Baseline determinista vs azar en la fila y/o en la linea 9.
import sys, os, glob, json, random
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import h
CARP = os.path.expanduser("~/w/zip/student-course-reassignment-main/instancias")
SEM = 10
def una(ruta):
    I = h.cargar(ruta); n = I["n"]
    out = dict(nombre=I["nombre"], L=I["L"], P=I["P"], C=I["C"], n=n, m=I["m"])
    R = h.construir(I, "cesion")
    out["det"] = dict(bloq=R["bloqueos"] > 0, ces=R["cesiones"], fo=R["sig"] and h.evaluar(I, R["sig"])[0] / I["m"], fallo=R["fallo"])
    for nom, pi_rnd, k in (("rnd", True, 1), ("g2", False, 2), ("g3", False, 3), ("rg2", True, 2)):
        res = []
        for s in range(1, SEM + 1):
            rng = random.Random(hash((I["nombre"], nom, s)) & 0xffffffff)
            pi = rng.sample(range(n), n) if pi_rnd else None
            R2 = h.construir(I, "cesion", pi=pi, k_grasp=k, rng=rng)
            res.append(dict(bloq=R2["bloqueos"] > 0, ces=R2["cesiones"], fallo=R2["fallo"],
                            fo=(h.evaluar(I, R2["sig"])[0] / I["m"]) if R2["sig"] else None))
        out[nom] = res
    return out
if __name__ == "__main__":
    rutas = sorted(glob.glob(os.path.join(CARP, "c_n_*.txt")))
    with Pool(2) as p: todo = p.map(una, rutas, chunksize=4)
    json.dump(todo, open(os.path.expanduser("~/w/exp1.json"), "w"))
    print("listo", len(todo))
