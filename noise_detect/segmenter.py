"""Découpage du flux audio en phrases (détection d'activité vocale).
Algorithme de VoiceTrack/app.py, extrait pour être testable."""
from collections import deque

import numpy as np

from . import config as C


class Segmenter:
    def __init__(self):
        self.pre = deque(maxlen=C.VAD_PREROLL_BLOCKS)
        self.seg, self.in_speech, self.sil, self.hits = [], False, 0, 0
        self.floor = 0.005                       # bruit de fond estimé

    def push(self, block):
        """block : float32 entre -1 et 1. Retourne (segment_terminé ou None, en_parole)."""
        block = np.asarray(block, dtype=np.float32)
        rms = float(np.sqrt(np.mean(block ** 2)))
        thr = max(self.floor * C.VAD_FLOOR_MULT, C.VAD_MIN_THR)
        done = None
        if not self.in_speech:
            self.pre.append(block)
            if rms > thr:
                self.hits += 1
            else:
                self.hits = 0
                self.floor = max(0.002, 0.97 * self.floor + 0.03 * rms)
            if self.hits >= 3:
                self.in_speech, self.seg, self.sil = True, list(self.pre), 0
        else:
            self.seg.append(block)
            self.sil = 0 if rms > thr * 0.7 else self.sil + 1
            if self.sil >= C.VAD_END_SILENCE_BLOCKS or len(self.seg) >= C.VAD_MAX_BLOCKS:
                audio = np.concatenate(self.seg)
                self.in_speech, self.hits, self.seg = False, 0, []
                self.pre.clear()
                if len(audio) >= C.VAD_MIN_SEG_S * C.SAMPLE_RATE:
                    done = audio
        return done, self.in_speech

    def snapshot(self):
        """Audio de la phrase en cours (None si personne ne parle) : sert aux sous-titres en direct."""
        return np.concatenate(self.seg) if self.in_speech and self.seg else None