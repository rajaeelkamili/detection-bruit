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