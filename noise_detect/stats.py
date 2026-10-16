import threading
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
        self.labels = Counter()                  # nombre de phrases par type depuis le démarrage
        self.topic_text = ""                    # sujet du moment (saisi dans le tableau de bord)
        self.use_lexicon = None                 # None : valeur de config.USE_LEXICON
        self.anchors = []                       # animateur(s) : leur parole définit la discussion
        self.timing = None                      # durée de chaque étape de la dernière phrase
        self.context = None                     # TopicContext, créé au besoin

    def add(self, speaker, db, label, text="", lang="?", note=""):
        with self.lock:
            self.db[speaker].append(db)
            self.labels[label] += 1
            (self.info if label == "information" else self.noise)[speaker] += 1
            self.log.appendleft({"personne": speaker, "dB": round(db, 1),
                                 "type": label, "langue": lang, "texte": text, "note": note})

    def snapshot(self):
        with self.lock:
            out = {}
            for s in self.speakers:
                n = self.info[s] + self.noise[s]
                out[s] = {
                    "db": sum(self.db[s]) / len(self.db[s]) if self.db[s] else 0.0,
                    "noise_pct": 100 * self.noise[s] / n if n else 0.0,
                    "info_pct": 100 * self.info[s] / n if n else 0.0,
                    "n": n,
                }
            return out, list(self.log)

    def label_counts(self):
        with self.lock:
            return dict(self.labels)
