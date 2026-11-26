"""Instance-level estimands, stratified paired intervals and vector figures."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import binomtest

BY = ["instance","L","P","C","method","A","budget"]


def bootstrap(values, groups, rng, draws):
    # Resample entire instances inside L/P/C strata; sum to keep original weights.
    totals = np.zeros(draws)
    for group in np.unique(groups):
        sample = values[groups == group]
        totals += rng.choice(sample, (draws, len(sample)), replace=True).sum(axis=1)
    return np.quantile(totals/len(values), [.025,.975])


def holm(p):
    order = np.argsort(p)
    adj = np.minimum(1,np.maximum.accumulate(np.array(p)[order]*np.arange(len(p),0,-1)))
    out = np.zeros(len(p))
    out[order] = adj
    return out


def sign_p(v):
    wins, losses = np.sum(v > 1e-8), np.sum(v < -1e-8)
    return binomtest(int(wins),int(wins+losses)).pvalue if wins+losses else 1.


def success_advantage(frame, baseline, stage):
    # Primary policy outcome: success beats a failure; among successes lower FO wins.
    def compare(x,y):
        if bool(x.feasible) != bool(y.feasible):
            return int(x.feasible)-int(y.feasible)
        if not x.feasible:
            return 0
        return np.sign(round(y.fo-x.fo,8))
    if stage == 1:
        control = baseline.iloc[0]
        return np.mean([compare(row,control) for row in frame.itertuples()])
    baseline = baseline.set_index("rep")
    return np.mean([compare(row,baseline.loc[row.rep]) for row in frame.itertuples()])


def analyze(directory, draws):
    cfg = json.loads((directory/"manifest.json").read_text())
    data = pd.read_csv(directory/"individual.csv", dtype={"construction_seeds":str})
    keys = ["instance","method","A","budget","rep"]
    if data.duplicated(keys).any():
        raise ValueError("Repeated experimental key")
    for metric in ["fo","f1","T","gap_opt","gap_lb","F_academico","F_socioemocional","F_convivencia"]:
        if metric not in data:
            data[metric] = np.nan
    dest = directory/"analysis"
    dest.mkdir(exist_ok=True)
    grouped = data.groupby(BY,sort=True)
    summary = grouped.agg(runs=("rep","size"),successes=("feasible","sum"),success_rate=("feasible","mean"),
                          fo_mean=("fo","mean"),fo_best=("fo","min"),fo_median=("fo","median"),fo_sd=("fo","std"),
                          f1_mean=("f1","mean"),T_mean=("T","mean"),F_ac_mean=("F_academico","mean"),
                          F_se_mean=("F_socioemocional","mean"),F_cv_mean=("F_convivencia","mean"),
                          blocks=("blocks","mean"),block_rate=("blocks",lambda s:(s>0).mean()),
                          transfers=("transfers","mean"),cpu_mean=("cpu_total","mean"),wall_mean=("wall_total","mean"),
                          cpu_sd=("cpu_total","std"),gap_opt_mean=("gap_opt","mean"),gap_lb_mean=("gap_lb","mean"),
                          n_opt=("gap_opt","count"),n_lb=("gap_lb","count")).reset_index()
    summary.to_csv(dest/"by_instance.csv",index=False)
    perf = ["success_rate","fo_mean","fo_best","fo_median","f1_mean","T_mean","blocks","transfers","cpu_mean","wall_mean"]
    for dim in [[],["L"],["P"],["C"]]:
        grouped_summary = summary.groupby(dim+["budget","method","A"])
        table = grouped_summary[perf].mean()
        table["instances"] = grouped_summary.size()
        table["instances_with_fo"] = grouped_summary.fo_mean.count()
        table.to_csv(dest/("table_"+("".join(dim) or "global")+".csv"))
    valid = data[data.feasible.eq(1)].sort_values(["fo","rep"])
    valid.drop_duplicates(BY).to_csv(dest/"best_assignments.csv",index=False)
    baseline = summary[summary.method.eq("D")].set_index(["instance","budget"])
    raw_base = {k:v for k,v in data[data.method.eq("D")].groupby(["instance","budget"])}
    rows = []
    for key, frame in data[~data.method.eq("D")].groupby(BY):
        instance,l,p,c,method,a,budget = key
        base = baseline.loc[(instance,budget)]
        rows.append(dict(instance=instance,stratum=f"{l}/{p}/{c}",method=method,A=a,budget=budget,
                         fo_conditional=frame.fo.mean()-base.fo_mean,success=frame.feasible.mean()-base.success_rate,
                         win_advantage=success_advantage(frame,raw_base[instance,budget],cfg["stage"])))
    pairs = pd.DataFrame(rows)
    if pairs.empty:
        return
    pairs.to_csv(dest/"paired_effects.csv",index=False)
    # Direct contrasts distinguish top-k semantics at identical stochastic budgets.
    direct = []
    if cfg["stage"] == 1:
        for k in (2,3):
            f = summary[summary.method.eq(f"F{k}")].set_index("instance")
            other = summary[summary.method.eq(f"K{k}")].set_index("instance")
            for name in f.index.intersection(other.index):
                x,y = f.loc[name],other.loc[name]
                direct.append(dict(instance=name,stratum=f"{x.L}/{x.P}/{x.C}",method=f"F{k}-K{k}",A=1,
                                   budget="construct",fo_conditional=x.fo_mean-y.fo_mean,
                                   success=x.success_rate-y.success_rate,fo_best=x.fo_best-y.fo_best))
    inference = pd.concat([pairs,pd.DataFrame(direct)],ignore_index=True)
    inference.to_csv(dest/"all_contrasts.csv",index=False)
    stats = []
    for (method,a,budget), f in inference.groupby(["method","A","budget"]):
        for outcome in [v for v in ["fo_conditional","success","win_advantage","fo_best"] if v in f]:
            valid = f.dropna(subset=[outcome])
            v = valid[outcome].to_numpy(float)
            if not len(v):
                continue
            lo,hi = bootstrap(v,valid.stratum.to_numpy(),np.random.default_rng(6124),draws)
            stats.append(dict(method=method,A=a,budget=budget,outcome=outcome,n=len(v),mean_delta=v.mean(),
                              median_delta=np.median(v),ci_low=lo,ci_high=hi,positive=(v>1e-8).sum(),
                              tie=(np.abs(v)<=1e-8).sum(),negative=(v < -1e-8).sum(),p_sign=sign_p(v)))
    stats = pd.DataFrame(stats)
    stats["p_holm"] = holm(stats.p_sign)
    if cfg["scope"]=="pilot":
        # Pilot sizes do not support confirmatory inference.
        stats[["ci_low","ci_high","p_sign","p_holm"]] = np.nan
    stats.to_csv(dest/"paired_statistics.csv",index=False)
    plt.rcParams.update({"font.size":9,"pdf.fonttype":42,"svg.fonttype":"none",
                         "axes.spines.right":False,"axes.spines.top":False})
    for budget, frame in pairs.groupby("budget"):
        qual = frame.groupby(["method","A"],sort=True).fo_conditional.mean()
        if cfg["stage"] == 1:
            fig, ax = plt.subplots(figsize=(6.2,3.6),layout="constrained")
            for y, ((method,a), avg) in enumerate(qual.items()):
                points = frame.loc[frame.method.eq(method),"fo_conditional"].dropna().values
                ax.scatter(points, np.full(len(points),y),alpha=.25,s=15,color="#26838b")
                ax.scatter(avg,y,marker="D",s=25,color="#103c60")
            ax.set_yticks(range(len(qual)),[m for m,_ in qual.index])
            ax.axvline(0,color="0.5",lw=.7)
            ax.set_xlabel("Diferencia de FO media respecto de D (menor es mejor)")
        else:
            fig, ax = plt.subplots(figsize=(6.2,3.6),layout="constrained")
            for method in frame.method.unique():
                q = qual.loc[method].sort_index()
                ax.plot([1,*q.index],[0,*q.values],marker="o",ms=3,label=method)
            ax.set_xscale("log",base=2)
            ax.set_xlabel("Arranques A")
            ax.set_ylabel("Diferencia de FO media respecto de D")
            ax.legend(frameon=False,ncol=2)
        ax.set_title(("Piloto técnico" if cfg["scope"]=="pilot" else "Campaña experimental")+f" · {budget}")
        for ext in ["pdf","svg"]:
            fig.savefig(dest/f"fo_{budget}.{ext}")
        plt.close(fig)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("directory",type=Path)
    ap.add_argument("--draws",default=10000,type=int)
    a = ap.parse_args()
    analyze(a.directory,a.draws)
