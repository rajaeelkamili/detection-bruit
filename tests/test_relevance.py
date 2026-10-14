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