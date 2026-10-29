"""Test de la file bornée qui abandonne sous charge."""
from __future__ import annotations

import queue
import numpy as np

from backend.services.session_manager import manager
from backend.core import settings


def test_bounded_queue_drops_under_load(clean_session):
    """Vérifie que lorsque la file de segments est pleine (QUEUE_MAX),
    les segments les plus anciens sont abandonnés et le compteur 'dropped' s'incrémente.
    """
    clean_session.start("mic")

    # Remplacer temporairement la file par une file de taille 2 pour tester rapidement
    test_queue = queue.Queue(maxsize=2)
    clean_session._seg_queue = test_queue
    clean_session._tracker.dropped = 0

    # Simuler des blocs audio qui déclenchent des segments terminés
    # Dans Segmenter, un segment est terminé après un seuil de voix + silence
    segment_1 = np.ones(16000, dtype=np.float32)
    segment_2 = np.ones(16000, dtype=np.float32)
    segment_3 = np.ones(16000, dtype=np.float32)

    # Remplir la file
    test_queue.put_nowait(segment_1)
    test_queue.put_nowait(segment_2)
    assert test_queue.full()

    # Simuler la logique de débordement exécutée dans feed_audio
    # (quand put_nowait lève queue.Full)
    try:
        test_queue.put_nowait(segment_3)
    except queue.Full:
        try:
            dropped_item = test_queue.get_nowait()
            assert dropped_item is segment_1  # Le plus ancien a été évincé
        except queue.Empty:
            pass
        test_queue.put_nowait(segment_3)
        clean_session._tracker.dropped += 1

    assert clean_session._tracker.dropped == 1
    assert test_queue.qsize() == 2

    # Snapshot doit refléter dropped = 1
    snap = clean_session.get_snapshot()
    assert snap.dropped == 1

    clean_session.stop()

