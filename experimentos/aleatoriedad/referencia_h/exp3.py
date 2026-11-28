# Experimento 3: construir varias veces (barato) y dar el presupuesto COMPLETO a la mejor construccion.
import sys, os, glob, json, random, time
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import h
CARP = os.path.expanduser("~/w/zip/student-course-reassignment-main/instancias")
PRES = 50000; R = 5; SEMILLAS = (1, 2)
def una(ruta):
    I = h.cargar(ruta); n, m = I["n"], I["m"]
    t0 = time.time()
    base = h.construir(I, "cesion")
    cand = [dict(sig=base["sig"], fo=h.evaluar(I, base["sig"])[0] / m, bloq=base["bloqueos"] > 0, ces=base["cesiones"], quien="det")]
    for q in range(R):
        rng = random.Random(hash((I["nombre"], "E", q)) & 0xffffffff)
        Rc = h.construir(I, "cesion", pi=rng.sample(range(n), n), rng=rng)
        if Rc["fallo"]: continue
        cand.append(dict(sig=Rc["sig"], fo=h.evaluar(I, Rc["sig"])[0] / m, bloq=Rc["bloqueos"] > 0, ces=Rc["cesiones"], quien="rnd%d" % q))
    tc = time.time() - t0
    porfo = min(cand, key=lambda x: x["fo"])
    porbl = min(cand, key=lambda x: (x["ces"], x["fo"]))
    out = dict(nombre=I["nombre"], L=I["L"], P=I["P"], n=n, fo0=cand[0]["fo"], ces0=cand[0]["ces"], bloq0=cand[0]["bloq"],
               fo0_mejor=porfo["fo"], fo0_porbl=porbl["fo"], ces_porbl=porbl["ces"], seg_constr=tc,
               quien_fo=porfo["quien"], quien_bl=porbl["quien"], todos0=[c["fo"] for c in cand], res={})
    for s in SEMILLAS:
        r = {}
        for nom, c in (("A", cand[0]), ("E", porfo), ("F", porbl)):
            t = time.time(); M = h.mejorar(I, c["sig"], s, PRES)
            r[nom] = dict(fo=M["fo_m"] / m, cert=M["cert"], seg=time.time() - t)
        # y cuanto da cada construccion por separado, para ver si el punto de partida predice
        r["todas"] = [h.mejorar(I, c["sig"], s, PRES)["fo_m"] / m for c in cand]
        out["res"][s] = r
    return out
if __name__ == "__main__":
    P = int(sys.argv[1])
    rutas = sorted(glob.glob(os.path.join(CARP, "c_n_*_l_%d_s_*.txt" % P)))
    print("instancias:", len(rutas), flush=True)
    with Pool(2) as p: todo = p.map(una, rutas, chunksize=2)
    json.dump(todo, open(os.path.expanduser("~/w/exp3_P%d.json" % P), "w"))
    print("listo")
