"""Paramètres centraux du projet. Modifiez-les ici, nulle part ailleurs."""
SAMPLE_RATE = 16000          # Hz (requis par Whisper et Resemblyzer)
WINDOW_S = 3.0               # durée d'une fenêtre d'analyse (s)
SPEAKERS = ["Rajae", "Houda", "Ibtissam", "Safaa"]   

# --- Niveau sonore -------------------------------------------------------
# dB = dBFS + CALIB_OFFSET_DB. À étalonner avec une appli sonomètre sur
# téléphone (voir README, section Étalonnage). Valeur de départ indicative.
CALIB_OFFSET_DB = 90.0
SILENCE_DB = 43.0            # en dessous : silence, fenêtre ignorée
MAX_DB = 120.0               # échelle du tableau de bord (0 à 120 dB)

# --- Locuteurs -----------------------------------------------------------
SIM_THRESHOLD = 0.75         # similarité cosinus minimale pour reconnaître H1..H4

# --- Classification information / bruit ---------------------------------
MIN_WORDS = 3                # moins de mots = pas une information
MAX_NO_SPEECH_PROB = 0.7     # au-dessus : Whisper pense que ce n'est pas de la parole
MIN_AVG_LOGPROB = -1.0       # en dessous : transcription peu fiable
# Modèle Whisper : "small" par défaut (mesuré avec check_transcription.py sur Mac M4 : 92 % de mots
# justes, arabe 100 %, 0,6 s de calcul par seconde d'audio) ; "base" est ~3x plus rapide mais moins
# précis (80 %, arabe 59 %). Sur un PC trop lent (check_transcription.py indique plus de 1 s de calcul
# par seconde d'audio), revenir à base sans modifier le code :
#   export WHISPER_MODEL=base   (macOS / Linux)        $env:WHISPER_MODEL = "base"   (PowerShell)
# Si la mémoire manque au chargement, asr.py se replie tout seul sur "base" puis "tiny".
import os as _os
WHISPER_MODEL = _os.environ.get("WHISPER_MODEL", "small")

# --- Capture audio continue ----------------------------------------------
QUEUE_MAX = 6                # fenêtres en attente (6 x 3 s = 18 s) avant abandon

# Filtre de silence interne de Whisper (Silero VAD, utilise onnxruntime) : Whisper ignore les
# passages sans voix, ce qui réduit les phrases inventées sur du bruit. Désactivé par défaut
# car onnxruntime peut être bloqué par Windows ; à activer par PC, sans modifier le code :
#   macOS / Linux : export WHISPER_VAD=1        PowerShell : $env:WHISPER_VAD = "1"
import os as _os
WHISPER_VAD = _os.environ.get("WHISPER_VAD", "0") == "1"

# --- Phrases courtes (2 mots) : acceptées seulement si Whisper est très sûr ---
MIN_WORDS_SHORT = 2
SHORT_MAX_NO_SPEECH = 0.3
SHORT_MIN_AVG_LOGPROB = -0.5

# --- Langues autorisées (Whisper se trompe parfois : le darija détecté « albanais ») ---
LANGUAGES = ["fr", "ar", "en"]     # ajouter ici une langue si le prof le demande

# --- Découpage par phrase (détection d'activité vocale ---
BLOCK = 512                  # taille des blocs audio (~32 ms)
VAD_MIN_THR = 0.015          # seuil minimal de détection de voix (RMS, échelle -1..1)
VAD_FLOOR_MULT = 3.5         # seuil = 3,5 x bruit de fond estimé
VAD_PREROLL_BLOCKS = 10      # ~0,3 s gardées avant le début détecté
# Fin de phrase après ~0,64 s de silence (20 blocs). À 0,4 s (12 blocs), une simple respiration coupait
# les phrases en morceaux de 1 à 2 s : Whisper transcrivait sans contexte et l'empreinte vocale,
# calculée sur trop peu de voix, reconnaissait mal la personne. Les sous-titres en direct gardent
# l'affichage réactif. Réglable par PC :  export VAD_END_SILENCE_BLOCKS=12
VAD_END_SILENCE_BLOCKS = int(_os.environ.get("VAD_END_SILENCE_BLOCKS", "20"))
VAD_MAX_BLOCKS = 250         # phrases coupées après ~8 s (au lieu de 15 s) : le texte arrive plus tôt
VAD_MIN_SEG_S = 0.3          # segments plus courts ignorés

# --- Fusion Whisper + analyse acoustique ---
MIN_WORDS_ACOUSTIC_BRUIT = 4  # si l'acoustique dit « bruit », il faut au moins 4 mots pour garder « information »


# --- Moteur d'identification des voix ---------------------------------------
# "resemblyzer" (réseau de neurones, nécessite torch) ou "gmm" (MFCC + GMM , sans torch).
# Se choisit par PC, sans modifier le code :  $env:SPEAKER_BACKEND = "gmm"   (PowerShell)
import os

SPEAKER_BACKEND = os.environ.get("SPEAKER_BACKEND", "resemblyzer")
# True si le moteur a été choisi explicitement (variable SPEAKER_BACKEND) : il est alors respecté,
# même si seuls des profils GMM existent (pour pouvoir réenregistrer les voix avec Resemblyzer).
SPEAKER_BACKEND_EXPLICIT = "SPEAKER_BACKEND" in os.environ
GMM_COMPONENTS = 8
GMM_ACCEPT_OFFSET = 0.1     # moteur gmm : avantage minimal du meilleur profil sur la moyenne des autres (provisoire)
GMM_ABS_SLACK = 3.0          # moteur gmm : tolérance sur le seuil propre (évite de rejeter une vraie voix un peu différente)

# --- Pertinence par rapport au sujet du cours (définition du professeur) ---
TOPIC_FILTER = True          # False : toute parole fiable compte comme « information » (ancienne règle)
MIN_TOPIC_HITS = 1           # nombre minimal de termes du cours dans la phrase
USE_LEXICON = True           # vocabulaire du cours (topic_terms.txt) ; décochable dans le tableau de bord
MIN_CONTENT_NO_TOPIC = 5     # sans aucune référence de sujet : mots de contenu minimum pour « information »

# --- Plateforme ---------------------------------------------------------------
APP_NAME = "SoundScope"      # nom affiché dans l'interface : changez-le !


def _load_roster():
    """Liste des personnes gérée depuis l'interface (profiles/roster.json), sinon SPEAKERS ci-dessus."""
    import json
    p = os.path.join(os.path.dirname(__file__), "..", "profiles", "roster.json")
    try:
        with open(p, encoding="utf-8") as f:
            names = json.load(f)
        if isinstance(names, list) and names and all(isinstance(n, str) for n in names):
            return names
    except Exception:
        pass
    return None


_roster = _load_roster()
if _roster:
    SPEAKERS = _roster


# --- Vitesse de la transcription ------------------------------------------------
WHISPER_BEAM = 1             # 1 = décodage rapide ; 5 = plus précis mais ~2x plus lent
WHISPER_THREADS = 0          # 0 = automatique ; sinon nombre de coeurs du processeur à utiliser

# --- Résumé par modèle de langage (optionnel, en ligne) ------------------------
LLM_MODEL = "claude-haiku-4-5-20251001"   # rapide et économique ; clé : variable ANTHROPIC_API_KEY

# --- Résumé par modèle de langage : fournisseur et modèles --------------------
LLM_PROVIDER = "auto"                     # "auto" (première clé trouvée), "groq", "gemini" ou "anthropic"
GROQ_MODEL = "llama-3.3-70b-versatile"    # palier gratuit de Groq (le nom peut changer)
GEMINI_MODEL = "gemini-flash-latest"      # palier gratuit de Google AI Studio (le nom peut changer)

# --- Sous-titres en direct (texte provisoire pendant que l'on parle) -------------
LIVE_CAPTIONS = os.environ.get("LIVE_CAPTIONS", "0") == "1"   # activer par PC : $env:LIVE_CAPTIONS = "1"
LIVE_EVERY_S = 1.5           # un nouveau texte provisoire toutes les 1,5 s environ
LIVE_MIN_S = 1.0             # pas de texte provisoire avant 1 s de parole

# --- Seuils réglés depuis l'interface (onglet « Voix de l'équipe ») ---------------
def _load_threshold_overrides(path=None):
    """profiles/threshold.json (écrit par l'interface) l'emporte sur les valeurs ci-dessus."""
    import json
    p = path or os.path.join(os.path.dirname(__file__), "..", "profiles", "threshold.json")
    try:
        with open(p, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return
    for key in ("GMM_ACCEPT_OFFSET", "SIM_THRESHOLD"):
        if key in data:
            globals()[key] = float(data[key])


_load_threshold_overrides()

# --- Étalonnage réglé depuis l'interface (onglet « Direct ») -----------------------
def _load_calibration_overrides(path=None):
    """profiles/calibration.json (écrit par l'interface) l'emporte sur les valeurs ci-dessus."""
    import json
    p = path or os.path.join(os.path.dirname(__file__), "..", "profiles", "calibration.json")
    try:
        with open(p, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return
    for key in ("CALIB_OFFSET_DB", "SILENCE_DB"):
        if key in data:
            globals()[key] = float(data[key])


_load_calibration_overrides()