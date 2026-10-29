"""Gestionnaire de session — cœur du pipeline temps réel.

Responsabilités :
- Maintenir l'état de la session (Tracker de noise_detect/stats.py)
- Recevoir les chunks audio (du WebSocket ou d'un fichier WAV de démo)
- Segmenter le flux en phrases (Segmenter de noise_detect/segmenter.py)
- Traiter les segments dans un thread pool avec une file bornée
- Abandonner les segments trop anciens (compteur dropped)
- Diffuser les résultats vers les clients /ws/dashboard
"""
from __future__ import annotations

import asyncio
import logging
import queue
import random
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import numpy as np

from backend.core import settings
from backend.models.schemas import (
    Utterance,
    UtteranceLabel,
    SessionStatus,
    SpeakerStats,
    SessionSnapshot,
)
from backend.services.ws_manager import dashboard_manager

logger = logging.getLogger("soundscope.session")

# Cache des modèles lourds (Whisper, SpeakerID) — chargés une seule fois
_MODEL_CACHE: dict[str, Any] = {}
_LOAD_LOCK = threading.Lock()


def _load_models():
    """Charge Whisper et le moteur d'identification vocale (une seule fois)."""
    from noise_detect import asr as asr_mod
    from noise_detect.speakers import make_speaker_id

    with _LOAD_LOCK:
        if "asr" not in _MODEL_CACHE:
            _MODEL_CACHE["asr"] = asr_mod.ASR()
        return make_speaker_id(), _MODEL_CACHE["asr"]


class SessionManager:
    """Singleton gérant la session d'écoute en cours."""

    def __init__(self):
        self._tracker = None
        self._status = SessionStatus.idle
        self._mode = None
        self._stop_event = threading.Event()
        self._seg_queue: queue.Queue | None = None
        self._worker_thread: threading.Thread | None = None
        self._demo_thread: threading.Thread | None = None
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="pipeline")
        self._segmenter = None
        self._spk = None
        self._asr = None
        self._lock = threading.Lock()

    # --- Propriétés -------------------------------------------------------

    @property
    def is_running(self) -> bool:
        return self._status == SessionStatus.running

    @property
    def status(self) -> SessionStatus:
        return self._status

    @property
    def tracker(self):
        return self._tracker

    # --- Démarrage / Arrêt ------------------------------------------------

    def start(self, mode: str = "mic") -> str:
        """Démarre une nouvelle session. Retourne un message de statut."""
        if self.is_running:
            return "Session déjà en cours"

        from noise_detect.stats import Tracker
        from noise_detect.segmenter import Segmenter

        self._stop_event.clear()
        self._tracker = Tracker(settings.SPEAKERS)
        self._segmenter = Segmenter()
        self._seg_queue = queue.Queue(maxsize=settings.QUEUE_MAX)
        self._mode = mode

        if mode == "demo":
            self._status = SessionStatus.running
            self._demo_thread = threading.Thread(
                target=self._run_demo, daemon=True, name="demo"
            )
            self._demo_thread.start()
            msg = "Session démo démarrée"
        else:
            # Mode mic : les modèles sont chargés dans le worker
            self._status = SessionStatus.loading
            self._worker_thread = threading.Thread(
                target=self._run_worker, daemon=True, name="pipeline-worker"
            )
            self._worker_thread.start()
            msg = "Session micro démarrée (chargement des modèles…)"

        self._broadcast_status(self._status, msg)
        return msg

    def stop(self) -> str:
        """Arrête la session en cours."""
        self._stop_event.set()
        self._status = SessionStatus.stopped
        self._broadcast_status(SessionStatus.stopped, "Session arrêtée")
        return "Session arrêtée"

    # --- Réception audio (appelé par le router WebSocket) -----------------

    def feed_audio(self, pcm_int16: bytes):
        """Reçoit un chunk audio binaire (Int16 LE, mono, 16 kHz) du navigateur.

        Convertit en float32, alimente le segmenter, et enfile les segments
        complets dans la file bornée.
        """
        if not self.is_running or self._segmenter is None:
            return

        # Conversion Int16 → float32 [-1, 1]
        samples = np.frombuffer(pcm_int16, dtype=np.int16).astype(np.float32) / 32768.0

        # Découper en blocs de taille BLOCK pour le segmenter
        block_size = settings.BLOCK
        offset = 0
        while offset < len(samples):
            block = samples[offset : offset + block_size]
            if len(block) < block_size:
                # Padding du dernier bloc si nécessaire
                block = np.pad(block, (0, block_size - len(block)))
            offset += block_size

            done, speaking = self._segmenter.push(block)

            if self._tracker:
                self._tracker.speaking = speaking
                self._tracker.pending = (
                    self._seg_queue.qsize() if self._seg_queue else 0
                )

            if done is not None and self._seg_queue is not None:
                try:
                    self._seg_queue.put_nowait(done)
                except queue.Full:
                    # Abandonner le plus ancien segment
                    try:
                        self._seg_queue.get_nowait()
                    except queue.Empty:
                        pass
                    self._seg_queue.put_nowait(done)
                    if self._tracker:
                        self._tracker.dropped = getattr(self._tracker, "dropped", 0) + 1

    # --- Worker de traitement (thread) ------------------------------------

    def _run_worker(self):
        """Thread principal : charge les modèles puis traite les segments."""
        try:
            self._spk, self._asr = _load_models()
            self._status = SessionStatus.running
            ready_msg = (
                f"Écoute en cours · voix : {self._spk.name} · "
                f"Whisper {self._asr.model_name}"
            )
            if self._tracker:
                self._tracker.status = ready_msg
            self._broadcast_status(SessionStatus.running, ready_msg)
        except Exception as e:
            self._status = SessionStatus.error
            self._broadcast_error(f"Erreur chargement modèles : {e}")
            return

        while not self._stop_event.is_set():
            try:
                segment = self._seg_queue.get(timeout=0.5)
            except queue.Empty:
                continue

            if self._tracker:
                self._tracker.processing = True
            t0 = time.time()
            try:
                utterance = self._process_segment(segment)
                if utterance:
                    self._broadcast_utterance(utterance)
            except Exception as e:
                logger.error("Erreur traitement segment : %s", e)
                self._broadcast_error(f"Segment ignoré : {e}")
            finally:
                if self._tracker:
                    self._tracker.processing = False
                    self._tracker.last_proc_s = time.time() - t0

    def _process_segment(self, audio: np.ndarray) -> Utterance | None:
        """Traite un segment audio complet : dB, acoustique, locuteur, transcription, décision.

        Wrape noise_detect.pipeline.process_segment sans le réécrire.
        """
        from noise_detect.pipeline import process_segment

        # Synchroniser les réglages runtime vers le tracker
        if self._tracker:
            self._tracker.topic_text = settings.topic_text
            self._tracker.use_lexicon = settings.use_lexicon
            self._tracker.anchors = settings.anchors

        counted = process_segment(audio, self._tracker, self._spk, self._asr)
        if not counted or not self._tracker:
            return None

        # Récupérer la dernière entrée du log (celle qu'on vient d'ajouter)
        with self._tracker.lock:
            if not self._tracker.log:
                return None
            entry = self._tracker.log[0]  # le plus récent (appendleft)

        return Utterance(
            id=uuid.uuid4().hex[:8],
            timestamp=time.time(),
            speaker=entry["personne"],
            db_level=entry["dB"],
            duration_s=entry.get("dur", 0.0),
            transcript=entry.get("texte", ""),
            label=self._map_label(entry.get("type", "bruit")),
            language=entry.get("langue", "?"),
            note=entry.get("note", ""),
        )

    @staticmethod
    def _map_label(raw: str) -> UtteranceLabel:
        """Mappe les labels du code existant vers l'enum Pydantic."""
        mapping = {
            "information": UtteranceLabel.information,
            "bavardage": UtteranceLabel.bavardage,
            "bruit": UtteranceLabel.bruit,
            "cri": UtteranceLabel.cri,
        }
        return mapping.get(raw, UtteranceLabel.bruit)

    # --- Mode démo --------------------------------------------------------

    def _run_demo(self):
        """Simule des données réalistes (repris de noise_detect.pipeline.run_demo)."""
        from noise_detect.pipeline import DEMO_LINES

        while not self._stop_event.is_set():
            who = random.choice(settings.SPEAKERS)
            text, label = random.choice(DEMO_LINES)
            db = random.uniform(40, 95)
            dur = random.uniform(2.0, 5.0)

            if self._tracker:
                self._tracker.topic_text = settings.topic_text
                self._tracker.use_lexicon = settings.use_lexicon
                self._tracker.anchors = settings.anchors
                self._tracker.add(who, db, label, text, "demo", dur=dur)

            utterance = Utterance(
                id=uuid.uuid4().hex[:8],
                timestamp=time.time(),
                speaker=who,
                db_level=round(db, 1),
                duration_s=round(dur, 2),
                transcript=text,
                label=self._map_label(label),
                language="demo",
                note="",
            )
            self._broadcast_utterance(utterance)
            time.sleep(random.uniform(0.8, 2.0))

    # --- Traitement WAV (mode démo fichier) --------------------------------

    def process_wav_file(self, wav_bytes: bytes) -> str:
        """Traite un fichier WAV complet en mode démo. Retourne un message."""
        import io
        import wave

        if self._tracker is None:
            from noise_detect.stats import Tracker
            self._tracker = Tracker(settings.SPEAKERS)

        try:
            with wave.open(io.BytesIO(wav_bytes), "rb") as wf:
                n_channels = wf.getnchannels()
                sampwidth = wf.getsampwidth()
                framerate = wf.getframerate()
                frames = wf.readframes(wf.getnframes())
        except Exception as e:
            return f"Erreur lecture WAV : {e}"

        # Conversion en float32 mono 16 kHz
        audio = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0
        if n_channels > 1:
            audio = audio.reshape(-1, n_channels).mean(axis=1)

        # Rééchantillonnage simple si nécessaire
        if framerate != settings.SAMPLE_RATE:
            ratio = settings.SAMPLE_RATE / framerate
            indices = np.arange(0, len(audio), 1 / ratio).astype(int)
            indices = indices[indices < len(audio)]
            audio = audio[indices]

        # Alimente le pipeline comme si c'était du streaming
        self.feed_audio((audio * 32768).clip(-32768, 32767).astype(np.int16).tobytes())
        return f"WAV traité : {len(audio) / settings.SAMPLE_RATE:.1f} s"

    # --- Snapshot ---------------------------------------------------------

    def get_snapshot(self) -> SessionSnapshot:
        """Retourne l'état complet de la session."""
        if self._tracker is None:
            return SessionSnapshot(status=self._status)

        snap, _ = self._tracker.snapshot()
        speakers = {}
        for name, s in snap.items():
            speakers[name] = SpeakerStats(
                name=name,
                n_utterances=s["n"],
                avg_db=round(s["db"], 1),
                info_pct=round(s["info_pct"], 1),
                noise_pct=round(s["noise_pct"], 1),
                total_duration_s=round(s["duree_s"], 1),
                info_duration_pct=round(s["info_dur_pct"], 1),
                noise_duration_pct=round(s["bruit_dur_pct"], 1),
            )

        # Historique borné (derniers 500)
        history_raw = self._tracker.history_copy()[-500:]
        history = [
            Utterance(
                id=uuid.uuid4().hex[:8],
                timestamp=h["t"],
                speaker=h["personne"],
                db_level=h["dB"],
                duration_s=h.get("dur", 0.0),
                transcript=h.get("texte", ""),
                label=self._map_label(h.get("type", "bruit")),
                language="?",
                note="",
            )
            for h in history_raw
        ]

        return SessionSnapshot(
            status=self._status,
            mode=self._mode,
            speakers=speakers,
            dropped=getattr(self._tracker, "dropped", 0),
            history=history,
        )

    # --- Broadcast vers /ws/dashboard -------------------------------------

    def _broadcast_utterance(self, utterance: Utterance):
        dashboard_manager.broadcast_from_thread(
            {"type": "utterance", "data": utterance.model_dump()}
        )

    def _broadcast_status(self, status: SessionStatus, message: str = ""):
        dashboard_manager.broadcast_from_thread(
            {"type": "status", "status": status.value, "message": message}
        )

    def _broadcast_error(self, message: str, detail: str = ""):
        dashboard_manager.broadcast_from_thread(
            {"type": "error", "message": message, "detail": detail}
        )

    def broadcast_snapshot(self):
        """Envoie un snapshot complet à tous les clients dashboard (thread-safe)."""
        snapshot = self.get_snapshot()
        dashboard_manager.broadcast_from_thread(
            {"type": "snapshot", "data": snapshot.model_dump()}
        )


# Instance unique (singleton)
manager = SessionManager()

