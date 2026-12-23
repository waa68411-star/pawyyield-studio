"""Five-fold evaluation, with browser parity hooks that never persist examples."""
import numpy as np
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.ensemble import (RandomForestClassifier, HistGradientBoostingClassifier,
                              RandomForestRegressor, HistGradientBoostingRegressor)
from sklearn.model_selection import StratifiedGroupKFold, StratifiedKFold
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss
from .features import SEED, FLAGS, A_FEATURES, adoption_features


def logistic(c, **kwargs):
    # alpha replaced C in sklearn 1.10. Kaggle images can use either family.
    return LogisticRegression(**({"alpha":1/c} if "alpha" in LogisticRegression().get_params()
                                else {"C":c}), **kwargs)


def metrics(y,p):
    buckets = np.minimum((p*10).astype(int),9)
    bins = []
    for i in np.unique(buckets):
        m = buckets==i
        bins.append([int(m.sum()),float(p[m].mean()),float(y[m].mean())])
    return {"roc_auc":roc_auc_score(y,p), "pr_auc_ap":average_precision_score(y,p),
            "brier":brier_score_loss(y,p), "ece":sum(n*abs(x-z) for n,x,z in bins)/len(p),
            "reliability":bins}


def export(model, features, sigmoid=None):
    d = dict(features=features, weights=model.coef_.ravel().tolist(),
             bias=float(np.ravel(model.intercept_)[0]))
    if sigmoid:
        d["platt"] = [float(sigmoid.coef_[0,0]),float(sigmoid.intercept_[0])]
    return d


def probability(pair,X):
    lr,platt = pair
    return platt.predict_proba(lr.decision_function(X)[:,None])[:,1]


def components(a):
    """Join rescuers sharing a nonempty normalized description before assigning folds."""
    parents = {r:r for r in a.RescuerID.unique()}

    def root(r):
        while parents[r] != r:
            parents[r] = parents[parents[r]]
            r = parents[r]
        return r

    first = {}
    for r, text in zip(a.RescuerID, a.Description.fillna("")):
        key = " ".join(text.casefold().split())
        if key:
            parents[root(r)] = root(first.setdefault(key, r))
    return np.array([root(r) for r in a.RescuerID])


def groups_cv(X,y,groups,k):
    cv = StratifiedGroupKFold(n_splits=k, shuffle=True, random_state=SEED)
    seen = np.zeros(len(y),int)
    for tr,te in cv.split(X,y,groups):
        assert not set(groups[tr]) & set(groups[te])
        assert not np.intersect1d(tr,te).size
        seen[te] += 1
        yield tr,te
    assert np.all(seen==1)


def calibrate(X,y,groups):
    raw = np.zeros(len(y))
    for tr,te in groups_cv(X,y,groups,3):
        raw[te] = logistic(.3,max_iter=1000).fit(X[tr],y[tr]).decision_function(X[te])
    platt = logistic(100,max_iter=500).fit(raw[:,None],y)
    return logistic(.3,max_iter=1000).fit(X,y),platt


def audit(a,y,p):
    masks = {
        "Dogs":a.Type==1, "Cats":a.Type==2, "0–5 mo":a.Age<6,
        "6–11 mo":a.Age.between(6,11), "12–59 mo":a.Age.between(12,59),
        "60+ mo":a.Age>=60, "Free":a.Fee==0, "Fee":a.Fee>0, "RM 150+":a.Fee>=150,
        "No photos":a.PhotoAmt==0, "1–2 photos":a.PhotoAmt.between(1,2),
        "3–5 photos":a.PhotoAmt.between(3,5), "6+ photos":a.PhotoAmt>=6,
        "Black primary":a.Color1==1, "Other coat":a.Color1!=1,
        "Risk <20%":p<.2, "Risk 20–39%":(p>=.2)&(p<.4), "Risk ≥40%":p>=.4,
    }
    def describe(mask):
        truth, score = y[np.asarray(mask)], p[np.asarray(mask)]
        return dict(n=len(truth), positives=int(truth.sum()), predicted=score.mean(),
                    observed=truth.mean(), gap=(score-truth).mean(),
                    brier=np.mean((score-truth)**2),
                    recall_at_40=float((score[truth==1]>=.4).mean()) if truth.sum() else None,
                    false_alarm_at_40=float((score[truth==0]>=.4).mean()) if (1-truth).sum() else None)

    return ({k:describe(v) for k,v in masks.items()},
            {s:describe(a.Region==s) for s in a.Region.value_counts().index})


def fit_a(a, probes=None):
    X = adoption_features(a)
    y = (a.AdoptionSpeed==4).astype(int).to_numpy()
    groups = components(a)
    names = ["Shelter rule","Logistic","Logistic + Platt","Random forest","HistGradientBoosting"]
    pred = np.full((len(names),len(y)),np.nan)
    folds, importance, split_log = [],[],[]
    normalized = a.Description.fillna("").str.casefold().str.split().str.join(" ")
    for tr,te in groups_cv(X,y,groups,5):
        train, test = a.iloc[tr], a.iloc[te]
        overlap = dict(rescuers=len(set(train.RescuerID)&set(test.RescuerID)),
                       ids=len(set(train.PetID)&set(test.PetID)),
                       descriptions=len((set(normalized.iloc[tr])&set(normalized.iloc[te]))-{""}))
        assert not any(overlap.values())
        split_log.append(dict(n=len(te),positives=int(y[te].sum()),overlap=overlap))
        t = X[te]
        pred[0,te] = .12 + .22*(t[:,0]>=np.log(13)) + .13*t[:,4]+.1*t[:,8]+.08*t[:,2]
        trained = calibrate(X[tr],y[tr],groups[tr])
        pred[1,te] = trained[0].predict_proba(t)[:,1]
        pred[2,te] = probability(trained,t)
        if probes is not None:
            probes["A"].append((te,export(trained[0],A_FEATURES,trained[1]),pred[2,te]))
        for i,model in enumerate([RandomForestClassifier(n_estimators=90,min_samples_leaf=20,
                                                        random_state=SEED,n_jobs=2),
                                  HistGradientBoostingClassifier(max_iter=80,max_leaf_nodes=12,
                                                        early_stopping=False,random_state=SEED)],3):
            pred[i,te] = model.fit(X[tr],y[tr]).predict_proba(t)[:,1]
        summary = [metrics(y[te],p[te]) for p in pred]
        folds.append([{k:v for k,v in row.items() if k!="reliability"} for row in summary])
        rng = np.random.default_rng(SEED+len(folds))

        def shuffle(j):
            perm = t.copy()
            rng.shuffle(perm[:,j])
            return summary[2]["roc_auc"]-roc_auc_score(y[te],probability(trained,perm))

        importance.append([np.mean([shuffle(j) for _ in range(3)]) for j in range(t.shape[1])])
    assert np.isfinite(pred).all()
    comparison = {key:metrics(y,p) for key,p in zip(names,pred)}
    slices,states = audit(a,y,pred[2])
    report = dict(prevalence=y.mean(), positives=int(y.sum()), groups=len(set(groups)),
                  comparison=comparison, folds=folds, split_audit=split_log, subgroups=slices,
                  states=states, permutation_auc_drop=dict(zip(A_FEATURES,np.mean(importance,axis=0))))
    # Full-data fit is distinct from every validation prediction.
    pair = calibrate(X,y,groups)
    spec = export(pair[0],A_FEATURES,pair[1])
    spec["reliability"] = comparison[names[2]]["reliability"]
    if probes is not None:
        probes["A"].append((np.arange(len(y)),spec,probability(pair,X)))
    return spec, report


def regression(y,p):
    return dict(rmse=np.sqrt(np.mean((y-p)**2)), mae=np.mean(abs(y-p)),
                r2=1-np.sum((y-p)**2)/np.sum((y-y.mean())**2))


def fit_b(b, probes=None):
    X, y = b[FLAGS].to_numpy(float), b.Pawpularity.to_numpy(float)
    names = ["Mean","Ridge","Random forest","HistGradientBoosting"]
    pred = np.full((len(names),len(y)),np.nan)
    folds, split_log = [],[]
    seen = np.zeros(len(y),int)
    strata = (y.astype(int)-1)//10
    cv = StratifiedKFold(n_splits=5,shuffle=True,random_state=SEED)
    for tr,te in cv.split(X,strata):
        overlap = len(set(b.Id.iloc[tr]) & set(b.Id.iloc[te]))
        assert not overlap and not np.intersect1d(tr,te).size
        split_log.append(dict(n=len(te),id_overlap=overlap))
        seen[te] += 1
        pred[0,te] = y[tr].mean()
        ridge = Ridge(alpha=35).fit(X[tr],y[tr])
        pred[1,te] = ridge.predict(X[te]).clip(0,100)
        if probes is not None:
            probes["B"].append((te,export(ridge,FLAGS),pred[1,te]))
        for i,model in enumerate([RandomForestRegressor(n_estimators=90,min_samples_leaf=20,
                                                         random_state=SEED,n_jobs=2),
                                  HistGradientBoostingRegressor(max_iter=80,max_leaf_nodes=12,
                                                         early_stopping=False,random_state=SEED)],2):
            pred[i,te] = model.fit(X[tr],y[tr]).predict(X[te]).clip(0,100)
        folds.append([regression(y[te],p[te]) for p in pred])
    assert np.all(seen==1) and np.isfinite(pred).all()
    comparison = {key:regression(y,p) for key,p in zip(names,pred)}
    # With zero confirmations the ridge score at training means equals the training mean.
    model = Ridge(alpha=35).fit(X,y)
    spec = export(model,FLAGS)
    spec.update(defaults=X.mean(axis=0).tolist(), pixels=False, mae=comparison["Ridge"]["mae"])
    if probes is not None:
        probes["B"].append((np.arange(len(y)),spec,model.predict(X).clip(0,100)))
    return spec, dict(comparison=comparison,folds=folds,split_audit=split_log,
                      mean=y.mean(),distinct_patterns=len(np.unique(X,axis=0)))
