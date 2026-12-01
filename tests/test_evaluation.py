"""Métriques de l'onglet « Évaluation » : confusion, FAR/FRR, EER, conditions, export."""
import csv
import io

from noise_detect import evaluation as ev

NAMES = ["A", "B"]

TRIALS = [
    {"true": "A", "scores": {"A": 0.90, "B": 0.40}, "condition": "C1"},
    {"true": "B", "scores": {"A": 0.30, "B": 0.85}, "condition": "C1"},
    {"true": "Inconnu", "scores": {"A": 0.50, "B": 0.45}, "condition": "C8"},
]


def test_confusion_accuracy_and_ranking():
    m = ev.confusion(TRIALS, NAMES, 0.75)
    assert m["A"]["A"] == 1 and m["B"]["B"] == 1 and m["Inconnu"]["Inconnu"] == 1
    acc = ev.accuracy_by_label(TRIALS, 0.75)
    assert acc["A"] == (1, 1) and acc["Inconnu"] == (1, 1)
    assert ev.predict({}, 0.75) == ev.UNKNOWN
    assert ev.predict({"A": 0.9, "B": 0.4}, 0.95) == ev.UNKNOWN
    assert ev.ranking_accuracy(TRIALS) == {"A": (1, 1), "B": (1, 1)}


def test_best_threshold_and_margin():
    thr, frr, far = ev.best_threshold(TRIALS)
    assert 0.50 < thr < 0.85 and frr == 0 and far == 0
    assert abs(ev.margins(TRIALS, 0.75) - 0.525) < 1e-9


def test_far_frr_eer_and_open_set_rates():
    s = ev.summary(TRIALS, NAMES, 0.75)
    assert s["n"] == 3 and s["correct"] == 3 and s["accuracy"] == 1.0
    assert s["frr"] == 0 and s["far"] == 0
    assert s["eer"] == 0 and s["eer_threshold"] is not None
    assert s["n_genuine"] == 2 and s["n_unknown"] == 1

    bad = TRIALS + [{"true": "A", "scores": {"A": 0.55, "B": 0.80}, "condition": "C2"}]
    s2 = ev.summary(bad, NAMES, 0.75)
    assert s2["accuracy"] == 0.75
    assert s2["per_speaker"]["A"]["ok"] == 1 and s2["per_speaker"]["A"]["n"] == 2
    assert s2["per_speaker"]["A"]["confused_with"] == {"B": 1}
    assert s2["eer"] is not None and s2["eer"] > 0


def test_forced_noise_is_always_rejected_and_not_an_impostor():
    noise = {"true": "Inconnu", "scores": {"A": 9.0, "B": 8.0}, "forced": ev.UNKNOWN}
    s = ev.summary(TRIALS + [noise], NAMES, 0.75)
    assert s["n_noise"] == 1 and s["noise_accept"] == 0
    assert s["unknown"]["n"] == 1                      # le bruit ne compte pas comme « inconnu »
    targets, impostors = ev.verification_pairs(TRIALS + [noise], NAMES)
    assert 9.0 not in impostors                        # le bruit ne fausse pas l'EER


def test_condition_summary_and_csv():
    by = ev.by_condition(TRIALS, NAMES, 0.75)
    assert list(by) == ["C1", "C8"]
    assert by["C1"]["n"] == 2 and by["C8"]["n"] == 1

    text = ev.to_csv(TRIALS, NAMES, 0.75)
    rows = list(csv.reader(io.StringIO(text), delimiter=";"))
    assert rows[0][:4] == ["condition", "vrai", "reconnu", "ok"]
    assert len(rows) == 4
    assert rows[1][0] == "C1" and rows[1][2] == "A"
    assert rows[3][2] == "Inconnu"


def test_plan_steps_round_robin_and_unknown():
    steps = ev.plan_steps(["A", "B"], 2, ["C1", "C7", "C8"])
    assert len(steps) == 11
    assert [s["true"] for s in steps[:4]] == ["A", "B", "A", "B"]     # round-robin
    assert steps[4]["condition"] == "C7" and steps[4]["other"] == "B"
    unknown = [s for s in steps if s["condition"] == "C8"]
    assert len(unknown) == 3 and all(s["true"] == ev.UNKNOWN for s in unknown)
    assert unknown[-1]["noise"] is True
    assert ev.estimate_seconds(steps) > 0


def test_save_and_load(tmp_path):
    meta = {"engine": "resemblyzer", "threshold": 0.75}
    p1 = ev.save_evaluation(TRIALS, meta, str(tmp_path))
    p2 = ev.save_evaluation(TRIALS, meta, str(tmp_path))
    assert p1 != p2
    loaded = ev.load_evaluations(str(tmp_path))
    assert len(loaded) == 2
    assert loaded[0]["meta"]["threshold"] == 0.75
    assert len(loaded[0]["trials"]) == 3
    assert ev.load_evaluations(str(tmp_path / "absent")) == []


def test_human_summary():
    trials = TRIALS + [{"true": "A", "scores": {}, "human": "A"},
                       {"true": "B", "scores": {}, "human": "A"}]
    hs = ev.human_summary(trials, 0.75)
    assert hs["ok"] == 1 and hs["n"] == 2 and hs["accuracy"] == 0.5
    assert hs["rows"][0]["ok_humain"] is True
    assert ev.human_summary(TRIALS, 0.75) is None


def test_empty_inputs_are_safe():
    s = ev.summary([], NAMES, 0.75)
    assert s["n"] == 0 and s["accuracy"] is None and s["eer"] is None
    assert ev.by_condition([], NAMES, 0.75) == {}
    assert ev.roc_points([], []) == [] and ev.eer([], []) == (None, None)
    assert ev.best_threshold([]) is None
    assert len(ev.to_csv([], NAMES, 0.75).strip().splitlines()) == 1


def test_evaluation_html_renders_dashboard():
    from noise_detect.ui import evaluation_html

    s = ev.summary(TRIALS, NAMES, 0.75)
    out = evaluation_html(s, ev.by_condition(TRIALS, NAMES, 0.75), engine="resemblyzer")
    assert 'class="evalhero"' in out and "evalgauge" in out
    assert "confmat" in out and "C1" in out and "C8" in out
    assert "resemblyzer" in out
    assert "Aucun essai" in evaluation_html(ev.summary([], NAMES, 0.75))


def test_active_engine_is_known():
    assert ev.active_engine("gmm") == "gmm"
    assert ev.active_engine() in {"gmm", "resemblyzer"}


