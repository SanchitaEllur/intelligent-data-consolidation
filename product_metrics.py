"""Operational counts and explicitly assumption-based projections."""
from collections import Counter
from math import comb

from master import resolve


def workload(pairs):
    counts = pairs.Status.value_counts()
    total = len(pairs)
    auto = int(counts.get("Automatic", 0))
    backlog = int(counts.get("Review", 0))
    reviewed = sum(int(counts.get(status, 0)) for status in ("Approved", "Rejected", "Overridden"))
    return dict(auto=auto, backlog=backlog, reviewed=reviewed, total=total,
                automation=auto/max(total, 1), manual=(backlog+reviewed)/max(total, 1))


def impact(records, cases_per_100, automated_share, minutes, hourly_cost):
    cases = records * cases_per_100 / 100
    baseline = cases * minutes / 60
    saved = baseline * automated_share
    return dict(cases=cases, baseline=baseline, remaining=baseline-saved, saved=saved,
                value=saved*hourly_cost)


def threshold_clusters(frame, scored, truth, test, method, low, high):
    ids = {rid for rid, entity in truth.items() if entity in test}
    subset = scored[scored.a.isin(ids) & scored.b.isin(ids)]
    routed, clusters = resolve(frame[frame.record_id.isin(ids)], subset, {}, method, low, high)
    metrics = workload(routed)
    linked = sum(comb(len(group), 2) for group in clusters)
    false_links = sum(comb(len(group), 2) - sum(comb(n, 2) for n in Counter(truth[i] for i in group).values())
                      for group in clusters)
    return metrics, false_links, linked
