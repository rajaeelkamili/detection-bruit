"""Outil de vérification de la transcription (check_transcription.py) : calculs sans Whisper."""
import numpy as np

import check_transcription as ct
from noise_detect.classify import Transcript


def test_identical_text_ignores_case_punctuation_and_apostrophes():
    assert ct.word_accuracy("Bonjour, aujourd'hui nous présentons notre projet d'IoT.",
                            "bonjour aujourd'hui nous présentons notre projet d'IOT") == 100.0


def test_esp32_written_differently_is_still_right():
    assert ct.word_accuracy("Le relais avec l'ESP32.", "le relais avec l'ESP-32") == 100.0


def test_one_wrong_word_out_of_five():
    assert ct.word_accuracy("un deux trois quatre cinq", "un deux trois quatre six") == 80.0


def test_missing_and_extra_words_are_errors():
    assert ct.word_accuracy("a b c d", "a c d") == 75.0
    assert ct.word_accuracy("a b", "a b c d e") == 0.0          # borné à 0


def test_arabic_diacritics_and_alef_variants_are_ignored():
    assert ct.word_accuracy("هذا النظام يقيس مستوى الضجيج", "هَذَا النِّظَام يقيس مستوي الضجيج") == 100.0


def test_mac_voice_list_is_parsed(monkeypatch):
    out = ("Amélie              fr_CA    # Bonjour\n"
           "Thomas              fr_FR    # Bonjour\n"
           "Majed               ar_001   # مرحبا\n"
           "Samantha            en_US    # Hello\n")

    class R:
        stdout = out

    monkeypatch.setattr(ct.subprocess, "run", lambda *a, **k: R())
    assert ct.mac_voices() == {"fr": "Thomas", "ar": "Majed", "en": "Samantha"}


def test_check_and_summary_with_a_fake_whisper():
    class FakeASR:
        last_passes = 1

        def transcribe(self, audio):
            return Transcript("le système mesure le niveau de bruit dans la salle", 0.05, -0.2, "fr")

    audio = (0.1 * np.sin(np.arange(32000) / 5)).astype(np.float32)
    r = ct.check(FakeASR(), "FR2", "fr", "Le système mesure le niveau de bruit dans la salle de classe.", audio, 16000)
    assert r["mots_justes_pct"] == 83.3 and r["verdict"] == "moyen"     # 2 mots manquants sur 12
    assert r["classement"] == "information" and r["langue_detectee"] == "fr"
    text = ct.summary([r])
    assert "83.3 %" in text and "1/1" in text
