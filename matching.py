"""Block and score source pairs. Labels enter only at the training/evaluation boundary."""
from collections import Counter, defaultdict
from itertools import combinations
from math import comb

import pandas as pd
from rapidfuzz.fuzz import ratio
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split

from records import canonical

FEATURES = ["Name similarity", "Address similarity", "City agrees", "Country agrees",
            "Verified ID agrees", "Legal unit agrees", "Verified ID conflicts", "Legal unit conflicts"]


def blocks_for(rows):
    blocks = defaultdict(list)
    for rid, r in rows.items():
        keys = [("id", r["verified_id"]), ("address", r["address"]), ("prefix", r["name"][:5])]
        for kind, key in keys:
            if key:
                blocks[kind, key].append(rid)
    return blocks.values()


def validate_workload(frame):
    rows = {r["record_id"]: canonical(r) for r in frame.to_dict("records")}
    if sum(comb(len(group), 2) for group in blocks_for(rows)) > 120_000:
        raise ValueError("This portfolio exceeds the 120,000 block-comparison budget. Split it into smaller portfolios.")


def candidates(rows):
    return sorted({pair for group in blocks_for(rows) for pair in combinations(sorted(group), 2)})


def features(a, b):
    def same(key):
        return int(bool(a[key]) and a[key] == b[key])

    def different(key):
        return int(bool(a[key] and b[key]) and a[key] != b[key])

    def similar(key):
        return ratio(a[key], b[key]) / 100 if a[key] and b[key] else 0

    return [similar("name"), similar("address"), same("city"), same("country"),
            same("verified_id"), same("legal_unit"), different("verified_id"), different("legal_unit")]


def evidence(frame):
    rows = {r["record_id"]: canonical(r) for r in frame.to_dict("records")}
    pairs = candidates(rows)
    return pd.DataFrame([[a, b, *features(rows[a], rows[b])] for a, b in pairs], columns=["a", "b", *FEATURES])


def scores(pairs, model):
    out = pairs.copy()
    n, s, c, k, v, u, vc, uc = [out[x] for x in FEATURES]
    safe = (vc + uc == 0)
    out["Deterministic"] = ((v.eq(1) | (n.eq(1) & s.eq(1))) & safe).astype(float)
    out["Fuzzy"] = ((.56*n + .24*s + .09*c + .05*k + .06*u).where(v.eq(0), 1.) * safe).astype(float)
    out["ML"] = model.predict_proba(out[FEATURES])[:, 1] if len(out) else pd.Series(dtype=float)
    return out


def split_train(pairs, truth):
    train, test = train_test_split(sorted(set(truth.values())), random_state=360, test_size=.3)
    return fit_on_entities(pairs, truth, train), set(train), set(test)


def fit_on_entities(pairs, truth, train):
    left, right = pairs.a.map(truth), pairs.b.map(truth)
    train_mask = left.isin(train) & right.isin(train)
    model = LogisticRegression(max_iter=500, random_state=360).fit(
        pairs.loc[train_mask, FEATURES], left[train_mask].eq(right[train_mask]))
    return model


def benchmark(scored, truth, test, threshold):
    counts = Counter(e for e in truth.values() if e in test)
    positives = sum(comb(n, 2) for n in counts.values())
    total = comb(sum(counts.values()), 2)
    left, right = scored.a.map(truth), scored.b.map(truth)
    mask = left.isin(test) & right.isin(test)
    subset, actual = scored.loc[mask], left[mask].eq(right[mask])
    result = []
    for method in ["Deterministic", "Fuzzy", "ML"]:
        pred = subset[method].ge(threshold) & subset[FEATURES[-2:]].sum(axis=1).eq(0)
        tp, fp = int((pred & actual).sum()), int((pred & ~actual).sum())
        fn, tn = positives - tp, total - positives - fp
        result.append(dict(Method=method, TP=tp, FP=fp, FN=fn, TN=tn, Precision=tp/max(tp+fp,1),
                           Recall=tp/max(positives,1), F1=2*tp/max(2*tp+fp+fn,1)))
    return pd.DataFrame(result), positives - int(actual.sum()), total
