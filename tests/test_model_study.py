from model_study import run_study, study_split
from records import generate


def test_frozen_cutoffs_and_final_results():
    frame, truth = generate()
    train, val, final = study_split(truth)
    assert (len(train), len(val), len(final)) == (200,120,80)
    assert not (train & val or train & final or val & final)
    result = run_study(frame, truth)
    locked = result["locked"].set_index("Method")
    assert result["selected"] == "ML" and locked.at["ML","Cutoff"] == .57
    assert locked.at["ML","TP"] == 126 and locked.at["ML","Incorrect_cluster_links"] == 0
    assert result["blocking"].iloc[1]["Missed by blocking"] == 9
