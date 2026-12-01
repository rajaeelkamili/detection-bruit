import io
import threading
import time
import uuid
from collections import Counter, defaultdict, deque


class Tracker:
    """Cumule les mesures par personne (thread-safe)."""

    def __init__(self, speakers):
        self.lock = threading.Lock()
        self.speakers = list(speakers) + ["Inconnu"]
        self.db = defaultdict(list)
        self.info = defaultdict(int)
        self.noise = defaultdict(int)
        self.log = deque(maxlen=50)
        self.history = deque(maxlen=3000)        # tout ce qui a été dit (pour l'analyse de la séance)
        self.labels = Counter()                  # nombre de phrases par type depuis le démarrage
        self.topic_text = ""                    # sujet du moment (saisi dans le tableau de bord)
        self.use_lexicon = None                 # None : valeur de config.USE_LEXICON
        self.anchors = []                       # animateur(s) : leur parole définit la discussion
        self.live = None                        # texte provisoire en cours : {'who', 'text', 't'}
        self.timing = None                      # durée de chaque étape de la dernière phrase
        self.context = None                     # TopicContext, créé au besoin
        # --- durées cumulées par personne et par catégorie (en secondes) ---
        self.dur_info  = defaultdict(float)     # durée totale des phrases « information »
        self.dur_bruit = defaultdict(float)     # durée totale des phrases « bruit »
        self.dur_cri   = defaultdict(float)     # durée totale des phrases « cri »

    def ensure_speaker(self, name):
        """Ajoute une personne enregistrée pendant la séance (elle apparaît alors dans les statistiques)."""
        with self.lock:
            if name not in self.speakers:
                self.speakers.insert(max(len(self.speakers) - 1, 0), name)   # « Inconnu » reste en dernier

    def add(self, speaker, db, label, text="", lang="?", note="", dur=0.0):
        """Enregistre une phrase. Retourne son identifiant (stable : le même dans le journal,
        l'historique et les messages envoyés au tableau de bord)."""
        uid = uuid.uuid4().hex[:8]
        with self.lock:
            self.db[speaker].append(db)
            self.labels[label] += 1
            (self.info if label == "information" else self.noise)[speaker] += 1
            # ventilation de la durée selon la catégorie
            if label == "information":
                self.dur_info[speaker]  += dur
            elif label == "cri":
                self.dur_cri[speaker]   += dur
            else:
                self.dur_bruit[speaker] += dur
            self.log.appendleft({"id": uid, "personne": speaker, "dB": round(db, 1),
                                 "type": label, "langue": lang, "texte": text,
                                 "note": note, "dur": round(dur, 2)})
            self.history.append({"id": uid, "t": time.time(), "personne": speaker, "dB": round(db, 1),
                                 "type": label, "texte": text, "dur": dur, "langue": lang, "note": note})
        return uid

    def snapshot(self):
        with self.lock:
            out = {}
            for s in list(self.speakers) + [p for p in self.db if p not in self.speakers]:
                n = self.info[s] + self.noise[s]
                # durée totale de parole (information + bruit + cri)
                duree_s = self.dur_info[s] + self.dur_bruit[s] + self.dur_cri[s]
                # % par durée : bruit = bruit + cri (cohérent avec % par phrases)
                duree_bruit_s = self.dur_bruit[s] + self.dur_cri[s]
                out[s] = {
                    "db":           sum(self.db[s]) / len(self.db[s]) if self.db[s] else 0.0,
                    # --- statistiques par phrases (comportement existant inchangé) ---
                    "noise_pct":    100 * self.noise[s] / n if n else 0.0,
                    "info_pct":     100 * self.info[s] / n if n else 0.0,
                    "n":            n,
                    # --- statistiques par durée (nouvelles) ---
                    "duree_s":      duree_s,
                    "info_dur_pct": 100 * self.dur_info[s]  / duree_s if duree_s else 0.0,
                    "bruit_dur_pct":100 * duree_bruit_s     / duree_s if duree_s else 0.0,
                }
            return out, list(self.log)

    def label_counts(self):
        with self.lock:
            return dict(self.labels)

    def history_copy(self):
        with self.lock:
            return list(self.history)

    def to_csv(self) -> bytes:
        """Retourne le journal complet au format CSV (utf-8-sig pour Excel).
        Colonnes : heure, personne, niveau_db, categorie, duree_s, transcription."""
        import pandas as pd
        with self.lock:
            rows = list(self.history)
        if not rows:
            # CSV vide mais avec en-têtes
            df = pd.DataFrame(columns=["heure", "personne", "niveau_db",
                                       "categorie", "duree_s", "transcription"])
        else:
            df = pd.DataFrame([
                {
                    "heure":         time.strftime("%H:%M:%S", time.localtime(r["t"])),
                    "personne":      r["personne"],
                    "niveau_db":     r["dB"],
                    "categorie":     r["type"],
                    "duree_s":       round(r.get("dur", 0.0), 2),
                    "transcription": r["texte"],
                }
                for r in rows
            ])
        buf = io.StringIO()
        df.to_csv(buf, index=False, encoding="utf-8-sig")
        return buf.getvalue().encode("utf-8-sig")