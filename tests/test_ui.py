from noise_detect.ui import board_html, level_color, log_table, next_prev, room_label


def _snap():
    return {
        "Rajae": {"db": 66.0, "noise_pct": 40.0, "info_pct": 60.0, "n": 5},
        "Houda": {"db": 0.0, "noise_pct": 0.0, "info_pct": 0.0, "n": 0},
        "Inconnu": {"db": 0.0, "noise_pct": 0.0, "info_pct": 0.0, "n": 0},
    }


def _log(text="bonjour", type_="information"):
    return [{"personne": "Rajae", "dB": 66.0, "type": type_, "langue": "fr", "texte": text}]


def test_board_shows_people_active_speaker_and_last_words():
    out = board_html(_snap(), _log("bonjour à tous"), "Écoute en cours", 2)
    assert "Rajae" in out and "Houda" in out
    assert 'class="pc active"' in out and "PARLE" in out
    assert "bonjour à tous" in out
    assert "Voix non reconnue" not in out          # masquée tant qu'elle est vide
    assert "66" in out and "60 %" in out and "40 %" in out


def test_text_is_escaped_and_errors_are_visible():
    out = board_html(_snap(), _log("<script>x</script>", "bruit"), "ERREUR : OSError : DLL", 0)
    assert "<script>" not in out and "&lt;script&gt;" in out
    assert 'class="err"' in out
    assert "<script>" not in log_table(_log("<script>x</script>"))


def test_animation_starts_from_previous_values():
    snap, log = _snap(), _log()
    prev = next_prev({**snap, "Rajae": {**snap["Rajae"], "db": 30.0}}, log)
    out = board_html(snap, log, "Écoute en cours", 0, prev)
    assert "--from:25.0" in out and "--to:55.0" in out      # 30/120*100 puis 66/120*100


def test_helpers():
    assert level_color(30) != level_color(70) != level_color(110)
    assert "calme" in room_label(30) and "fort" in room_label(110)


def _history():
    # du plus récent au plus ancien, comme Tracker.log
    return [
        {"personne": "Houda", "dB": 70.0, "type": "bruit", "langue": "fr", "texte": "ok"},
        {"personne": "Rajae", "dB": 66.0, "type": "information", "langue": "fr", "texte": "bonjour"},
    ]


def test_timeline_marks_who_spoke_and_noise():
    snap = {**_snap(), "Houda": {"db": 70.0, "noise_pct": 100.0, "info_pct": 0.0, "n": 1}}
    out = board_html(snap, _history(), "Écoute en cours", 0)
    assert "Qui a parlé, et quand" in out
    assert out.count('class="cell on"') == 1            # Rajae : information
    assert out.count('class="cell on noise"') == 1      # Houda : bruit


def test_alert_above_100_db_and_presentation_mode():
    loud = [{"personne": "Rajae", "dB": 104.0, "type": "bruit", "langue": "fr", "texte": "x"}]
    assert 'class="alert"' in board_html(_snap(), loud, "Écoute", 0)
    assert 'class="alert"' not in board_html(_snap(), _log(), "Écoute", 0)
    assert board_html(_snap(), _log(), "Écoute", 0, big=True).startswith('<div class="stage big">')


def test_hero_kpis_donut_and_history_are_rendered():
    snap = {**_snap(), "Houda": {"db": 70.0, "noise_pct": 100.0, "info_pct": 0.0, "n": 1}}
    log = [{"personne": "Houda", "dB": 70.0, "type": "bavardage", "langue": "fr", "texte": "ok", "note": ""},
           {"personne": "Rajae", "dB": 66.0, "type": "information", "langue": "fr", "texte": "bonjour", "note": "relais"}]
    out = board_html(snap, log, "Écoute en cours", 0, labels={"information": 3, "bavardage": 1, "bruit": 0, "cri": 0})
    assert "EN DIRECT" in out and 'class="hero"' in out and 'class="donut"' in out
    assert "--to:75" in out                        # 75 % d'information (3 phrases sur 4), compteur animé
    assert out.count("<i title=") == 2             # une barre par phrase dans l'historique
    assert "Bavardage" in out


def test_stopped_and_error_states_in_hero():
    stopped = board_html(_snap(), _log(), "Arrêté", 0)
    assert "À L'ARRÊT" in stopped
    assert "ERREUR" in board_html(_snap(), _log(), "ERREUR : OSError", 0)


def test_voice_card_and_recording_panels():
    from noise_detect.ui import quick_html, recording_html, voice_card_html
    yes = voice_card_html("Rajae", 0, {"exists": True, "engine": "gmm", "when": 0, "frames": 1700, "quality": "Excellente"})
    no = voice_card_html("Houda", 1, {"exists": False, "engine": None, "when": None, "frames": None, "quality": ""})
    assert "Voix enregistrée" in yes and "Excellente" in yes and "Pas encore de voix" in no
    running = recording_html({"kind": "enroll", "name": "Rajae", "progress": 0.4, "remaining": 15, "level_db": 62,
                              "done": False, "error": None, "result": None})
    assert "parlez maintenant" in running and "15 s" in running and "Français" in running   # texte à lire
    done = recording_html({"kind": "enroll", "name": "Rajae", "progress": 1, "remaining": 0, "level_db": 0, "done": True,
                           "error": None, "result": {"quality": "Excellente", "db": 60.0, "warnings": ["Peu de voix"]}})
    assert "enregistrée" in done and "Peu de voix" in done
    assert "Enregistrement impossible" in recording_html({"kind": "enroll", "name": "R", "progress": 0, "remaining": 0,
                                                          "level_db": 0, "done": True, "error": "OSError : micro", "result": None})
    q = quick_html({"scores": {"Rajae": 3.0, "Houda": -0.5}, "who": "Rajae", "noise": False, "threshold": 1.0, "db": 60})
    assert "Reconnu : Rajae" in q
    assert "bruit" in quick_html({"scores": {"Rajae": 3.0}, "who": "Inconnu", "noise": True, "threshold": 1.0, "db": 60})


def test_immediate_feedback_while_speaking_and_latency_display():
    snap, log = _snap(), _log()
    speaking = board_html(snap, log, "Écoute en cours", 0, activity="speaking", latency=2.84)
    assert "Voix détectée" in speaking and "dernière analyse : 2.8 s" in speaking
    assert "Transcription en cours" in board_html(snap, log, "Écoute en cours", 0, activity="processing")
    assert 'class="act"' not in board_html(snap, log, "Écoute en cours", 0)


def test_timing_breakdown_is_displayed():
    timing = {"audio": 6.1, "acoustique": 0.1, "voix": 0.2, "texte": 10.3, "passes": 2}
    out = board_html(_snap(), _log(), "Écoute en cours", 0, latency=10.6, timing=timing)
    assert "phrase de 6.1 s" in out and "texte 10.3 s (2 passes)" in out and "voix 0.2 s" in out