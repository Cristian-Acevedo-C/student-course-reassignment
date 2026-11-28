# Experimento 2: a igual presupuesto total, que baja mas la FO final.
#  A = lo actual: construir determinista + mejorar todo el presupuesto
#  B = reinicios de la MEJORA desde la misma construccion (lo que midio la auditoria)
#  C = reconstruir con fila al azar + mejorar, R veces, quedarse con la mejor   <-- la idea
#  D = reconstruir con azar en la linea 9 (k=2) + mejorar, R veces
import sys, os, glob, json, random, time
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import h
CARP = os.path.expanduser("~/w/zip/student-course-reassignment-main/instancias")
PRES = 50000; R = 5; SEMILLAS = (1, 2)
def una(ruta):
    I = h.cargar(ruta); n, m = I["n"], I["m"]
    base = h.construir(I, "cesion")
    out = dict(nombre=I["nombre"], L=I["L"], P=I["P"], C=I["C"], n=n, lb=h.cota_m(I) / m,
               fo0=h.evaluar(I, base["sig"])[0] / m, ces0=base["cesiones"], bloq0=base["bloqueos"] > 0, res={})
    t0 = time.time()
    for s in SEMILLAS:
        r = {}
        M = h.mejorar(I, base["sig"], s, PRES)
        r["A"] = dict(fo=M["fo_m"] / m, cert=M["cert"])
        mejor = None
        for q in range(R):
            M2 = h.mejorar(I, base["sig"], s * 100 + q, PRES // R)
            v = (M2["fo_m"], M2["cert"])
            if mejor is None or v[0] < mejor[0]: mejor = v
        r["B"] = dict(fo=mejor[0] / m, cert=mejor[1])
        for nom, pi_rnd, k in (("C", True, 1), ("D", False, 2)):
            mejor = None; ces = 0; bl = 0
            for q in range(R):
                rng = random.Random(hash((I["nombre"], nom, s, q)) & 0xffffffff)
                pi = rng.sample(range(n), n) if pi_rnd else None
                Rc = h.construir(I, "cesion", pi=pi, k_grasp=k, rng=rng)
                if Rc["fallo"]: continue
                ces += Rc["cesiones"]; bl += 1 if Rc["bloqueos"] else 0
                M3 = h.mejorar(I, Rc["sig"], s * 100 + q, PRES // R)
                v = (M3["fo_m"], M3["cert"])
                if mejor is None or v[0] < mejor[0]: mejor = v
            r[nom] = dict(fo=mejor[0] / m, cert=mejor[1], ces=ces, bloq=bl)
        out["res"][s] = r
    out["seg"] = time.time() - t0
    return out
if __name__ == "__main__":
    P = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    rutas = sorted(glob.glob(os.path.join(CARP, "c_n_*_l_%d_s_*.txt" % P)))
    print("instancias:", len(rutas), flush=True)
    with Pool(2) as p: todo = p.map(una, rutas, chunksize=2)
    json.dump(todo, open(os.path.expanduser("~/w/exp2_P%d.json" % P), "w"))
    print("listo", len(todo))
