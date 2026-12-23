"""Run from the project root with python -m src.ml.pipeline."""
import gzip
import json
import os
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from threadpoolctl import threadpool_limits
from .features import load_data, showcase
from .models import fit_a, fit_b

SCENARIOS = {"Conservative":[1,2,250],"Base":[3,5,500],"Optimistic":[6,7,700]}


def economics(rate,tip,cpm):
    # USD except where noted. Illustrative FX of RM 4 per USD.
    tips = 10*rate*tip
    board = 10*rate*.5*45/4
    match = min(200,.4*cpm)/4
    fees = .03*(tips+board)+.3*15*rate
    return dict(tips=tips,board=board,match=match,gross=tips+board+match,
                fees=fees,care=.9*(tips+board)+match,margin=.1*(tips+board)-fees)


def charts(folder,info,a,b):
    green,orange,ink = "#007661","#c94f25","#193833"
    plt.rcParams.update({"font.size":10,"axes.spines.top":False,"axes.spines.right":False,
                         "axes.edgecolor":"#ccd5d0","text.color":ink,"axes.labelcolor":ink,
                         "xtick.color":ink,"ytick.color":ink,"axes.titleweight":"bold"})

    def canvas(title,caption,**kwargs):
        fig,axes = plt.subplots(1,2,figsize=(12,5.8),**kwargs)
        fig.subplots_adjust(wspace=.55,left=.14,right=.95,top=.73,bottom=.15)
        fig.text(.055,.89,title,fontsize=19,weight="bold")
        fig.text(.055,.81,caption,fontsize=11,color="#49645e")
        return fig,axes

    def save(fig,name):
        fig.savefig(folder/(name+".png"),dpi=200,facecolor="white")
        plt.close(fig)

    source = f"PetFinder Adoption   /   {info['adoption_rows']:,} listings   /   5 rescuer-separated folds"
    fig,axes = canvas("01   Who might still be waiting at day 90?",source+"   /   Dashed lines mark chance")
    for ax,metric in zip(axes,["roc_auc","pr_auc_ap"]):
        data = [v[metric] for v in a["comparison"].values()]
        bars = ax.barh(["Shelter rule","Logistic","Logistic + Platt","Forest","HistGB"],data,
                       color=[ink,ink,green,ink,ink],height=.55)
        ax.bar_label(bars,fmt="%.4f",padding=5)
        ax.invert_yaxis()
        ax.set_xlim(0,.94 if metric=="roc_auc" else .75)
        ax.set_xlabel("ROC AUC" if metric=="roc_auc" else "Average precision")
        ax.axvline(.5 if metric=="roc_auc" else a["prevalence"],ls="--",color=orange)
    save(fig,"model_comparison_cv")

    m = a["comparison"]["Logistic + Platt"]
    fig,(l,r) = canvas("02   Where does the visibility model miss?",
                       f"Out-of-fold logistic + Platt   /   ECE {m['ece']:.4f}   /   Brier {m['brier']:.4f}   /   Orange indicates overprediction")
    n,x,y = np.array(m["reliability"]).T
    l.plot([0,1],[0,1],ls="--",color=ink)
    l.plot(x,y,color=green)
    l.scatter(x,y,s=15+np.sqrt(n)*2,color=green)
    l.set(xlabel="Mean predicted risk",ylabel="Observed long-stay rate",xlim=(0,1),ylim=(0,1))
    l.text(.05,.92,"Dot size reflects bin count",transform=l.transAxes,fontsize=9)
    keys = list(a["subgroups"])[:13]
    gaps = np.array([a["subgroups"][k]["gap"] for k in keys])*100
    r.barh(keys,gaps,color=np.where(gaps>=0,orange,green))
    r.invert_yaxis()
    r.set_xlabel("Predicted minus observed (percentage points)")
    r.axvline(0,color=ink,lw=.8)
    save(fig,"calibration_and_error_analysis")

    fig,axes = canvas("03   Photo annotations barely change the forecast",
                      f"Pawpularity   /   {info['photo_rows']:,} labeled images   /   12 flags, no pixels   /   5 stratified folds   /   Lower is better")
    for ax,metric in zip(axes,["rmse","mae"]):
        values = [entry[metric] for entry in b["comparison"].values()]
        bars = ax.barh(["Train mean","Ridge","Forest","HistGB"],values,color=[ink,green,ink,ink],height=.52)
        ax.invert_yaxis()
        ax.bar_label(bars,fmt="%.4f",padding=5)
        ax.set_xlim(0,max(values)*1.27)
        ax.set_xlabel(metric.upper()+" (Pawpularity points)")
    save(fig,"pawpularity_cv")

    fig,(l,r) = canvas("04   Most listings come from two states",
                       f"{source}   /   No rows for {', '.join(info['unrepresented'])}",sharey=True)
    fig.subplots_adjust(wspace=.14,left=.16,right=.96)
    states = a["states"]
    counts = np.array([v["n"] for v in states.values()])
    bars = l.barh(list(states),counts,color=ink,height=.6)
    l.bar_label(bars,labels=[f"{n:,}" for n in counts],padding=5,fontsize=9)
    l.invert_yaxis()
    l.set_xlabel("Listing count")
    l.set_xlim(0,max(counts)*1.21)
    gaps = np.array([v["gap"] for v in states.values()])*100
    r.axvline(0,color=ink,lw=.8)
    for mask,c,label in [(counts>=100,green,"100+ rows"),(counts<100,orange,"Under 100 rows")]:
        r.scatter(gaps[mask],np.arange(len(states))[mask],color=c,label=label,s=40)
    r.set_xlabel("Predicted minus observed (percentage points)")
    r.legend(frameon=False,loc="upper left",fontsize=9)
    save(fig,"state_coverage")


def run(output=".", input_dir=None, probes=None):
    root = Path(output)
    figures,model,reports = root/"figures",root/"web/model",root/"reports"
    for path in (figures,model,reports):
        path.mkdir(exist_ok=True,parents=True)
    a,b,info = load_data(input_dir)
    with threadpool_limits(limits=1):
        A,ra = fit_a(a,probes)
        B,rb = fit_b(b,probes)
    spec = dict(version=2,provenance=info,A=A,B=B,showcase=showcase(a),scenarios=SCENARIOS)
    encoded = json.dumps(spec,separators=(",",":"),allow_nan=False).encode()
    def compressed(data):
        return len(gzip.compress(data,compresslevel=9,mtime=0))
    size = compressed(encoded)
    assert size<150000
    (model/"pawyyield_models.json").write_bytes(encoded)
    params = {key:{k:spec[key][k] for k in ("bias","weights","platt","defaults") if k in spec[key]}
              for key in ("A","B")}
    report = dict(provenance=info,A=ra,B=rb,raw_bytes=len(encoded),gzip_bytes=size,
                  parameter_gzip_bytes=compressed(json.dumps(params,separators=(",",":")).encode()),
                  economics={k:economics(*v) for k,v in SCENARIOS.items()})
    (reports/"metrics.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    charts(figures,info,ra,rb)
    return report


if __name__ == "__main__":
    print(json.dumps(run(os.getenv("PAWYIELD_OUT",".")),indent=2))
