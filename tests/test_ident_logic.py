import numpy as np
import test_identification as ti
from noise_detect import config as C
from noise_detect.speakers import SpeakerID

TRIALS = [
    {"true": "A", "scores": {"A": 0.90, "B": 0.40}},
    {"true": "B", "scores": {"A": 0.30, "B": 0.85}},
    {"true": "Inconnu", "scores": {"A": 0.50, "B": 0.45}},
]


def test_confusion_and_accuracy():
    m = ti.confusion(TRIALS, ["A", "B"], 0.75)
    assert m["A"]["A"] == 1 and m["B"]["B"] == 1 and m["Inconnu"]["Inconnu"] == 1
    acc = ti.accuracy_by_label(TRIALS, 0.75)
    assert acc["A"] == (1, 1) and acc["Inconnu"] == (1, 1)
    assert ti.predict({"A": 0.9, "B": 0.4}, 0.95) == "Inconnu"      # sous le seuil


def test_best_threshold_separates_when_possible():
    thr, frr, far = ti.best_threshold(TRIALS)
    assert 0.50 < thr < 0.85 and frr == 0 and far == 0


def test_best_threshold_reports_overlap():
    bad = TRIALS + [{"true": "A", "scores": {"A": 0.50, "B": 0.80}}]   # A reconnu comme B
    thr, frr, far = ti.best_threshold(bad)
    assert frr > 0 or far > 0


def test_speakerid_scores_and_threshold_with_fake_encoder():
    class Enc:
        def embed_utterance(self, wav):
            return np.array([1.0, 0.0])

    s = SpeakerID.__new__(SpeakerID)
    s.enc, s.profiles = Enc(), {"A": np.array([1.0, 0.0]), "B": np.array([0.0, 1.0])}
    audio = np.full(1600, 0.1, dtype=np.float32)
    assert s.scores(audio) == {"A": 1.0, "B": 0.0}
    assert s.identify(audio) == ("A", 1.0)
    old = C.SIM_THRESHOLD
    try:
        C.SIM_THRESHOLD = 1.5
        assert s.identify(audio)[0] == "Inconnu"
    finally:
        C.SIM_THRESHOLD = old


def test_noise_trials_are_not_identified_and_ignored_for_threshold():
    noise = {"true": "Inconnu", "scores": {"A": 5.0, "B": 4.0}, "forced": "Inconnu"}
    trials = TRIALS + [noise]
    assert ti.decision(noise, 0.75) == "Inconnu"                 # même si un profil a un score énorme
    assert ti.confusion(trials, ["A", "B"], 0.75)["Inconnu"]["Inconnu"] == 2
    thr, frr, far = ti.best_threshold(trials)
    assert 0.50 < thr < 0.85 and far == 0                        # le bruit à 5.0 ne fausse pas le seuil


def test_ranking_accuracy_ignores_threshold_noise_and_ties():
    trials = TRIALS + [
        {"true": "A", "scores": {"A": 0.1, "B": 0.7}},                       # mauvais classement
        {"true": "B", "scores": {"A": -50.0, "B": -50.0}},                   # tout rejeté : ne compte pas comme réussi
        {"true": "Inconnu", "scores": {"A": 9.0, "B": 1.0}, "forced": "Inconnu"},
    ]
    r = ti.ranking_accuracy(trials)
    assert r == {"A": (1, 2), "B": (1, 2)}