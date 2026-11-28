# -*- coding: utf-8 -*-
"""Constructivo + mejora, version compacta y entera (todo multiplicado por m para evitar fracciones)."""
import random
from pathlib import Path

def cargar(ruta):
    sec, act = {}, None
    for ln in Path(ruta).read_text(encoding="utf-8").splitlines():
        s = ln.strip()
        if not s or s.startswith("#"): continue
        if s.startswith("[") and s.endswith("]"): act = s[1:-1]; sec[act] = []; continue
        if act is not None: sec[act].append(s)
    kv = lambda n: dict(x.split("=", 1) for x in sec.get(n, []) if "=" in x)
    cab = kv("INSTANCIA")
    U = [int(s.split(";")[1]) for s in sec["CURSOS_NUEVOS"][1:]]
    gi = kv("BALANCE_GENERO"); oi = kv("CURSOS_ORIGEN")
    onames = [x.strip() for x in oi["cursos_origen"].split(",")]
    alpha = [int(oi["minimo_" + x]) for x in onames]
    orig, gen, lev = [], [], []
    for s in sec["ESTUDIANTES"][1:]:
        e, og, ge, a, b, c = s.split(";")
        orig.append(onames.index(og)); gen.append("FM".index(ge)); lev.append([int(a) - 1, int(b) - 1, int(c) - 1])
    n = len(orig); m = len(U)
    pref = [[] for _ in range(n)]
    for s in sec["PREFERENCIAS"][1:]:
        f = s.split(";"); pref[int(f[0]) - 1] = [int(x) - 1 for x in f[1:] if x]
    seps = []
    for s in sec.get("SEPARACIONES", [])[1:]:
        a, b = s.split(";"); seps.append(tuple(sorted((int(a) - 1, int(b) - 1))))
    I = dict(n=n, m=m, U=U, o=orig, g=gen, lev=lev, pref=pref, seps=sorted(seps), delta=int(gi["diferencia_maxima"]),
             alpha=alpha, nO=len(alpha), nombre=cab["nombre"], L=int(cab["L"]), P=int(cab["P"]), C=m)
    I["sep"] = [set() for _ in range(n)]
    for a, b in I["seps"]: I["sep"][a].add(b); I["sep"][b].add(a)
    I["nom"] = [[u for u in range(n) if i in pref[u]] for i in range(n)]
    I["pop"] = [len(x) for x in I["nom"]]
    I["tot"] = [[sum(1 for i in range(n) if lev[i][k] == l) for l in range(3)] for k in range(3)]
    return I

def evaluar(I, sig):
    """Devuelve (FO*m, f1, T*m, [F_k*m], sin_preferido)."""
    n, m = I["n"], I["m"]
    sin = [i for i in range(n) if not any(sig[j] == sig[i] for j in I["pref"][i])]
    mF = []
    for k in range(3):
        cnt = [[0] * 3 for _ in range(m)]
        for i in range(n): cnt[sig[i]][I["lev"][i][k]] += 1
        mF.append(sum(abs(m * cnt[c][l] - I["tot"][k][l]) for c in range(m) for l in range(3)))
    return m * len(sin) + max(mF), len(sin), max(mF), mF, sin

def violaciones(I, sig):
    n, m = I["n"], I["m"]; v = []
    for c in range(m):
        if sum(1 for x in sig if x == c) > I["U"][c]: v.append("capacidad c%d" % (c + 1))
    for a, b in I["seps"]:
        if sig[a] == sig[b]: v.append("separacion E%d-E%d" % (a + 1, b + 1))
    for gg in range(2):
        cu = [sum(1 for i in range(n) if sig[i] == c and I["g"][i] == gg) for c in range(m)]
        if max(cu) - min(cu) > I["delta"]: v.append("genero %s %s" % ("FM"[gg], cu))
    for oo in range(I["nO"]):
        for c in range(m):
            if sum(1 for i in range(n) if sig[i] == c and I["o"][i] == oo) < I["alpha"][oo]:
                v.append("origen O%d en c%d" % (oo + 1, c + 1))
    return v

def cota_m(I):
    m = I["m"]
    return max(sum(2 * (t % m) * (m - t % m) for t in f) for f in I["tot"])

class Estado:
    def __init__(self, I):
        self.I = I; n, m = I["n"], I["m"]
        self.sig = [-1] * n; self.S = [set() for _ in range(m)]
        self.ng = [[0, 0] for _ in range(m)]
        self.no = [[0] * I["nO"] for _ in range(m)]
        self.cnt = [[[0] * 3 for _ in range(m)] for _ in range(3)]
        self.r = [sum(1 for i in range(n) if I["o"][i] == o) for o in range(I["nO"])]
    def poner(self, i, c):
        I = self.I; self.sig[i] = c; self.S[c].add(i)
        self.ng[c][I["g"][i]] += 1; self.no[c][I["o"][i]] += 1; self.r[I["o"][i]] -= 1
        for k in range(3): self.cnt[k][c][I["lev"][i][k]] += 1
    def sacar(self, i):
        I = self.I; c = self.sig[i]; self.S[c].discard(i); self.sig[i] = -1
        self.ng[c][I["g"][i]] -= 1; self.no[c][I["o"][i]] -= 1; self.r[I["o"][i]] += 1
        for k in range(3): self.cnt[k][c][I["lev"][i][k]] -= 1
    def puede(self, i, c):
        I = self.I
        if self.sig[i] != -1 or len(self.S[c]) >= I["U"][c]: return False
        if I["sep"][i] & self.S[c]: return False
        g = I["g"][i]
        if self.ng[c][g] + 1 - min(self.ng[x][g] for x in range(I["m"])) > I["delta"]: return False
        o = I["o"][i]
        if self.r[o] - 1 < sum(max(0, I["alpha"][o] - self.no[x][o] - (1 if x == c else 0)) for x in range(I["m"])): return False
        if I["U"][c] - len(self.S[c]) - 1 < sum(max(0, I["alpha"][o2] - self.no[c][o2] - (1 if o2 == o else 0)) for o2 in range(I["nO"])): return False
        return True
    def tupla(self, i, c):
        I = self.I; m = I["m"]
        dem = sum(1 for u in self.S[c] if i in I["pref"][u] and not (set(I["pref"][u]) & self.S[c]))
        afi = sum(1 for j in I["pref"][i] if j in self.S[c])
        aju = 0
        for k in range(3):
            l = I["lev"][i][k]; t = I["tot"][k][l]; nn = self.cnt[k][c][l]
            aju += abs(m * nn - t) - abs(m * (nn + 1) - t)
        return (dem, afi, aju, I["pop"][i])
    def fo_parcial(self):
        I = self.I; m = I["m"]
        sin = sum(1 for i in range(I["n"]) if self.sig[i] >= 0 and not (set(I["pref"][i]) & self.S[self.sig[i]]))
        mF = [sum(abs(m * self.cnt[k][c][l] - I["tot"][k][l]) for c in range(m) for l in range(3)) for k in range(3)]
        return m * sin + max(mF)

def construir(I, bloqueo="cesion", pi=None, k_grasp=1, rng=None, cursos_azar=False, ces_azar=False):
    """pi: orden de desempate de la fila (None = indice). k_grasp: 1 = linea 9 original;
    k>1 = elige al azar entre los k mejores candidatos."""
    n, m = I["n"], I["m"]
    key = (lambda i: (-I["pop"][i], -len(I["sep"][i]), i)) if pi is None else (lambda i: (-I["pop"][i], -len(I["sep"][i]), pi[i]))
    F = sorted(range(n), key=key)
    E = Estado(I); R = dict(cesiones=0, forzados=0, fallo=False, bloqueos=0, turnos=0)
    turno = 0
    while F:
        turno += 1; progreso = False
        orden_c = list(range(m))
        if cursos_azar: rng.shuffle(orden_c)
        for c in orden_c:
            if len(E.S[c]) >= I["U"][c]: continue
            K = [i for i in F if E.puede(i, c)]
            if not K: continue
            orden = sorted(((E.tupla(i, c), -p, i) for p, i in enumerate(K)), reverse=True)
            if k_grasp > 1 and len(orden) > 1:
                gan = orden[rng.randrange(min(k_grasp, len(orden)))][2]
            else:
                gan = orden[0][2]
            E.poner(gan, c); F.remove(gan); progreso = True
        if progreso: continue
        R["bloqueos"] += 1
        if bloqueo == "forzado":
            for i in list(F):
                con = [c for c in range(m) if len(E.S[c]) < I["U"][c]]
                lim = [c for c in con if not (I["sep"][i] & E.S[c])]
                c = min(lim or con, key=lambda c: (len(E.S[c]), c))
                E.poner(i, c); F.remove(i); R["forzados"] += 1
            break
        hecho = False
        for i in list(F):
            mejor = None
            for c in range(m):
                for j in sorted(E.S[c]):
                    E.sacar(j)
                    if E.puede(i, c):
                        E.poner(i, c)
                        for c2 in range(m):
                            if c2 != c and E.puede(j, c2):
                                E.poner(j, c2)
                                v = (E.fo_parcial(), rng.random() if ces_azar else 0, c, j, c2)
                                if mejor is None or v < mejor: mejor = v
                                E.sacar(j)
                        E.sacar(i)
                    E.poner(j, c)
            if mejor is not None:
                _, _, c, j, c2 = mejor
                E.sacar(j); E.poner(i, c); E.poner(j, c2); F.remove(i)
                R["cesiones"] += 1; hecho = True; break
        if not hecho: R["fallo"] = True; break
    R["turnos"] = turno
    R["sig"] = None if R["fallo"] else list(E.sig)
    return R

def mejorar(I, sig0, semilla, presupuesto, pares=True):
    """Algoritmo 2b. pares=False -> las 9 lineas del 29-oct."""
    rng = random.Random(semilla); n, m = I["n"], I["m"]
    sig = list(sig0); lbm = cota_m(I)
    cnt = [[[0] * 3 for _ in range(m)] for _ in range(3)]
    no = [[0] * I["nO"] for _ in range(m)]
    S = [set() for _ in range(m)]
    for i, c in enumerate(sig):
        S[c].add(i); no[c][I["o"][i]] += 1
        for k in range(3): cnt[k][c][I["lev"][i][k]] += 1
    mF = [sum(abs(m * cnt[k][c][l] - I["tot"][k][l]) for c in range(m) for l in range(3)) for k in range(3)]
    cub = [any(sig[j] == sig[i] for j in I["pref"][i]) for i in range(n)]
    f1 = sum(1 for x in cub if not x)
    mismo = [[i for i in range(n) if I["g"][i] == g] for g in range(2)]
    vinc = [sorted(set(I["pref"][i]) | set(I["nom"][i])) for i in range(n)]
    p_par = 0.5 if (pares and I["U"][0] <= 18) else 0.0
    def mover(i, b):
        a = sig[i]
        for k in range(3):
            l = I["lev"][i][k]; t = I["tot"][k][l]
            mF[k] -= abs(m * cnt[k][a][l] - t) + abs(m * cnt[k][b][l] - t)
            cnt[k][a][l] -= 1; cnt[k][b][l] += 1
            mF[k] += abs(m * cnt[k][a][l] - t) + abs(m * cnt[k][b][l] - t)
        no[a][I["o"][i]] -= 1; no[b][I["o"][i]] += 1
        S[a].discard(i); S[b].add(i); sig[i] = b
    def recubrir(movidos):
        nonlocal f1
        toca = set(movidos)
        for i in movidos: toca.update(I["nom"][i])
        for u in toca:
            v = any(sig[j] == sig[u] for j in I["pref"][u])
            if v != cub[u]: f1 += -1 if v else 1; cub[u] = v
    gastado = 0; mejoras = 0; laterales = 0; ultima = 0
    parada = "presupuesto"
    while gastado < presupuesto:
        if f1 == 0 and max(mF) == lbm: parada = "cota"; break
        par = p_par > 0 and rng.random() < p_par
        gastado += 2 if par else 1
        if par:
            i = rng.randrange(n); a = sig[i]
            ks = [k for k in vinc[i] if sig[k] == a]
            if not ks: continue
            kk = rng.choice(ks)
            j = rng.choice([x for x in mismo[I["g"][i]] if x != i]); b = sig[j]
            if b == a: continue
            ls = [x for x in S[b] if I["g"][x] == I["g"][kk] and x != j]
            if not ls: continue
            l = rng.choice(sorted(ls))
            movs = [(i, b), (kk, b), (j, a), (l, a)]
        else:
            i = rng.randrange(n)
            j = rng.choice([x for x in mismo[I["g"][i]] if x != i])
            a, b = sig[i], sig[j]
            if a == b: continue
            movs = [(i, b), (j, a)]
        antes = m * f1 + max(mF); und = [(x, sig[x]) for x, _ in movs]
        for x, d in movs: mover(x, d)
        recubrir([x for x, _ in movs])
        mal = any(I["sep"][x] & S[sig[x]] for x, _ in movs) or any(no[c][o] < I["alpha"][o] for c in (a, b) for o in range(I["nO"]))
        nueva = m * f1 + max(mF)
        if mal or nueva > antes:
            for x, d in und: mover(x, d)
            recubrir([x for x, _ in und])
        else:
            if nueva < antes: mejoras += 1; ultima = gastado
            else: laterales += 1
    return dict(sig=sig, fo_m=m * f1 + max(mF), f1=f1, T_m=max(mF), parada=parada, intentos=gastado,
                mejoras=mejoras, laterales=laterales, ultima=ultima, cert=(f1 == 0 and max(mF) == lbm))
