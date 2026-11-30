import pandas as pd
import pytest

import storage
from access import Principal

OPERATOR = Principal("test-operator", "admin")
from master import golden, resolve
from matching import FEATURES, benchmark, evidence, features, scores, split_train
from records import ATTRS, COLUMNS, canonical, fingerprint, generate, read_csv


@pytest.fixture(scope="module")
def seed():
    f, truth = generate()
    p = evidence(f)
    model, train, test = split_train(p, truth)
    return f, truth, model, train, test, scores(p, model)


def mini():
    return pd.DataFrame([
        ["a","Registry","2024-01-01","Café Limited","London","GB","","X-1","Services"],
        ["b","CRM","2025-01-01","Cafe Inc","London","GB","11 Road","",""],
        ["c","Vendor","2025-04-01","Cafe LLC","London","GB","11 Road","X-2","Trading"]
    ], columns=COLUMNS)


def forced(frame):
    p = evidence(frame)
    p["ML"] = [.99] * len(p)
    return p


def test_generator(seed):
    f, t, *_ = seed
    r, labels = generate()
    assert fingerprint(f) == fingerprint(r) and labels == t
    assert len(f) == 1000 and len(set(t.values())) == 400 and f.record_id.is_unique
    assert set(f.source) == {"Registry","Vendor","CRM"} and f[ATTRS].eq("").any().all()
    pd.testing.assert_frame_equal(read_csv(f.to_csv(index=False).encode()), f)


@pytest.mark.parametrize("field,value", [("source","Other"),("record_id","b"),("updated_at","2025-02-30")])
def test_invalid_csv(field, value):
    f = mini()
    f.at[0, field] = value
    with pytest.raises(ValueError):
        read_csv(f.to_csv(index=False).encode())


def test_normalization():
    a, b, _ = [canonical(r) for r in mini().to_dict("records")]
    assert a["name"] == b["name"] == "cafe"
    assert a["verified_id"] == "X-1"
    assert features(a, b)[0] == 1 and features(a, b)[4] == 0
    blank = dict.fromkeys(ATTRS, "")
    assert features(blank,blank) == [0]*8


@pytest.mark.parametrize("constraint", ["verified_id","legal_unit","Reject"])
def test_cluster_bridge(constraint):
    f = mini()
    f[[k for k in ["verified_id","legal_unit"] if k != constraint]] = ""
    p = forced(f)
    decisions = {("a","c"): "Reject"} if constraint == "Reject" else {}
    states, groups = resolve(f,p,decisions,"ML",.5,.95)
    assert groups == [["a","b"],["c"]]
    assert states[(states.a=="b") & (states.b=="c")].Status.item() == "Protected"
    with pytest.raises(ValueError):
        resolve(f,p,{**decisions,("a","b"):"Override",("b","c"):"Approve"},"ML",.5,.95)


def test_survivorship():
    f = mini()
    g, lineage = golden(f,[["a","b"]])
    assert g.name.item() == "Café Limited" and g.address.item() == "11 Road"
    assert lineage.set_index("field").at["address","record_id"] == "b"
    f.loc[1,"source"] = "Registry"
    assert golden(f,[["a","b"]])[0].name.item() == "Cafe Inc"
    f.loc[1,"updated_at"] = f.at[0,"updated_at"]
    assert golden(f,[["a","b"]])[0].name.item() == "Café Limited"


def test_review_persistence(tmp_path):
    path = tmp_path/"test.sqlite"
    f = mini()
    key = storage.register(path,f,"mini",user=OPERATOR)
    p = forced(f)
    p["ML"] = .25
    def decide(rev, action, reason="", pair=("a","b")):
        storage.change(path,key,rev,user=OPERATOR,frame=f,scored=p,pair=pair,action=action,reason=reason)
    with pytest.raises(ValueError, match="override"):
        decide(0,"Approve")
    with pytest.raises(ValueError):
        decide(0,"Override","   ")
    decide(0,"Override","Verified registry filing")
    with pytest.raises(ValueError,match="Refresh"):
        decide(0,"Reject")
    with pytest.raises(ValueError):
        decide(1,"Override","Conflicting bridge",("b","c"))
    decide(1,"Reject")
    with pytest.raises(ValueError):
        decide(2,"Override","Attempted reversal")
    storage.change(path,key,2,user=OPERATOR,settings=("Fuzzy",.4,.92))
    cfg, decisions, events = storage.read(path,key)
    assert cfg == dict(method="Fuzzy",low=.4,high=.92,revision=3)
    assert decisions == {("a","b"):"Reject"} and all(e["at"].endswith("Z") for e in events)
    assert [e["action"] for e in events] == ["Import","Override","Reject","Policy"]
    pd.testing.assert_frame_equal(storage.data(path,key), f)
    assert storage.register(path,f,"repeat",user=OPERATOR) == key and len(storage.read(path,key)[2]) == 4


def test_disjoint_and_metrics(seed):
    f, truth, model, train, test, p = seed
    assert train.isdisjoint(test) and len(train)==280 and len(test)==120
    assert list(model.feature_names_in_) == FEATURES
    summary, missed, total = benchmark(p,truth,test,.95)
    assert (summary[["TP","FP","FN","TN"]].sum(axis=1)==total).all()
    assert total == sum(v in test for v in truth.values())*(sum(v in test for v in truth.values())-1)//2
    assert (summary.FN>=missed).all()
    # Remove every candidate: all true pairs must still appear as false negatives.
    empty, missed, _ = benchmark(p.iloc[:0],truth,test,.95)
    assert missed>0 and (empty.FN==missed).all() and (empty.TP==0).all()
    assert list(scores(evidence(f.iloc[:1]),model).columns[-3:]) == ["Deterministic","Fuzzy","ML"]


def test_exact_and_conflicts(seed):
    f = mini()
    f.at[1,"verified_id"]="X-1"
    s = scores(evidence(f),seed[2]).set_index(["a","b"])
    assert s.at[("a","b"),"Deterministic"] == s.at[("a","b"),"Fuzzy"] == 1
    assert s.at[("a","c"),"Deterministic"] == s.at[("a","c"),"Fuzzy"] == 0
