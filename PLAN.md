# Planning – Livrable 1 (rendu le 21/10/2026)

Le livrable 1 est le projet lui-même (système de détection de bruit, démo).
Aucun rapport n'est demandé.
Livrables suivants : 21/11 (4 pts) et 21/12 (8 pts), contenu pas encore connu.

## Questions à poser au professeur (prochaine séance)
1. Définition exacte d'« information » et de « bruit » ?
2. Temps réel obligatoire pendant la démo, ou un enregistrement analysé est-il accepté ?
3. Qu'est-ce qui est noté le 21/10 : la démo, le code, ou les deux ?
4. Faut-il intégrer un ESP32 ou un capteur, ou Python + micro seulement ?

## Répartition (proposition, à décider ensemble)
Quatre grandes parties. Chacune choisit celle qui l'intéresse, on peut échanger
à tout moment et s'entraider.

| Partie | Contenu | Fichiers principaux | Qui |
|---|---|---|---|
| Niveau sonore | Mesure des dB, étalonnage, seuil de silence | `levels.py`, `calibrate.py`, `mic_test.py` | à choisir |
| Identification | Empreintes vocales, seuil de similarité | `speakers.py` | à choisir |
| Transcription | Whisper, règle information / bruit | `asr.py`, `classify.py`, `test_asr.py` | à choisir |
| Tableau de bord | Affichage, barres, seuils 50 / 100 dB | `app.py` | à choisir |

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
- Une branche par personne ; chaque modification est fusionnée dans `main` par
  une pull request relue par une autre membre de l'équipe.
- Chacune travaille surtout sur sa partie, mais tout le monde peut proposer des
  changements ailleurs (en ouvrant une pull request ou en en parlant au groupe).
- Les décisions importantes (règle information / bruit, seuils) se prennent ensemble.
- Point de 15 minutes par jour sur WhatsApp.
- Priorité : une version qui marche de bout en bout dès le 14/10, puis amélioration.

## Plan B pour la démo
- Mode Démo du tableau de bord (sans micro).
- Vidéo d'écran du système en réel.