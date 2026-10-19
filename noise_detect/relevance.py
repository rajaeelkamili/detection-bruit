"""Pertinence d'une phrase par rapport au sujet de la discussion.

Définition du professeur : « information » = dire quelque chose de significatif qui entre dans
la discussion ; « bruit » = bavardage sans importance.
Méthode (simple, transparente, hors ligne) : on compte les mots de la phrase qui appartiennent
à la référence du sujet. Références possibles (cumulables) : sujet saisi dans le tableau de bord,
parole de l'animateur apprise en direct, vocabulaire du cours (topic_terms.txt, optionnel)."""
import difflib
import os
import re
import time
import unicodedata
from collections import deque

TERMS_FILE = os.path.join(os.path.dirname(__file__), "topic_terms.txt")
STOPWORDS = set("""le la les un une des du de d l et ou en au aux pour par sur dans avec sans que qui quoi est sont
the and for with from this that of to in on a an is are ce cet cette ces mon ma mes ton ta tes son sa ses
nous vous ils elles je tu il elle on se si ne pas plus tres mais donc car alors comme aussi fait faire
في من على الى عن مع هذا هذه ذلك التي الذي ان او ثم قد لا ما هو هي
""".split())

_TATWEEL = "\u0640"
FUZZY_CUTOFF = 0.85                    # ressemblance minimale (0 à 1) pour la tolérance aux erreurs de transcription

def normalize(text):
    """Minuscules, sans accents ni voyelles arabes, lettres arabes unifiées, ponctuation -> espaces."""
    t = unicodedata.normalize("NFKD", str(text).lower().replace(_TATWEEL, ""))
    t = "".join(c for c in t if not unicodedata.combining(c))
    t = t.replace("ى", "ي").replace("ة", "ه")
    return re.sub(r"[^\w\s]", " ", t)


_AR_SUFFIXES = ("ات", "ون", "ين", "ها", "نا", "كم", "هم")


def stem(tok):
    """Racinisation très légère : pluriels français, article arabe « ال » et suffixes arabes courants
    (pluriels, « notre », « leur »...). Les termes de topic_terms.txt subissent le même traitement."""
    if tok.startswith("ال") and len(tok) > 4:
        tok = tok[2:]
    for suf in _AR_SUFFIXES:
        if not tok.isascii() and tok.endswith(suf) and len(tok) - len(suf) >= 3:
            tok = tok[:-len(suf)]
            break
    if len(tok) > 5 and tok.endswith("aux"):
        return tok[:-3] + "al"
    if len(tok) > 3 and tok[-1] in "sx" and tok[-1:].isascii():
        return tok[:-1]
    return tok


def tokens(text):
    return [stem(w) for w in normalize(text).split()]


def _load_terms(path=TERMS_FILE):
    terms = []
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    toks = tuple(tokens(line))
                    if toks and toks not in terms:
                        terms.append(toks)
    return terms


_TERMS = None


def _terms():
    global _TERMS
    if _TERMS is None:
        _TERMS = _load_terms()
    return _TERMS


def _contains(seq, sub):
    n = len(sub)
    return any(tuple(seq[i:i + n]) == sub for i in range(len(seq) - n + 1))


def topic_hits(text, topic_text="", use_lexicon=True):
    """Retourne (nombre de termes du sujet trouvés, liste des termes). Sources : le vocabulaire
    du cours (topic_terms.txt, si use_lexicon) et les mots du sujet saisi dans le tableau de bord."""
    seq = tokens(text)
    found = []
    for term in (_terms() if use_lexicon else []):
        if _contains(seq, term):
            found.append(" ".join(term))
    for w in dict.fromkeys(tokens(topic_text)):
        if len(w) >= 3 and w not in STOPWORDS and w in seq and w not in found:
            found.append(w)
    # Whisper se trompe souvent d'une lettre sur les mots techniques (« échantillonage », « transistore ») :
    # un mot LONG (7 lettres ou plus) presque identique à un terme du cours compte aussi (signalé par « ≈ »).
    # Les mots courts sont exclus : « parle » ressemble trop à « parole » et ferait passer du bavardage.
    singles = [t[0] for t in (_terms() if use_lexicon else []) if len(t) == 1 and len(t[0]) >= 7]
    singles += [w for w in dict.fromkeys(tokens(topic_text)) if len(w) >= 7 and w not in STOPWORDS]
    already = set(" ".join(found).split())
    for tok in dict.fromkeys(seq):
        if len(tok) >= 7 and tok not in STOPWORDS and tok not in singles and tok not in already:
            close = difflib.get_close_matches(tok, singles, n=1, cutoff=FUZZY_CUTOFF)
            if close and close[0] not in found:
                found.append(close[0] + "≈")
    return len(found), found

# Mots de politesse / remplissage : ils ne comptent jamais comme « contenu »
CHATTER_MARKERS = set(normalize("""salut bonjour bonsoir coucou merci svp ok okay oui non ouais bon bien voila alors
d'accord daccord mdr lol hein euh hmm ben bah comment ca va quoi hello hi thanks yes no
سلام مرحبا شكرا واخا لاباس بخير اه نعم لا يالله زعما
""").split())


def content_stems(text):
    """Mots porteurs de contenu : ni mots vides, ni politesse, ni chiffres, au moins 3 lettres."""
    return [w for w in tokens(text)
            if len(w) >= 3 and w not in STOPWORDS and w not in CHATTER_MARKERS and not w.isdigit()]


class TopicContext:
    """Sujet appris en direct à partir de la parole de l'animateur (professeur, présentateur) :
    ses mots restent actifs `window_s` secondes, puis expirent (le sujet peut changer)."""

    def __init__(self, window_s=600):
        self.window_s = window_s
        self.items = deque()                    # (instant, ensemble de mots)

    def _purge(self, now):
        while self.items and now - self.items[0][0] > self.window_s:
            self.items.popleft()

    def add(self, text, now=None):
        now = time.time() if now is None else now
        self.items.append((now, {w for w in content_stems(text) if len(w) >= 4}))
        self._purge(now)

    def words(self, now=None):
        now = time.time() if now is None else now
        self._purge(now)
        return set().union(*[s for _, s in self.items]) if self.items else set()

    def empty(self, now=None):
        return not self.words(now)

    def hits(self, text, now=None):
        ctx = self.words(now)
        found = [w for w in dict.fromkeys(content_stems(text)) if w in ctx]
        return len(found), found


def judge(text, who, tracker, now=None):
    """Décide « information » ou « bavardage » pour une parole fiable.
    Références du sujet (cumulables) : 1) sujet saisi, 2) parole de l'animateur apprise en direct,
    3) vocabulaire du cours (optionnel). Sans aucune référence : règle générale prudente."""
    from . import config as C
    manual = getattr(tracker, "topic_text", "")
    use_lex = getattr(tracker, "use_lexicon", None)
    use_lex = C.USE_LEXICON if use_lex is None else use_lex
    anchors = getattr(tracker, "anchors", [])
    ctx = getattr(tracker, "context", None) or TopicContext()
    tracker.context = ctx
    if who in anchors:                                   # l'animateur définit la discussion
        ctx.add(text, now)
        return "information", "animateur"
    hits, matched = topic_hits(text, manual, use_lex)
    ch, cmatched = ctx.hits(text, now)
    found = matched + [f"~{w}" for w in cmatched]
    if hits + ch >= C.MIN_TOPIC_HITS:
        return "information", ", ".join(found[:4])
    if manual.strip() or use_lex or not ctx.empty(now):  # il y a une référence : hors sujet
        return "bavardage", ""
    n = len(content_stems(text))                         # aucune référence du tout
    return ("information" if n >= C.MIN_CONTENT_NO_TOPIC else "bavardage"), f"{n} mots de contenu (aucun sujet défini)"