from noise_detect.ui import board_html, level_color


def _snap():
    return {
        "H1": {"db": 66.0, "noise_pct": 40.0, "info_pct": 60.0, "n": 5},
        "H2": {"db": 0.0, "noise_pct": 0.0, "info_pct": 0.0, "n": 0},
        "Inconnu": {"db": 0.0, "noise_pct": 0.0, "info_pct": 0.0, "n": 0},
    }


def test_board_shows_people_and_marks_active_speaker():
    log = [{"personne": "H1", "dB": 66.0, "type": "information", "langue": "fr", "texte": "bonjour"}]
    out = board_html(_snap(), log, "Écoute en cours", 2)
    assert "H1" in out and "H2" in out and 'class="row active"' in out
    assert "Voix non reconnue" not in out          # ligne masquée tant qu'elle est vide
    assert "66 dB" in out and "40 %" in out and "60 %" in out


def test_text_is_escaped_and_errors_are_visible():
    log = [{"personne": "H1", "dB": 50.0, "type": "bruit", "langue": "ar", "texte": "<script>x</script>"}]
    out = board_html(_snap(), log, "ERREUR : OSError : DLL", 0)
    assert "<script>" not in out and "&lt;script&gt;" in out
    assert 'class="err"' in out


def test_level_colors():
    assert level_color(30) != level_color(70) != level_color(110)