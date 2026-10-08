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
WHISPER_MODEL = "medium"      # "base" si votre PC est lent

# --- Capture audio continue ----------------------------------------------
QUEUE_MAX = 6                # fenêtres en attente (6 x 3 s = 18 s) avant abandon

# Filtre de silence interne de Whisper (utilise onnxruntime).
# Mettre False si onnxruntime est bloqué par Windows.
WHISPER_VAD = False

# --- Phrases courtes (2 mots) : acceptées seulement si Whisper est très sûr ---
MIN_WORDS_SHORT = 2
SHORT_MAX_NO_SPEECH = 0.3
SHORT_MIN_AVG_LOGPROB = -0.5

# --- Langues autorisées (Whisper se trompe parfois : le darija détecté « albanais ») ---
LANGUAGES = ["fr", "ar", "en"]     # ajouter ici une langue si le prof le demande