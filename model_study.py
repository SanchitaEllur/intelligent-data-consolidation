"""Frozen synthetic threshold study. The operational model and policy are independent."""
import pandas as pd
from sklearn.metrics import brier_score_loss
from sklearn.model_selection import train_test_split

from matching import FEATURES, benchmark, evidence, fit_on_entities, scores
from product_metrics import threshold_clusters
from records import generate


def study_split(truth):
    former_train, validation = train_test_split(sorted(set(truth.values())), random_state=360, test_size=.3)
    train, final = train_test_split(former_train, random_state=724, test_size=80)
    return set(train), set(validation), set(final)


def review_cutoff(auto):
    return min(.50, round(auto-.01, 2))


def run_study(frame, truth):
    train, validation, final = study_split(truth)
    unscored = evidence(frame)
    model = fit_on_entities(unscored, truth, train)
    scored = scores(unscored, model)
    curves = pd.concat([benchmark(scored, truth, validation, cutoff)[0].assign(Cutoff=cutoff)
                        for cutoff in [i/100 for i in range(2,101)]], ignore_index=True)
    validation_winners = []
    for method, group in curves.groupby("Method", sort=False):
        # Optimize recall under zero observed validation errors, including cluster links.
        safe = group[group.FP.eq(0)].sort_values(["TP", "Cutoff"], ascending=False)
        for index in safe.index:
            candidate = safe.loc[index]
            routed, wrong, _ = threshold_clusters(frame, scored, truth, validation, method,
                                                   review_cutoff(candidate.Cutoff), candidate.Cutoff)
            if not wrong:
                validation_winners.append((candidate, routed["automation"], routed["backlog"]))
                break
        else:
            # An explicit no-auto policy is represented by a missing cutoff.
            validation_winners.append((pd.Series(dict(Method=method, Cutoff=float("nan"), TP=0)), 0., 0))
    selection = sorted(validation_winners, key=lambda pick: (-pick[0].TP, pick[2], -pick[1]))
    locked = []
    for chosen, _, _ in selection:
        method, cutoff = chosen.Method, chosen.Cutoff
        if pd.isna(cutoff):
            continue
        row = benchmark(scored, truth, final, cutoff)[0].set_index("Method").loc[method].to_dict()
        routed, wrong, linked = threshold_clusters(frame, scored, truth, final, method, review_cutoff(cutoff), cutoff)
        locked.append(dict(Method=method, Cutoff=cutoff, **row, Automation=routed["automation"],
                           Backlog=routed["backlog"], Incorrect_cluster_links=wrong, Cluster_links=linked))
    baseline, missed, _ = benchmark(scored, truth, final, .95)
    val_summary = benchmark(scored, truth, validation, .95)
    covered = []
    for label, (summary, absent) in [("Validation", (val_summary[0],val_summary[1])), ("Final test", (baseline,missed))]:
        positives = int(summary.iloc[0].TP + summary.iloc[0].FN)
        covered.append({"Split":label, "True pairs":positives, "Missed by blocking":absent,
                        "Blocking recall":(positives-absent)/positives})
    left, right = scored.a.map(truth), scored.b.map(truth)
    held = scored[left.isin(final) & right.isin(final) & scored[FEATURES[-2:]].sum(axis=1).eq(0)].copy()
    held["Match"] = held.a.map(truth).eq(held.b.map(truth))
    held["Score band"] = pd.cut(held.ML, [0,.1,.3,.5,.7,.9,1], include_lowest=True).astype(str)
    reliability = held.groupby("Score band", sort=True).agg(
        Pairs=("Match","size"), Mean_score=("ML","mean"), Observed_match_rate=("Match","mean")).reset_index()
    matches = held[held.Match]
    signals = pd.DataFrame({
        "Signal":FEATURES[:6], "Coefficient":model.coef_[0][:6],
        "True positives at .95":matches.loc[matches.ML.ge(.95),FEATURES[:6]].mean().values,
        "True matches below .95":matches.loc[matches.ML.lt(.95),FEATURES[:6]].mean().values,
    })
    return dict(curves=curves, locked=pd.DataFrame(locked), baseline=baseline, blocking=pd.DataFrame(covered),
                reliability=reliability, brier=brier_score_loss(held.Match, held.ML),
                signals=signals, selected=selection[0][0].Method)


if __name__ == "__main__":
    results = run_study(*generate())
    for name in ("selected","baseline","locked","blocking","brier","reliability","signals"):
        print(name, "\n", results[name])
