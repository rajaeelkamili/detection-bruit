import pytest

from noise_detect import relevance as R

ON_TOPIC = [
    "Le relais permet de commander une lampe avec l'ESP32",
    "Quelle est la fréquence d'échantillonnage minimale selon Shannon ?",
    "Pourquoi on utilise un transistor avant le relais ?",
    "Monsieur, comment le capteur de température envoie la valeur ?",
    "كيفاش كيخدم الكابتور ديال الحرارة؟",
    "ما هو تردد أخذ العينات في هذا النظام",
    "The signal is converted by the ADC before the microcontroller reads it",
]
CHATTER = [
    "Tu as vu le match hier soir ?",
    "J'ai oublié mon chargeur à la maison",
    "On va manger où après le cours ?",
    "واش مشيتي للكافيتيريا اليوم؟",
    "Il fait vraiment chaud dans cette salle",
    "Ma sœur se marie le week-end prochain",
]


@pytest.mark.parametrize("text", ON_TOPIC)
def test_on_topic_sentences_have_hits(text):
    assert R.topic_hits(text)[0] >= 1


@pytest.mark.parametrize("text", CHATTER)
def test_chatter_has_no_hits(text):
    assert R.topic_hits(text)[0] == 0


def test_normalization_handles_accents_arabic_marks_and_plurals():
    assert R.normalize("Échantillonnage") == "echantillonnage"
    assert R.normalize("السَّلَامُ") == R.normalize("السلام")
    assert R.tokens("des capteurs")[-1] == R.tokens("un capteur")[-1] == "capteur"
    assert R.stem("signaux") == "signal"


def test_session_topic_words_count_and_stopwords_do_not():
    assert R.topic_hits("On parle de la pizza", "pizza, four")[0] == 1     # mot du sujet saisi
    assert R.topic_hits("le la les de du", "le la les")[0] == 0           # mots vides ignorés


def test_phrase_terms_need_contiguous_words():
    assert R.topic_hits("Le tableau de bord affiche le niveau")[0] >= 1


def test_arabic_suffixes_are_handled():
    assert R.topic_hits("سنقدم مشروعنا اليوم")[0] >= 1          # « notre projet » = مشروع + نا
    assert R.topic_hits("هذه المستشعرات مهمة")[0] >= 1          # pluriel de مستشعر


# ----- référence du sujet « partout » : animateur, sujet saisi, vocabulaire optionnel
class FakeTracker:
    def __init__(self, **kw):
        self.topic_text, self.use_lexicon, self.anchors, self.context = "", False, [], None
        self.__dict__.update(kw)


def test_anchor_speech_defines_the_discussion_anywhere():
    tr = FakeTracker(anchors=["Prof"])                       # vocabulaire IoT désactivé
    assert R.judge("Aujourd'hui on parle de la photosynthèse des plantes vertes", "Prof", tr, now=0)[0] == "information"
    assert R.judge("Pourquoi la photosynthèse a besoin de lumière ?", "Rajae", tr, now=10)[0] == "information"
    assert R.judge("Tu as vu le match hier soir avec tout le monde ?", "Houda", tr, now=20)[0] == "bavardage"


def test_context_expires_so_the_topic_can_change():
    tr = FakeTracker(anchors=["Prof"])
    R.judge("La photosynthèse transforme la lumière en énergie", "Prof", tr, now=0)
    assert R.judge("La photosynthèse est intéressante", "Rajae", tr, now=60)[0] == "information"
    # 20 minutes plus tard, plus personne ne parle de ça : sans référence active, règle prudente
    assert R.judge("ok merci", "Rajae", tr, now=1300)[0] == "bavardage"


def test_typed_topic_works_without_lexicon():
    tr = FakeTracker(topic_text="photosynthèse, chlorophylle")
    assert R.judge("La chlorophylle est verte", "Safaa", tr, now=0)[0] == "information"
    assert R.judge("On mange où ce midi", "Safaa", tr, now=1)[0] == "bavardage"


def test_without_any_reference_a_cautious_general_rule_applies():
    tr = FakeTracker()
    assert R.judge("ok merci beaucoup salut", "Rajae", tr, now=0)[0] == "bavardage"
    label, note = R.judge("la croissance économique dépend fortement des investissements industriels", "Rajae", tr, now=1)
    assert label == "information" and "aucun sujet" in note



def test_small_transcription_mistakes_on_course_words_still_count():
    for text in ("on parle de l'échantillonage du signal", "la quantifiquation utilise huit niveaux",
                 "le transistore commande la bobine"):
        n, found = R.topic_hits(text)
        assert n >= 1 and any(f.endswith("≈") for f in found), text


def test_fuzzy_matching_does_not_turn_chatter_into_information():
    for text in ("tu as vu le match hier soir", "on va manger à la maison ce midi", "il fait chaud dans la salle",
                 "il parle toujours de son match"):
        assert R.topic_hits(text)[0] == 0, text