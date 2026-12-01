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

import json
import logging
import os
import queue
import random
import threading
import time
from typing import Any

import numpy as np

from backend.core import settings
from backend.models.schemas import (
    Utterance,
    UtteranceLabel,
    SessionStatus,
    SpeakerStats,
    SessionSnapshot,
    LiveCaption,
)
from backend.services.ws_manager import dashboard_manager

logger = logging.getLogger("soundscope.session")

# Cache des modèles lourds (Whisper, SpeakerID) — chargés une seule fois
_MODEL_CACHE: dict[str, Any] = {}
_LOAD_LOCK = threading.Lock()
# État du chargement, exposé par /health : not_loaded | loading | ready | error
MODELS_STATE: dict[str, str] = {"state": "not_loaded", "error": ""}

# Une séance « active » : en cours, ou en train de charger les modèles.
# (Avant, seul « running » comptait : un 2e clic pendant le chargement lançait un 2e worker.)
_ACTIVE = (SessionStatus.running, SessionStatus.loading)


def _load_models():
    """Charge Whisper et le moteur d'identification vocale (une seule fois)."""
    from noise_detect import asr as asr_mod
    from noise_detect.speakers import make_speaker_id

    with _LOAD_LOCK:
        if "asr" not in _MODEL_CACHE:
            MODELS_STATE.update(state="loading", error="")
            try:
                _MODEL_CACHE["asr"] = asr_mod.ASR()
            except Exception as e:
                MODELS_STATE.update(state="error", error=f"{type(e).__name__}: {e}")
                raise
        spk = make_speaker_id()
        MODELS_STATE.update(state="ready", error="")
        return spk, _MODEL_CACHE["asr"]


def preload_models():
    """Charge Whisper en arrière-plan dès le démarrage du backend : le premier clic sur
    « Démarrer » n'attend plus plusieurs minutes devant le public."""
    def work():
        try:
            _load_models()
            logger.info("Modèles préchargés (Whisper prêt)")
        except Exception as e:
            logger.warning("Préchargement des modèles impossible : %s", e)

    threading.Thread(target=work, daemon=True, name="preload-models").start()


class SessionManager:
    """Singleton gérant la session d'écoute en cours."""

    def __init__(self):
        self._tracker = None
        self._status = SessionStatus.idle
        self._mode = None
        # Un événement d'arrêt NEUF par séance : réutiliser le même (clear()) réveillait les
        # threads de la séance précédente, qui consommaient alors la file de la nouvelle.
        self._stop_event = threading.Event()
        self._ready_event = threading.Event()     # modèles chargés pour la séance en cours
        self._seg_queue: queue.Queue | None = None
        self._worker_thread: threading.Thread | None = None
        self._demo_thread: threading.Thread | None = None
        self._segmenter = None
        self._started_at: float | None = None
        self._spk = None
        self._asr = None
        self._lock = threading.Lock()
        self._live = None          # LiveCaptioner (sous-titres en direct) ou None
        self._live_since = 0
        self._carry = np.zeros(0, dtype=np.float32)   # échantillons en attente d'un bloc complet

    # --- Propriétés -------------------------------------------------------

    @property
    def is_running(self) -> bool:
        return self._status == SessionStatus.running

    @property
    def is_active(self) -> bool:
        """En cours OU en train de charger les modèles."""
        return self._status in _ACTIVE

    @property
    def status(self) -> SessionStatus:
        return self._status

    @property
    def tracker(self):
        return self._tracker

    # --- Démarrage / Arrêt ------------------------------------------------

    def start(self, mode: str = "mic") -> str:
        """Démarre une nouvelle session (mode « mic », « demo » ou « file »). Retourne un message."""
        from noise_detect.stats import Tracker
        from noise_detect.segmenter import Segmenter

        with self._lock:
            if self.is_active:
                return "Session déjà en cours"

            stop = threading.Event()
            ready = threading.Event()
            self._stop_event, self._ready_event = stop, ready
            self._tracker = Tracker(settings.SPEAKERS)
            self._segmenter = Segmenter()
            seg_q: queue.Queue = queue.Queue(maxsize=settings.QUEUE_MAX)
            self._seg_queue = seg_q
            if self._live is not None and hasattr(self._live, "close"):
                self._live.close()
            self._live = None
            self._live_since = 0
            self._carry = np.zeros(0, dtype=np.float32)
            self._mode = mode
            self._started_at = time.time()

            if mode == "demo":
                self._status = SessionStatus.running
                ready.set()
                self._demo_thread = threading.Thread(
                    target=self._run_demo, args=(stop,), daemon=True, name="demo"
                )
                self._demo_thread.start()
                msg = "Session démo démarrée"
            else:
                # Mode mic / file : les modèles sont chargés dans le worker
                self._status = SessionStatus.loading
                self._worker_thread = threading.Thread(
                    target=self._run_worker, args=(stop, ready, seg_q), daemon=True,
                    name="pipeline-worker",
                )
                self._worker_thread.start()
                msg = ("Analyse du fichier démarrée (chargement des modèles…)" if mode == "file"
                       else "Session micro démarrée (chargement des modèles…)")

        self._broadcast_status(self._status, msg)
        return msg

    def stop(self, message: str = "Session arrêtée", _only_if: threading.Event | None = None) -> str:
        """Arrête la session en cours et l'enregistre (dossier sessions/).

        `_only_if` : n'arrêter que si la séance en cours est toujours celle-là (utilisé par
        l'analyse de fichier, pour ne pas arrêter une séance lancée entre-temps)."""
        with self._lock:
            if _only_if is not None and self._stop_event is not _only_if:
                return message
            was_active = self.is_active
            self._stop_event.set()
            if self._live is not None and hasattr(self._live, "close"):
                self._live.close()
            self._live = None
            self._status = SessionStatus.stopped
        if was_active:
            self._save_session()
        self._broadcast_status(SessionStatus.stopped, message)
        return message

    def reload_speakers(self):
        """Relit les profils vocaux pendant une séance (après un ajout, une suppression ou
        un nouvel enregistrement). Avant, il fallait arrêter puis relancer la séance."""
        if self._spk is None or not self.is_active:
            return

        def work():
            try:
                from noise_detect.speakers import make_speaker_id
                spk = make_speaker_id()
                self._spk = spk
                live = self._live
                if live is not None and hasattr(live, "spk"):
                    live.spk = spk
                if self._tracker is not None:
                    for name in settings.SPEAKERS:
                        self._tracker.ensure_speaker(name)
                logger.info("Profils vocaux rechargés pendant la séance")
            except Exception as e:
                logger.warning("Rechargement des profils vocaux impossible : %s", e)

        threading.Thread(target=work, daemon=True, name="reload-speakers").start()

    # --- Enregistrement des séances -----------------------------------------

    def _save_session(self):
        """Écrit la séance terminée en JSON dans sessions/ (les données simulées ne sont pas gardées)."""
        tracker = self._tracker
        if tracker is None or self._mode == "demo":
            return
        history = tracker.history_copy()
        if not history:
            return
        try:
            stats, _ = tracker.snapshot()
            started = self._started_at or history[0]["t"]
            os.makedirs(settings.SESSIONS_DIR, exist_ok=True)
            name = time.strftime("seance_%Y%m%d_%H%M%S", time.localtime(started)) + ".json"
            data = {
                "mode": self._mode,
                "started_at": started,
                "ended_at": time.time(),
                "dropped": getattr(tracker, "dropped", 0),
                "speakers": stats,
                "history": history,
            }
            with open(os.path.join(settings.SESSIONS_DIR, name), "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=1)
            logger.info("Séance enregistrée : %s", name)
        except Exception as e:                         # ne jamais bloquer l'arrêt
            logger.warning("Enregistrement de la séance impossible : %s", e)

    # --- Réception audio (appelé par le router WebSocket) -----------------

    def feed_audio(self, pcm_int16: bytes, wait: bool = False):
        """Reçoit un chunk audio binaire (Int16 LE, mono, 16 kHz) du navigateur.

        Convertit en float32, alimente le segmenter, et enfile les segments
        complets dans la file bornée. En direct (wait=False), la plus ancienne
        phrase est abandonnée si la file est pleine ; pour un fichier (wait=True),
        on attend qu'une place se libère : aucune phrase n'est perdue.
        """
        if not self.is_running or self._segmenter is None:
            return

        # Conversion Int16 → float32 [-1, 1]
        samples = np.frombuffer(pcm_int16, dtype=np.int16).astype(np.float32) / 32768.0

        # Découper en blocs de taille BLOCK pour le segmenter. Le reste d'un paquet
        # est gardé pour le suivant : compléter avec des zéros insérerait des
        # silences artificiels dans la parole (≈ 22 % pour des paquets de 100 ms).
        block_size = settings.BLOCK
        if self._carry.size:
            samples = np.concatenate([self._carry, samples])
        n_full = len(samples) // block_size
        self._carry = samples[n_full * block_size :]
        for i in range(n_full):
            block = samples[i * block_size : (i + 1) * block_size]

            done, speaking = self._segmenter.push(block)

            if self._tracker:
                self._tracker.speaking = speaking
                self._tracker.pending = (
                    self._seg_queue.qsize() if self._seg_queue else 0
                )
            self._push_live(speaking)
            if self._live is not None and hasattr(self._live, "feed"):
                # texte provisoire en flux continu (Vosk), seulement pendant la parole
                self._live.feed((np.clip(block, -1, 1) * 32767).astype(np.int16).tobytes(), speaking)

            if done is not None and self._seg_queue is not None:
                if wait:
                    self._put_waiting(self._seg_queue, done, self._stop_event)
                    continue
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

    @staticmethod
    def _put_waiting(seg_q: queue.Queue, item, stop: threading.Event):
        """Ajoute à la file en attendant une place (sauf si la séance s'arrête)."""
        while not stop.is_set():
            try:
                seg_q.put(item, timeout=0.5)
                return
            except queue.Full:
                continue

    # --- Sous-titres en direct (texte provisoire) ---------------------------

    def _start_live_captions(self, stop: threading.Event):
        """Texte provisoire : Vosk en flux continu s'il est installé, sinon Whisper (LIVE_CAPTIONS=1)."""
        from noise_detect import config as C

        if self._tracker is None:
            return
        try:
            from noise_detect.stream_asr import StreamCaptioner, find_model
        except ImportError as e:                       # vosk absent : pas de texte en flux continu
            logger.info("Vosk non installé (%s) : texte provisoire par Whisper si LIVE_CAPTIONS=1", e)
            StreamCaptioner, find_model = None, lambda: None
        model = find_model()
        if model:
            try:
                self._live = StreamCaptioner(
                    model, self._tracker, self._spk, stop, self._broadcast_live
                )
                logger.info("Sous-titres en flux continu (Vosk) : %s", model)
                return
            except Exception as e:
                logger.warning("Vosk indisponible, repli sur Whisper : %s", e)
        if not C.LIVE_CAPTIONS:
            return
        from noise_detect.pipeline import LiveCaptioner

        self._live = LiveCaptioner(self._tracker, self._spk, self._asr)
        threading.Thread(target=self._run_live, args=(stop,), daemon=True, name="live-captions").start()

    def _clear_live(self):
        """Fin de traitement d'une phrase : le texte provisoire disparaît."""
        if hasattr(self._live, "reset_who"):
            self._live.reset_who()
        if self._tracker is not None and getattr(self._tracker, "live", None):
            self._tracker.live = None
            dashboard_manager.broadcast_from_thread({"type": "live", "who": "", "text": ""})

    def _run_live(self, stop: threading.Event):
        """Transcrit le dernier extrait reçu et diffuse le texte provisoire."""
        live = self._live
        while live is not None and live is self._live and not stop.is_set():
            if live.step() and self._tracker is not None and self._tracker.live:
                self._broadcast_live(self._tracker.live)

    def _push_live(self, speaking: bool):
        """Toutes les ~LIVE_EVERY_S de parole, envoie l'extrait en cours au transcripteur provisoire."""
        if self._live is None or self._segmenter is None:
            return
        from noise_detect import config as C

        if not speaking:
            self._live_since = 0
            return
        self._live_since += 1
        every = max(1, int(C.LIVE_EVERY_S * C.SAMPLE_RATE / C.BLOCK))
        if self._live_since < every:
            return
        self._live_since = 0
        snap = self._segmenter.snapshot()
        if snap is not None and len(snap) >= C.LIVE_MIN_S * C.SAMPLE_RATE:
            self._live.submit(snap)

    # --- Worker de traitement (thread) ------------------------------------

    def _run_worker(self, stop: threading.Event, ready: threading.Event, seg_q: queue.Queue):
        """Thread principal : charge les modèles puis traite les segments.

        `stop`, `ready` et `seg_q` appartiennent à CETTE séance : si l'on arrête puis relance,
        ce thread s'arrête de lui-même sans toucher à la séance suivante."""
        try:
            spk, asr = _load_models()
        except Exception as e:
            logger.exception("Chargement des modèles impossible")
            with self._lock:
                if self._stop_event is stop and not stop.is_set():
                    self._status = SessionStatus.error
            stop.set()                                  # libère les threads de cette séance
            self._broadcast_error(f"Erreur chargement modèles : {e}")
            return

        with self._lock:
            if stop.is_set() or self._stop_event is not stop:
                return                                  # séance arrêtée pendant le chargement
            self._spk, self._asr = spk, asr
            self._status = SessionStatus.running
        ready_msg = f"Écoute en cours · voix : {spk.name} · Whisper {asr.model_name}"
        if self._tracker:
            self._tracker.status = ready_msg
        self._broadcast_status(SessionStatus.running, ready_msg)
        if self._mode != "file":                        # pas de sous-titres pour un fichier
            self._start_live_captions(stop)
        ready.set()

        while not stop.is_set():
            try:
                segment = seg_q.get(timeout=0.5)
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
                self._clear_live()
                seg_q.task_done()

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
            id=entry.get("id", ""),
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

    def _run_demo(self, stop: threading.Event):
        """Simule des données réalistes (repris de noise_detect.pipeline.run_demo)."""
        from noise_detect.pipeline import DEMO_LINES

        while not stop.is_set():
            who = random.choice(settings.SPEAKERS)
            text, label = random.choice(DEMO_LINES)
            db = random.uniform(40, 95)
            dur = random.uniform(2.0, 5.0)

            tracker = self._tracker
            if tracker is None or stop.is_set():
                return
            self._demo_live_preview(who, text, stop)
            tracker.topic_text = settings.topic_text
            tracker.use_lexicon = settings.use_lexicon
            tracker.anchors = settings.anchors
            uid = tracker.add(who, db, label, text, "demo", dur=dur)
            tracker.live = None

            utterance = Utterance(
                id=uid,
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
            stop.wait(random.uniform(0.8, 2.0))

    def _demo_live_preview(self, who: str, text: str, stop: threading.Event):
        """Simule le texte provisoire (mot après mot) avant la phrase finale."""
        words = text.split()
        step = max(1, len(words) // 3)
        for k in range(step, len(words), step):
            if stop.is_set():
                return
            self._tracker.live = {"who": who, "text": " ".join(words[:k]), "t": time.time()}
            self._broadcast_live(self._tracker.live)
            time.sleep(0.5)

    # --- Analyse d'un fichier WAV ------------------------------------------

    def process_wav_file(self, wav_bytes: bytes) -> str:
        """Analyse un fichier WAV avec le vrai moteur (Whisper + voix), comme s'il venait du micro.

        Avant, l'envoi d'un fichier démarrait le mode démo : on voyait des phrases
        INVENTÉES et le fichier n'était jamais analysé. Lève ValueError (fichier illisible)
        ou RuntimeError (une séance micro est en cours)."""
        from backend.services.audio_utils import wav_to_float32

        audio = wav_to_float32(wav_bytes, settings.SAMPLE_RATE)
        if audio.size == 0:
            raise ValueError("Fichier WAV vide")
        if self.is_active and self._mode == "mic":
            raise RuntimeError("Une séance micro est en cours : arrêtez-la avant d'analyser un fichier.")
        if self.is_active:
            self.stop()
        self.start("file")
        stop, ready, seg_q = self._stop_event, self._ready_event, self._seg_queue
        threading.Thread(target=self._feed_file, args=(audio, stop, ready, seg_q),
                         daemon=True, name="wav-file").start()
        return f"Analyse du fichier lancée : {len(audio) / settings.SAMPLE_RATE:.1f} s d'audio"

    def _feed_file(self, audio: np.ndarray, stop: threading.Event, ready: threading.Event,
                   seg_q: queue.Queue):
        """Envoie le fichier par paquets de 100 ms, en attendant le traitement (aucune phrase perdue)."""
        while not ready.wait(timeout=0.5):              # chargement des modèles
            if stop.is_set():
                return
        pcm = (np.clip(audio, -1.0, 1.0) * 32767).astype(np.int16)
        step = settings.SAMPLE_RATE // 10
        for i in range(0, len(pcm), step):
            if stop.is_set():
                return
            self.feed_audio(pcm[i:i + step].tobytes(), wait=True)
        # 1 s de silence pour clore la dernière phrase
        self.feed_audio(np.zeros(settings.SAMPLE_RATE, dtype=np.int16).tobytes(), wait=True)
        while seg_q.unfinished_tasks and not stop.is_set():
            time.sleep(0.2)
        if not stop.is_set():
            self.stop("Analyse du fichier terminée", _only_if=stop)

    # --- Snapshot ---------------------------------------------------------

    def get_snapshot(self, include_history: bool = True) -> SessionSnapshot:
        """Retourne l'état complet de la session.

        include_history=False pour les snapshots périodiques : l'historique arrive déjà
        phrase par phrase (messages « utterance ») ; le renvoyer en entier toutes les
        5 s à chaque client était lourd, surtout sur le téléphone."""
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

        live = getattr(self._tracker, "live", None)
        if live and time.time() - live["t"] > 6:      # texte provisoire périmé
            live = None

        # Historique borné (derniers 500). L'identifiant est celui donné à la phrase lors de son
        # analyse : avant, un nouvel identifiant était tiré à chaque snapshot.
        history_raw = self._tracker.history_copy()[-500:] if include_history else []
        history = [
            Utterance(
                id=h.get("id", f"h{i}"),
                timestamp=h["t"],
                speaker=h["personne"],
                db_level=h["dB"],
                duration_s=h.get("dur", 0.0),
                transcript=h.get("texte", ""),
                label=self._map_label(h.get("type", "bruit")),
                language=h.get("langue", "?"),
                note=h.get("note", ""),
            )
            for i, h in enumerate(history_raw)
        ]

        return SessionSnapshot(
            status=self._status,
            mode=self._mode,
            speakers=speakers,
            dropped=getattr(self._tracker, "dropped", 0),
            history=history,
            live=LiveCaption(who=live["who"], text=live["text"]) if live else None,
        )

    # --- Broadcast vers /ws/dashboard -------------------------------------

    def _broadcast_utterance(self, utterance: Utterance):
        dashboard_manager.broadcast_from_thread(
            {"type": "utterance", "data": utterance.model_dump()}
        )

    def _broadcast_live(self, live: dict):
        dashboard_manager.broadcast_from_thread(
            {"type": "live", "who": live["who"], "text": live["text"]}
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

