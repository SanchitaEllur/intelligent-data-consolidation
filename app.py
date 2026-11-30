"""Intelligent Data Consolidation Platform local Streamlit workspace."""
import os
from pathlib import Path
from time import perf_counter

import pandas as pd
import plotly.express as px
import streamlit as st

import storage
from access import current_user
from assistant_advice import explain, provider_config
from master import golden, resolve
from matching import FEATURES, benchmark, evidence, scores, split_train
from model_study import run_study, study_split
from product_metrics import impact, threshold_clusters, workload
from prompt_evaluation import evaluate, rejection_checks
from records import ATTRS, canonical, generate, quality, read_csv, spreadsheet_csv

st.set_page_config(page_title="Intelligent Data Consolidation Platform", page_icon="◈", layout="wide")
PAGES = ["Overview", "Data Sources", "Data Quality", "Entity Matching", "Review Queue",
         "Golden Records", "Model Performance", "Audit Logs"]
st.markdown("""<style>
[data-testid="stAppViewContainer"]{background:#F4F7FA}
[data-testid="stHeader"]{background:#F4F7FA}
[data-testid="stMainBlockContainer"]{padding:3rem clamp(1rem,3vw,2.75rem) 2rem;max-width:1540px}
[data-testid="stMainBlockContainer"] [data-testid="stVerticalBlock"]{gap:.75rem}
[data-testid="stMainBlockContainer"] h1{font-size:clamp(1.85rem,3vw,2.55rem);letter-spacing:-.04em;padding:.1rem 0 .25rem}
[data-testid="stMainBlockContainer"] h3{font-size:1.05rem;letter-spacing:-.015em;padding:.2rem 0}
[data-testid="stCaptionContainer"]{color:#495F75}
[data-testid="stSidebar"] [data-testid="stCaptionContainer"]{color:#ACBFD0}
[data-testid="stSidebar"] [role="radiogroup"]{gap:.2rem}
[data-testid="stSidebar"] [role="radiogroup"] label{padding:.45rem .55rem;margin:0;border-radius:6px}
[data-testid="stSidebar"] [role="radiogroup"] label:hover{background:#20415B}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked){background:#20415B;box-shadow:inset 3px 0 #46DAC4}
.entity-brand{display:flex;align-items:center;gap:.65rem;color:#fff;font-size:1.5rem;font-weight:700;letter-spacing:-.04em;margin:.1rem 0 .85rem}
.entity-brand span{display:grid;place-items:center;flex-shrink:0;width:2rem;height:2rem;border-radius:8px;background:#46DAC4;color:#10283F;font-size:1rem}
[data-testid="stMetric"]{background:#fff;border:1px solid #DCE6EE;border-radius:10px;padding:.65rem .8rem;height:100%}
[data-testid="stMetricValue"]{font-size:clamp(1.18rem,2vw,1.75rem);font-weight:680;letter-spacing:-.035em}
[data-testid="stMetricLabel"]{min-width:0;height:auto;align-items:flex-start}
[data-testid="stMetricLabel"] [data-testid="stMarkdownContainer"]{min-width:0;overflow:visible}
[data-testid="stMetricLabel"] p{font-size:.85rem;line-height:1.25;white-space:normal;overflow-wrap:anywhere;text-overflow:clip;overflow:visible}
[data-testid="stExpander"] details,[data-testid="stVerticalBlockBorderWrapper"]:has(> div [data-testid="stPlotlyChart"]){background:#fff}
@media (max-width:700px){
    [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] [data-testid="stMetric"]){display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.6rem}
    [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] [data-testid="stMetric"]) > [data-testid="stColumn"]{width:100%;min-width:0}
}
</style>""", unsafe_allow_html=True)


@st.cache_resource
def demo():
    frame, truth = generate()
    pairs = evidence(frame)
    model, _, test = split_train(pairs, truth)
    return frame, truth, model, test, scores(pairs, model)


@st.cache_data(max_entries=4)
def imported(path, key):
    frame = storage.data(path, key)
    return frame, scores(evidence(frame), demo()[2])


def partition(key, revision, method, low, high, decisions, _frame, _scored):
    start = perf_counter()
    pairs, clusters = resolve(_frame, _scored, decisions, method, low, high)
    masters, origins = golden(_frame, clusters)
    return pairs, clusters, masters, origins, perf_counter()-start


@st.cache_data(max_entries=32)
def simulate(method, low, high):
    frame, truth, _, test, scored = demo()
    measured = benchmark(scored, truth, test, high)[0].set_index("Method").loc[method]
    return measured, *threshold_clusters(frame, scored, truth, test, method, low, high)


@st.cache_data
def model_study():
    return run_study(*generate())


BUSINESS_LABELS = {"name":"Company name", "record_id":"Record ID", "source":"Source system",
                   "updated_at":"Last updated", "city":"City", "country":"Country",
                   "address":"Address", "verified_id":"Verified identifier", "legal_unit":"Legal unit",
                   "golden_id":"Golden record ID", "records":"Source records", "at":"Time (UTC)",
                   "actor":"Actor", "action":"Action", "reason":"Reason / details", "seq":"Event number",
                   "a":"Record A ID", "b":"Record B ID", "field":"Attribute", "value":"Selected value",
                   "alternatives":"Distinct values"}


def table(frame, height="auto"):
    if isinstance(frame, pd.DataFrame):
        frame = frame.assign(**{name: frame[name].replace(BUSINESS_LABELS) for name in ("Field","field") if name in frame})
        frame = frame.rename(columns=BUSINESS_LABELS)
    st.dataframe(frame, hide_index=True, width="stretch", height=height)


def chart(fig, height=260):
    fig.update_layout(margin=dict(l=8, r=14, t=12, b=12), height=height,
                      plot_bgcolor="white", paper_bgcolor="white", font_color="#314C63")
    st.plotly_chart(fig, width="stretch", config={"displaylogo": False})


def cards(items):
    for col, (label, value, *help_text) in zip(st.columns(len(items), gap="small"), items):
        col.metric(label, value, help=help_text[0] if help_text else None)


user = current_user()
public_demo = user.role == "public_demo"
can_review = public_demo or user.role in {"steward", "admin"}
frame, truth, model, test_entities, scored = demo()


@st.cache_resource
def seed_database(path):
    return storage.seed_reference(path)


if public_demo:
    if "public_workspace" not in st.session_state:
        st.session_state.public_workspace = storage.PublicWorkspace()
    DB = st.session_state.public_workspace
    key = demo_key = DB.key
    catalog = {key: "Synthetic reference portfolio"}
    resolve_partition = st.cache_data(scope="session", max_entries=1)(partition)
else:
    DB = Path(os.environ.get("ENTITY360_DB", "state/entity360.sqlite"))
    demo_key = seed_database(DB)
    catalog = storage.datasets(DB)
    resolve_partition = st.cache_data(max_entries=6)(partition)
with st.sidebar:
    st.markdown('<div class="entity-brand"><span aria-hidden="true">◈</span>Intelligent Data Consolidation</div>', unsafe_allow_html=True)
    if public_demo:
        st.caption("Public demo · synthetic data · temporary session")
    else:
        if "open_dataset" in st.session_state:
            st.session_state.dataset = st.session_state.pop("open_dataset")
        key = st.selectbox("Synthetic portfolio", list(catalog), format_func=lambda k: catalog[k], key="dataset")
    st.divider()
    page = st.radio("Workspace", PAGES)
if key != demo_key:
    frame, scored = imported(DB, key)
cfg, decisions, events = storage.read(DB, key)
method, low, high = cfg["method"], cfg["low"], cfg["high"]
pairs, clusters, masters, origins, elapsed = resolve_partition(key, cfg["revision"], method, low, high, decisions, frame, scored)
ops = workload(pairs)
pending = ops["backlog"]
reduction = 1 - len(masters) / len(frame)
st.set_page_config(page_title=f"{page} | Intelligent Data Consolidation")
st.caption(f"Intelligent Data Consolidation workspace  /  {catalog[key]}")
st.title(page)
if message := st.session_state.pop("notice", ""):
    st.success(message)


def save(**kwargs):
    try:
        storage.change(DB, key, cfg["revision"], user=user, frame=frame, scored=scored, **kwargs)
    except (ValueError, PermissionError) as exc:
        st.error(str(exc))
    else:
        st.session_state.notice = "Saved to the portfolio audit log."
        st.rerun()


if page == "Overview":
    st.subheader("Portfolio snapshot")
    cards([("Source records", f"{len(frame):,}"), ("Golden records", f"{len(masters):,}"),
           ("Record reduction", f"{reduction:.1%}", "(Source records − golden records) ÷ source records.")])
    st.subheader("Measured resolution operations")
    cards([("Candidate-pair automation rate", f"{ops['automation']:.1%}",
            f"{ops['auto']:,} automatically routed pairs ÷ {ops['total']:,} candidate pairs."),
           ("Candidate-pair manual review rate", f"{ops['manual']:.1%}",
            f"{pending:,} pending + {ops['reviewed']:,} manually decided pairs, divided by {ops['total']:,} candidate pairs."),
           ("Review backlog", f"{pending:,}"),
           ("Resolution runtime", f"{elapsed*1000:,.0f} ms",
            "Elapsed time for clustering and golden-record construction at the last cache miss.")])
    left, right = st.columns(2, gap="small")
    with left, st.container(border=True):
        st.subheader("Source coverage")
        totals = frame.source.value_counts().rename_axis("Source").reset_index(name="Records")
        source_fig = px.bar(totals, x="Records", y="Source", orientation="h", color_discrete_sequence=["#14516B"], text="Records")
        source_fig.update_yaxes(title=None, autorange="reversed")
        chart(source_fig, height=184)
    with right, st.container(border=True):
        st.subheader("Cluster size")
        counts = masters.records.value_counts().sort_index().rename_axis("Records per entity").reset_index(name="Entities")
        cluster_fig = px.bar(counts, x="Records per entity", y="Entities", color_discrete_sequence=["#08796F"], text="Entities")
        cluster_fig.update_xaxes(dtick=1)
        chart(cluster_fig, height=184)
    with st.expander("Business impact simulator", expanded=True):
        st.caption("Simulated outcomes per period. The baseline assumes every decision case is handled manually.")
        a, b, c = st.columns(3, gap="small")
        volume = a.number_input("Records per period", 1, 100_000_000, len(frame))
        eligible = ops["auto"] + ops["reviewed"] + pending
        case_rate = b.number_input("Decision cases per 100 records", 0., 75_000., round(100*eligible/len(frame), 2),
                                   help="Default is automatic, pending and manually decided pairs per 100 source records.")
        auto_share = c.number_input("Decision-case automation rate (%)", 0., 100., round(100*ops["auto"]/max(eligible,1),1),
                                    step=.1, help=f"Scenario assumption. Default is {ops['auto']:,} automatic pairs ÷ "
                                                  f"{eligible:,} decision cases (automatic, pending and manually decided pairs).")
        a, b, _ = st.columns(3, gap="small")
        minutes = a.number_input("Manual minutes per case", 0., 120., 5., step=.5)
        cost = b.number_input("Hourly labor cost (USD)", 0., 1_000., 35.)
        estimate = impact(volume, case_rate, auto_share/100, minutes, cost)
        cards([("Projected manual baseline", f"{estimate['baseline']:,.1f} h"),
               ("Estimated hours saved", f"{estimate['saved']:,.1f} h"),
               ("Estimated labor value", f"${estimate['value']:,.2f}")])
        st.caption("Defaults use live case mix and illustrative handling time and cost. Labor value excludes implementation, quality-control and rework costs.")
    with st.expander("Recent activity"):
        table(pd.DataFrame(events[::-1][:5])[["at", "action", "reason"]])

elif page == "Data Sources":
    st.write("Inspect source records or import a separate synthetic portfolio.")
    sources = st.multiselect("Source systems", sorted(frame.source.unique()), default=sorted(frame.source.unique()))
    table(frame[frame.source.isin(sources)], 320)
    st.download_button("Download source CSV", spreadsheet_csv(frame), "synthetic_sources.csv")
    if public_demo:
        st.caption("Uploads are unavailable in the public demo.")
    else:
        with st.expander("Import synthetic CSV"):
            st.write("Use the downloaded CSV as a template. Each upload is an independent portfolio. Limit 1,500 rows.")
            upload = st.file_uploader("Synthetic source file", type="csv")
            confirmed = st.checkbox("This file contains only synthetic company data.")
            if st.button("Import portfolio", disabled=not (can_review and upload and confirmed)):
                try:
                    new = read_csv(upload.getvalue())
                    st.session_state.open_dataset = storage.register(DB, new, upload.name, user=user)
                    st.session_state.notice = "Synthetic portfolio imported."
                    st.rerun()
                except (ValueError, UnicodeError, pd.errors.ParserError) as exc:
                    st.error(str(exc))

elif page == "Data Quality":
    q = quality(frame)
    cards([("Source completeness", f"{frame[ATTRS].ne('').mean().mean():.1%}"),
           ("Golden completeness", f"{masters[ATTRS].ne('').mean().mean():.1%}"),
           ("Fields with competing values", int(origins.alternatives.gt(1).sum()))])
    st.subheader("Missing values by attribute")
    table(q)
    st.subheader("Normalization inspector")
    rid = st.selectbox("Source record", frame.record_id)
    row = frame.set_index("record_id").loc[rid]
    table(pd.DataFrame({"Field": ATTRS, "Original": row[ATTRS].values, "Normalized": list(canonical(row).values())}))

elif page in ("Entity Matching", "Review Queue"):
    if page == "Entity Matching":
        with st.expander("Operating matching policy"):
            st.caption("These thresholds control this portfolio. The operating ML model is fitted on 280 reference entities. Research cutoffs apply only to the separately fitted study model.")
            with st.form(f"policy-{key}-{cfg['revision']}"):
                algo = st.selectbox("Method", ["Deterministic", "Fuzzy", "ML"], index=["Deterministic","Fuzzy","ML"].index(method))
                review = st.number_input("Review threshold", 0.01, 0.99, low, step=.01)
                auto = st.number_input("Automatic threshold", .02, 1., high, step=.01)
                if st.form_submit_button("Apply policy", disabled=not (public_demo or user.role == "admin")):
                    save(settings=(algo, review, auto))
        states = st.multiselect("Pair status", sorted(pairs.Status.unique()), default=[s for s in ["Review","Automatic"] if s in set(pairs.Status)])
        shown = pairs[pairs.Status.isin(states)]
    else:
        cards([("Open review pairs", int(pending)), ("Share of candidates", f"{pending/max(len(pairs),1):.2%}"),
               ("Pairs decided by a reviewer", len(decisions))])
        shown = pairs[pairs.Status.eq("Review")]
    st.caption(f"{len(shown):,} pairs · {method} policy · review {low:.2f} · automatic {high:.2f}")
    if shown.empty:
        st.info("No pairs in this selection.")
    else:
        records = frame.set_index("record_id")
        names = records.name.replace("", "Unnamed company")
        search = st.text_input("Find a pair by company name or record ID").strip()
        if search:
            matching_ids = records.index[names.str.contains(search, case=False, regex=False)
                                         | records.index.str.contains(search, case=False, regex=False)]
            shown = shown[shown.a.isin(matching_ids) | shown.b.isin(matching_ids)]
        if len(shown):
            batch = st.number_input("Result page", 1, (len(shown)-1)//50+1, 1)
            batch_rows = shown.iloc[(batch-1)*50:batch*50]
            display = batch_rows[["a", "b", "Status", method]].assign(
                **{"Company A":batch_rows.a.map(names), "Company B":batch_rows.b.map(names)})
            table(display[["Company A","a","Company B","b","Status",method]]
                  .rename(columns={method:"Match score", "Status":"Review status"}), 220)
            index = st.selectbox("Inspect pair", list(batch_rows.index),
                                 format_func=lambda i: " / ".join(f"{names[rid]} ({rid})"
                                                                  for rid in (shown.at[i,'a'], shown.at[i,'b'])))
            row = shown.loc[index]
            pair = (row.a, row.b)
            left, right = (records.loc[rid] for rid in pair)
            ca, cb = canonical(left), canonical(right)
            compared = []
            for field in ATTRS:
                if not ca[field] or not cb[field]:
                    status = "Missing evidence"
                elif ca[field] == cb[field]:
                    status = "Agreement"
                elif field in {"verified_id","legal_unit"}:
                    status = "Protected conflict"
                else:
                    status = "Different values"
                compared.append((BUSINESS_LABELS[field],left[field],right[field],status))
            st.subheader("Pair evidence")
            st.caption(f"Record A · {names[row.a]} · {left.source} · {row.a} · updated {left.updated_at}  |  "
                       f"Record B · {names[row.b]} · {right.source} · {row.b} · updated {right.updated_at}")
            evidence_table = pd.DataFrame(compared, columns=["Attribute","Record A","Record B","Comparison"])
            colors = {"Agreement":"#DBF2EA", "Protected conflict":"#FCE0DD",
                      "Different values":"#FFF0D8", "Missing evidence":"#EDF2F6"}
            table(evidence_table.style.map(lambda value: f"background-color: {colors[value]}; color: #152B42",
                                           subset=["Comparison"]))
            with st.expander("Explain scores"):
                st.write(f"Deterministic {row.Deterministic:.2f} · Fuzzy {row.Fuzzy:.3f} · ML {row.ML:.3f}")
                st.caption("Deterministic uses an exact verified ID or exact name and address. Fuzzy weights name 56%, address 24%, city 9%, country 5%, legal unit 6%; an exact verified ID scores 1. Both rules veto conflicts.")
                table(pd.DataFrame({"Feature": FEATURES, "Evidence": row[FEATURES].astype(float).values,
                                    "ML log-odds contribution": model.coef_[0]*row[FEATURES].astype(float).values}))
                st.caption(f"ML intercept {model.intercept_[0]:.3f}. Positive contributions increase match confidence.")
            st.subheader("AI Match Assistant")
            protected = row.Status in {"Protected", "Rejected"}
            configured = not public_demo and not protected and provider_config() is not None
            st.caption("Live LLM available · sends numeric signals only" if configured else "Rule-based fallback · runs locally")
            if public_demo:
                st.caption("Advisory only. Submit a separate decision below. Changes stay in this session.")
            else:
                st.caption("Advisory only. A steward or admin must separately approve or override a match. Identity safeguards still apply.")
            advice_key = (key, cfg["revision"], pair)
            if st.button("Ask Match Assistant"):
                answer = explain(row, method, allow_provider=not public_demo, protected=protected)
                try:
                    storage.log_advice(DB, key, cfg["revision"], user, pair, answer)
                except ValueError as exc:
                    st.error(str(exc))
                else:
                    st.session_state.match_advice = (advice_key, answer)
            saved_advice = st.session_state.get("match_advice")
            if saved_advice and saved_advice[0] == advice_key:
                answer = saved_advice[1]
                mode = {"provider_validated":"Live LLM · validated evidence selection",
                        "fallback_unsupported":"Rule-based fallback · provider output failed validation",
                        "fallback_unavailable":"Rule-based fallback · provider unavailable"}.get(
                            answer["status"], "Rule-based fallback")
                st.caption(f"{mode} · Match advice {answer['prompt'].rsplit('-', 1)[-1]}")
                st.info(answer["guidance"])
                cited = ", ".join(f"{signal} ({answer['values'][signal]:.3g})" for signal in answer["evidence"])
                st.write("**Rationale** — " + (cited or "No positive comparison evidence is available."))
                missing = [BUSINESS_LABELS[k] for k in ATTRS if not ca[k] or not cb[k]]
                st.write(f"**Uncertainty** — {method} score {row[method]:.3f}. "
                         + (f"Incomplete fields: {', '.join(missing)}. " if missing else "")
                         + "Company identity still requires evidence review.")
            st.subheader("Submit review decision")
            with st.form(f"decision-{key}-{cfg['revision']}-{row.a}-{row.b}"):
                action = st.radio("Decision", ["Approve", "Reject", "Override"], horizontal=True)
                reason = st.text_input("Decision reason (required for override)", max_chars=1000)
                if st.form_submit_button("Save decision", disabled=not can_review):
                    save(pair=pair, action=action, reason=reason)
        else:
            st.info("No matching company names or record IDs.")

elif page == "Golden Records":
    query = st.text_input("Find a company by name")
    found = masters[masters.name.str.contains(query, case=False, regex=False)]
    table(found, 275)
    if len(found):
        names = found.set_index("golden_id").name.to_dict()
        gid = st.selectbox("Inspect golden record", found.golden_id, format_func=lambda g: f"{g} · {names[g]}")
        st.subheader("Attribute lineage")
        table(origins[origins.golden_id.eq(gid)].drop(columns="golden_id"))
        st.caption("Winner order: populated value, Registry > CRM > Vendor, newest update, most complete row, record ID.")
        st.caption("Priority can retain an older registry value over a newer CRM value. Lineage shows the winning source and alternatives. A populated field may still be inaccurate.")
        members = next(c for c in clusters if "G-"+c[0] == gid)
        st.subheader("Contributing records")
        table(frame[frame.record_id.isin(members)])
    if public_demo:
        st.caption("Use the table toolbar to download the displayed golden records.")
    else:
        st.download_button("Download golden records", spreadsheet_csv(masters), "golden_records.csv")

elif page == "Model Performance":
    st.write("Operating-model benchmark · 280 training entities / 120 evaluation entities")
    st.caption(f"Saved portfolio policy: {method} · review {low:.2f} · automatic {high:.2f}. The comparison below uses the saved automatic cutoff for each method.")
    if key != demo_key:
        st.info("Uploaded portfolios have no evaluation labels. This benchmark uses the reference portfolio.")
    report, missed, total = benchmark(demo()[4], truth, test_entities, high)
    cards([("Test pairs", f"{total:,}"), ("True pairs missed by blocking", missed), ("Score cutoff", f"{high:.2f}")])
    table(report)
    melted = report.melt(id_vars="Method", value_vars=["Precision", "Recall", "F1"], var_name="Metric", value_name="Value")
    comparison, matrix = st.columns(2, gap="small")
    with comparison, st.container(border=True):
        st.subheader("Method comparison")
        figure = px.bar(melted, x="Metric", y="Value", color="Method", barmode="group",
                        color_discrete_sequence=["#163955","#08796F","#B67532"], range_y=[0,1.05])
        figure.update_layout(legend=dict(orientation="h", title=None, y=-.2))
        chart(figure)
    with matrix, st.container(border=True):
        pick = st.selectbox("Confusion matrix", report.Method)
        m = report.set_index("Method").loc[pick]
        chart(px.imshow([[m.TN,m.FP],[m.FN,m.TP]], x=["Predict distinct","Predict match"],
                        y=["Actually distinct","Actually match"], text_auto=".0f", color_continuous_scale="Blues", aspect="auto"))
    st.caption("Models share the same blocked candidates and direct conflict veto. All unproposed pairs count as predicted distinct. Human decisions are excluded.")
    labels = pd.DataFrame(truth.items(), columns=["record_id", "true_entity_id"])
    labels["split"] = labels.true_entity_id.isin(test_entities).map({True: "test", False: "train"})
    train, validation, final = study_split(truth)
    labels["study_split"] = labels.true_entity_id.map({e: name for name, entities in
        [("train",train), ("validation",validation), ("final",final)] for e in entities})
    st.download_button("Download reference ground truth", labels.to_csv(index=False), "reference_ground_truth.csv")
    with st.expander("Confidence threshold simulator"):
        st.caption("Explore validation entities with the operating model and no manual decisions. Pair precision and recall precede clustering. Incorrect links include transitive links.")
        approach = st.selectbox("Simulated method", ["ML", "Fuzzy", "Deterministic"], index=["ML","Fuzzy","Deterministic"].index(method))
        cutoff = st.slider("Proposed automatic cutoff", .02, 1., high, .01)
        review_cutoff = st.slider("Proposed review cutoff", .01, round(cutoff-.01,2), min(low,round(cutoff-.01,2)), .01) if cutoff > .02 else .01
        comparisons = []
        for label, lower, upper in [("Current cutoffs", low, high), ("Proposed cutoffs", review_cutoff, cutoff)]:
            measured, routed, wrong, linked = simulate(approach, lower, upper)
            comparisons.append({"Scenario":label,"Review cutoff":lower,"Auto cutoff":upper,
                                "Pair precision":f"{measured.Precision:.1%}" if measured.TP+measured.FP else "—",
                                "Pair recall":f"{measured.Recall:.1%}","Candidate-pair automation":f"{routed['automation']:.1%}",
                                "Review backlog":routed["backlog"],"Incorrect linked pairs":wrong,
                                "Incorrect link share":f"{wrong/linked:.1%}" if linked else "—"})
        table(pd.DataFrame(comparisons))
        st.caption("Comparison uses the selected method in both scenarios. This simulator does not expose the final study set.")
    with st.expander("Validation-selected model study"):
        st.caption("Separate research model · 200 train / 120 validation / 80 final entities. Cutoffs maximize validation recall with zero observed false candidate matches or incorrect cluster links. The final set does not drive selection.")
        result = model_study()
        chosen = result["locked"].iloc[0]
        st.write(f"**Research pilot recommendation:** {chosen.Method} at {chosen.Cutoff:.2f} with the separately fitted research model.")
        st.caption("The saved operating model and policy are independent. Validate any cutoff on the model that will use it before applying it.")
        st.subheader("Final test at locked cutoffs")
        table(result["locked"].rename(columns={"Incorrect_cluster_links":"Incorrect cluster links",
                                              "Cluster_links":"All cluster links", "Automation":"Candidate-pair automation"}))
        st.subheader("Final test at the shared 0.95 cutoff")
        table(result["baseline"])
        cols = st.columns(2)
        with cols[0]:
            st.subheader("Validation precision–recall")
            active = result["curves"].query("TP + FP > 0").sort_values("Cutoff", ascending=False)
            chart(px.line(active, x="Recall", y="Precision", color="Method", hover_data=["Cutoff"], markers=True))
        with cols[1]:
            st.subheader("Validation threshold sensitivity")
            chart(px.line(result["curves"], x="Cutoff", y="F1", color="Method"))
        st.subheader("Blocking coverage")
        table(result["blocking"])
        st.subheader("ML reliability and signal quality")
        st.caption(f"Final eligible candidates only. Brier score {result['brier']:.4f}. Sparse bins and synthetic data limit calibration conclusions.")
        table(result["reliability"].rename(columns={"Mean_score":"Mean score","Observed_match_rate":"Observed match rate"}))
        st.caption("Signal means across true matches with and without a 0.95 ML prediction. Binary signals show agreement rates.")
        table(result["signals"])
    with st.expander("Prompt evaluation"):
        st.caption("Six labelled synthetic cases. Offline runs score the rules fallback.")
        offline = st.button("Run offline evaluation")
        provider = not public_demo and st.button("Evaluate configured provider", disabled=provider_config() is None)
        if offline or provider:
            results = pd.DataFrame(evaluate(allow_provider=provider))
            checks = rejection_checks()
            cards([("Delivered explanation accuracy", f"{results['Explanation correct'].mean():.0%}"),
                   ("Unsupported provider outputs blocked", int(results["Unsupported output blocked"].sum())),
                   ("Adversarial controls rejected", f"{sum(checks.values())}/{len(checks)}")])
            table(results)
            st.caption("Accuracy measures recommendation and required evidence against the rubric, including delivered fallback output. Path identifies accepted provider results and fallbacks.")
else:
    logs = pd.DataFrame(events[::-1])
    actions = st.multiselect("Event type", logs.action.unique(), default=list(logs.action.unique()))
    table(logs[logs.action.isin(actions)])
