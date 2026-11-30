import pandas as pd

from product_metrics import impact, threshold_clusters, workload
from prompt_evaluation import evaluate, rejection_checks
from records import COLUMNS


def test_operations_and_projection():
    metrics = workload(pd.DataFrame({"Status":["Automatic","Review","Rejected","Protected"]}))
    assert metrics == dict(auto=1, backlog=1, reviewed=1, total=4, automation=.25, manual=.5)
    estimate = impact(1000, 20, .5, 6, 40)
    assert estimate == dict(cases=200, baseline=20, remaining=10, saved=10, value=400)


def test_transitive_wrong_links():
    rows = [[rid,"CRM","2024-01-01","Test","","","","",""] for rid in "abc"]
    frame = pd.DataFrame(rows,columns=COLUMNS)
    scored = pd.DataFrame([["a","b",.99,0,0],["b","c",.85,0,0]],
        columns=["a","b","ML","Verified ID conflicts","Legal unit conflicts"])
    truth = {"a":"X","b":"X","c":"Y"}
    assert threshold_clusters(frame,scored,truth,{"X","Y"},"ML",.5,.95)[1:] == (0,1)
    assert threshold_clusters(frame,scored,truth,{"X","Y"},"ML",.5,.8)[1:] == (2,3)


def test_prompt_rubric_and_controls():
    results = evaluate()
    assert len(results) == 6 and all(row["Explanation correct"] for row in results)
    assert all(row["Rendered evidence supported"] and row["Path"] == "local" for row in results)
    assert all(rejection_checks().values())
