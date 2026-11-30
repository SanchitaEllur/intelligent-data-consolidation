"""Rebuild a constrained partition from immutable input and the latest pair decisions."""
from collections import defaultdict

import pandas as pd

from records import ATTRS, PRIORITY, canonical


class Groups:
    def __init__(self, raw, forbidden):
        self.parent = {i: i for i in raw}
        self.members = {i: {i} for i in raw}
        self.banned = defaultdict(set)
        for a, b in forbidden:
            self.banned[a].add(b)
            self.banned[b].add(a)
        self.keys = {}
        for i, row in raw.items():
            r = canonical(row)
            self.keys[i] = [{r[k]} if r[k] else set() for k in ("verified_id", "legal_unit")]

    def root(self, i):
        while i != self.parent[i]:
            self.parent[i] = self.parent[self.parent[i]]
            i = self.parent[i]
        return i

    def join(self, a, b):
        a, b = self.root(a), self.root(b)
        if a == b:
            return ""
        if any(x and y and x != y for x, y in zip(self.keys[a], self.keys[b])):
            return "Conflicting verified ID or legal unit"
        if self.banned[a] & self.members[b]:
            return "Rejected pair across clusters"
        if len(self.members[a]) < len(self.members[b]):
            a, b = b, a
        self.parent[b] = a
        self.members[a].update(self.members.pop(b))
        self.banned[a].update(self.banned.pop(b, set()))
        for x, y in zip(self.keys[a], self.keys.pop(b)):
            x.update(y)
        return ""


def resolve(frame, scored, decisions, method, low, high):
    groups = Groups(frame.set_index("record_id").to_dict("index"),
                    [p for p, action in decisions.items() if action == "Reject"])
    for (a, b), action in sorted(decisions.items()):
        if action != "Reject":
            conflict = groups.join(a, b)
            if conflict:
                raise ValueError(conflict)
    out = scored.sort_values([method, "a", "b"], ascending=[False, True, True]).copy()
    states = []
    for a, b, score, vc, uc in out[["a", "b", method, *["Verified ID conflicts", "Legal unit conflicts"]]].itertuples(index=False, name=None):
        action = decisions.get((a, b))
        if action:
            state = {"Approve": "Approved", "Reject": "Rejected", "Override": "Overridden"}[action]
        elif vc or uc:
            state = "Protected"
        elif score >= high:
            state = "Protected" if groups.join(a, b) else "Automatic"
        else:
            state = "Review" if score >= low else "Below threshold"
        states.append(state)
    out["Status"] = states
    # An indirect match has already resolved this candidate.
    for i, a, b in out.loc[out.Status.isin(["Review", "Below threshold"]), ["a", "b"]].itertuples():
        if groups.root(a) == groups.root(b):
            out.at[i, "Status"] = "Linked indirectly"
    return out, sorted(sorted(group) for group in groups.members.values())


def golden(frame, clusters):
    rows = frame.set_index("record_id").to_dict("index")
    result, lineage = [], []
    for members in clusters:
        gid = "G-" + members[0]
        ordered = sorted(members, key=lambda i: (-PRIORITY[rows[i]["source"]],
                         -int(rows[i]["updated_at"].replace("-", "")),
                         -sum(bool(rows[i][k]) for k in ATTRS), i))
        record = {"golden_id": gid, "records": len(members)}
        for field in ATTRS:
            present = [i for i in ordered if rows[i][field]]
            winner = present[0] if present else None
            record[field] = rows[winner][field] if winner else ""
            lineage.append(dict(golden_id=gid, field=field, value=record[field], record_id=winner,
                                source=rows[winner]["source"] if winner else None,
                                updated_at=rows[winner]["updated_at"] if winner else None,
                                alternatives=len({rows[i][field] for i in present})))
        result.append(record)
    return pd.DataFrame(result), pd.DataFrame(lineage)
