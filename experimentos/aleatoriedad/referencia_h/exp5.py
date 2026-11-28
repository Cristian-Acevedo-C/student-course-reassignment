# Experimento 5: mejor de 6 construcciones con azar en los cursos, mejora con presupuesto completo.
import sys, os, glob, json, random
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import h
CARP = os.path.expanduser("~/w/zip/student-course-reassignment-main/instancias")
PRES = 50000; R = 5; SEMILLAS = (1, 2)
def una(ruta):
    I = h.cargar(ruta); n, m = I["n"], I["m"]
    base = h.construir(I, "cesion")
    confs = {}
    for nom, ca, pr in (("G", True, False), ("H", True, True)):
        cand = [dict(sig=base["sig"], fo=h.evaluar(I, base["sig"])[0] / m, ces=base["cesiones"])]
        for q in range(R):
            rng = random.Random(hash((I["nombre"], nom, q)) & 0xffffffff)
            pi = rng.sample(range(n), n) if pr else None
            Rc = h.construir(I, "cesion", pi=pi, rng=rng, cursos_azar=ca)
            if Rc["fallo"]: continue
            cand.append(dict(sig=Rc["sig"], fo=h.evaluar(I, Rc["sig"])[0] / m, ces=Rc["cesiones"]))
        confs[nom] = min(cand, key=lambda x: x["fo"])
    out = dict(nombre=I["nombre"], L=I["L"], n=n, fo0=h.evaluar(I, base["sig"])[0] / m,
               fo0G=confs["G"]["fo"], fo0H=confs["H"]["fo"], res={})
    for s in SEMILLAS:
        r = {"A": h.mejorar(I, base["sig"], s, PRES)["fo_m"] / m}
        for nom in ("G", "H"):
            M = h.mejorar(I, confs[nom]["sig"], s, PRES); r[nom] = M["fo_m"] / m; r[nom + "c"] = M["cert"]
        out["res"][s] = r
    return out
if __name__ == "__main__":
    rutas = sorted(glob.glob(os.path.join(CARP, "c_n_*_l_3_s_*.txt")))
    with Pool(2) as p: todo = p.map(una, rutas, chunksize=2)
    json.dump(todo, open(os.path.expanduser("~/w/exp5.json"), "w")); print("listo", len(todo))
