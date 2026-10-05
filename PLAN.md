# Planning – Livrable 1 (rendu le 21/10/2026)

## À demander au professeur (prochaine séance)
1. Définition exacte d'« information » vs « bruit » ?
2. Temps réel obligatoire ou analyse d'un enregistrement accepté ?
3. Qu'est-ce qui est rendu : code, rapport, démo, vidéo ? Quelle durée de présentation ?
4. Faut-il intégrer un ESP32/capteur, ou Python + micro seulement ?

## Répartition (4 membres)
- A – Acquisition et dB : micro, étalonnage, seuils (`levels.py`, README étalonnage).
- B – Empreinte vocale : enregistrement des profils, seuil de similarité (`speakers.py`).
- C – Transcription et classification : Whisper, règles information/bruit (`asr.py`, `classify.py`).
- D – Dashboard et intégration : `app.py`, tests, rapport et démo.

## Calendrier
| Dates | Objectif |
|---|---|
| 06–07/10 | Installer le projet chez les 4, lancer le mode Démo, poser les questions au prof |
| 08–11/10 | Chaque module validé seul sur micro réel (A, B, C en parallèle) |
| 12–14/10 | Intégration : pipeline complet en réel, dashboard branché |
| 15–17/10 | Test à 4 voix, 2 langues, réglage des seuils, correction des bugs |
| 18–19/10 | Rapport (architecture, choix, résultats), vidéo de démo |
| 20/10 | Marge de sécurité, répétition de la présentation |
| 21/10 | Rendu |

## Règles d'équipe
- Un dépôt Git commun (GitHub), une branche par membre.
- Point de 15 minutes par jour.
- Priorité : une version qui marche de bout en bout dès le 14/10, puis amélioration.
