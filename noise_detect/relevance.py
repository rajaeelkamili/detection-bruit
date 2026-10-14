"""Pertinence d'une phrase par rapport au sujet du cours.

Définition du professeur : « information » = dire quelque chose de significatif qui entre dans
la discussion du cours ; « bruit » = bavardage sans importance.
Méthode (simple, transparente, hors ligne) : on compte les termes du cours (topic_terms.txt) et
les mots du sujet saisi dans le tableau de bord qui apparaissent dans la phrase."""
import os
import re
import unicodedata

TERMS_FILE = os.path.join(os.path.dirname(__file__), "topic_terms.txt")
STOPWORDS = set("""le la les un une des du de d l et ou en au aux pour par sur dans avec sans que qui quoi est sont
the and for with from this that of to in on a an is are ce cet cette ces mon ma mes ton ta tes son sa ses
nous vous ils elles je tu il elle on se si ne pas plus tres mais donc car alors comme aussi fait faire
في من على الى عن مع هذا هذه ذلك التي الذي ان او ثم قد لا ما هو هي
""".split())

_TATWEEL = "\u0640"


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


def topic_hits(text, topic_text=""):
    """Retourne (nombre de termes du cours trouvés, liste des termes). `topic_text` : mots du
    sujet du moment (tableau de bord) ; chacun de ses mots utiles compte aussi."""
    seq = tokens(text)
    found = []
    for term in _terms():
        if _contains(seq, term):
            found.append(" ".join(term))
    for w in dict.fromkeys(tokens(topic_text)):
        if len(w) >= 3 and w not in STOPWORDS and w in seq and w not in found:
            found.append(w)
    return len(found), found