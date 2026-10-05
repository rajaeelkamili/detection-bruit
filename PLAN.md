# Planning – Livrable 1 (rendu le 21/10/2026)

Le livrable 1 est le projet lui-même (système de détection de bruit, démo).
Aucun rapport n'est demandé.
Livrables suivants : 21/11 (4 pts) et 21/12 (8 pts), contenu pas encore connu.

## Questions à poser au professeur (prochaine séance)
1. Définition exacte d'« information » et de « bruit » ?
2. Temps réel obligatoire pendant la démo, ou un enregistrement analysé est-il accepté ?
3. Qu'est-ce qui est noté le 21/10 : la démo, le code, ou les deux ?
4. Faut-il intégrer un ESP32 ou un capteur, ou Python + micro seulement ?

## Répartition
| Personne | Responsabilité | Fichiers principaux |
|---|---|---|
| Rajae | Identification des voix, intégration, fusion des branches | `speakers.py`, `pipeline.py` |
| Houda | Transcription et réglage de la règle information / bruit | `asr.py`, `classify.py`, `test_asr.py` |
| Ibtissam | Mesure et étalonnage des dB, seuil de silence | `levels.py`, `calibrate.py`, `mic_test.py` |
| Safaa | Tableau de bord (affichage, barres, seuils 50 / 100 dB) | `app.py` |

## Calendrier
| Dates | Objectif |
|---|---|
| 05–08/10 | Dépôt GitHub prêt, tout le monde installe le projet et lance le mode Démo |
| 08–11/10 | Chacune teste son module sur micro réel, notes de réglages dans le dépôt |
| Avant le 14/10 | Réunion à 4 sur le PC de la démo : 4 profils vocaux, seuils, étalonnage |
| 15–18/10 | Répétitions de démo à 4 voix, 2 langues, correction des bugs |
| 19–20/10 | Démo répétée plusieurs fois, vidéo d'écran de secours, plan B prêt |
| 21/10 | Rendu |

## Règles d'équipe
- Une branche par personne, fusion dans `main` par Rajae.
- Chacune ne modifie que son module.
- Point de 15 minutes par jour sur WhatsApp.
- Priorité : une version qui marche de bout en bout dès le 14/10, puis amélioration.

## Plan B pour la démo
- Mode Démo du tableau de bord (sans micro).
- Vidéo d'écran du système en réel.