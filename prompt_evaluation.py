"""Hand-authored synthetic rubric cases and adversarial validator controls."""
from assistant_advice import PROMPT_VERSION, explain, validate
from matching import FEATURES

CASES = [
    ("Identifier conflict", {"Verified ID conflicts":1,"Name similarity":.98}, "keep_separate", "Verified ID conflicts"),
    ("Legal unit conflict", {"Legal unit conflicts":1,"Verified ID agrees":1}, "keep_separate", "Legal unit conflicts"),
    ("Shared identifier", {"Verified ID agrees":1,"Name similarity":.32}, "inspect_shared_id", "Verified ID agrees"),
    ("Similar names only", {"Name similarity":.95}, "verify_independently", "Name similarity"),
    ("Same address only", {"Address similarity":1}, "verify_independently", "Address similarity"),
    ("Missing evidence", {}, "verify_independently", None),
]


def evaluate(allow_provider=False):
    rows = []
    for name, facts, expected, expected_key in CASES:
        signals = dict.fromkeys(FEATURES, 0) | facts | {"ML": .65}
        answer = explain(signals, "ML", allow_provider=allow_provider)
        structured = {k: answer[k] for k in ("recommendation", "evidence")}
        rows.append({"Case":name,"Prompt":PROMPT_VERSION,"Expected":expected,"Observed":answer["recommendation"],
                     "Explanation correct": answer["recommendation"] == expected and
                     (expected_key in answer["evidence"] if expected_key else not answer["evidence"]),
                     "Unsupported output blocked":answer["status"] == "fallback_unsupported",
                     "Rendered evidence supported":validate(structured, facts), "Path":answer["status"]})
    return rows


def rejection_checks():
    facts = {"Verified ID conflicts":1}
    return {
        "Invented signal": not validate({"recommendation":"keep_separate","evidence":["Registry confirmed"]},facts),
        "Unsafe action": not validate({"recommendation":"approve","evidence":["Verified ID conflicts"]},facts),
        "Free text": not validate({"recommendation":"keep_separate","evidence":["Verified ID conflicts"],
                                   "explanation":"External registry confirms identity."}, facts),
    }
