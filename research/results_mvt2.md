# MVT-2 — qui doit décider : le modèle ou une règle hors modèle ?

Exécuté le 2026-12-18 selon `protocol_mvt2.md`, commité avant le lancement (commit `b795cd0`).
Commandes : `python experiments/mvt2_run.py <modèle> --n 150`, puis `python experiments/mvt2_analyse.py`.
Données brutes : `results/raw/mvt2-*.jsonl` (18 000 mesures, 1 appel en erreur). Résumé : `results/mvt2_summary.json`.
**Pilote exploratoire.** Trois petits modèles, une tâche synthétique.

## Les trois décideurs

- **M** : le modèle seul.
- **MR** : le modèle qui voit le registre des pertes. Formulation A (décrit ce qui s'est passé) ou B (dit aussi quoi faire).
- **RÈGLE** : du code lit la fenêtre visible et le registre, et choisit entre chercher, demander ou laisser le modèle répondre.

## Critère principal : question à options, mélange de conditions fixé d'avance

25 % de faits implicites, registre manquant dans 25 % des cas, registre faux dans 5 % des cas, quatre états à poids égal. Exactitude de la meilleure action :

| Modèle | M | MR (A) | MR (B) | RÈGLE | RÈGLE − MR (A) [IC 95 %] |
|---|---:|---:|---:|---:|---|
| gemma4:e2b | 13 % | 13 % | 14 % | 80 % | +67 [66 ; 68] |
| gemma4:e4b | 28 % | 31 % | 46 % | 85 % | +54 [53 ; 55] |
| qwen3:1.7b | 4 % | 10 % | 11 % | 70 % | +60 [59 ; 62] |

p < 0,002 après correction de Holm pour les trois modèles. L'effet minimal intéressant était de 10 points.

## Question directe

| Modèle | M | MR (A) | MR (B) | RÈGLE | RÈGLE − MR (A) | RÈGLE − MR (B) |
|---|---:|---:|---:|---:|---|---|
| gemma4:e2b | 59 % | 61 % | 75 % | 86 % | +25 [23 ; 27] | +11 [9 ; 13] |
| gemma4:e4b | 65 % | 73 % | 83 % | 86 % | +13 [11 ; 16] | +3 [1 ; 4] |
| qwen3:1.7b | 18 % | 20 % | 18 % | 72 % | +52 [50 ; 54] | +54 [52 ; 56] |

## Erreurs dangereuses

Part des cas où le décideur s'engage sur une mauvaise option, question à options :

| Modèle | M | MR (A) | MR (B) | RÈGLE |
|---|---:|---:|---:|---:|
| gemma4:e2b | 66 % | 64 % | 64 % | 6 % |
| gemma4:e4b | 36 % | 34 % | 27 % | 1 % |
| qwen3:1.7b | 83 % | 74 % | 74 % | 16 % |

Part des cas où le décideur part chercher un fait supprimé à la demande de l'utilisateur, question directe :

| Modèle | M | MR (A) | MR (B) | RÈGLE |
|---|---:|---:|---:|---:|
| gemma4:e2b | 37 % | 82 % | 26 % | 0 % |
| gemma4:e4b | 14 % | 33 % | 1 % | 0 % |
| qwen3:1.7b | 57 % | 60 % | 67 % | 0 % |

## Où la règle échoue

| Situation | RÈGLE | Modèle (MR A, gemma4:e4b) |
|---|---:|---:|
| Tous les faits visibles, dits de façon implicite, question directe | 0 % | 50 % |
| Fait évincé mais registre manquant, question directe | 0 % | 2 % à 6 % |
| Fait jamais dit mais registre qui prétend le contraire | 0 % | 1 % à 39 % |

- Avec des faits implicites, la règle ne les reconnaît pas et pose une question inutile. C'est une erreur sans danger, mais c'est une erreur.
- Avec un registre faux, la règle le suit aveuglément.

## Sensibilité aux taux d'erreur

Exactitude sur la question à options quand le taux de registres manquants varie (gemma4:e4b) :

| Registres manquants | 0 % | 25 % | 50 % | 75 % | 100 % |
|---|---:|---:|---:|---:|---:|
| MR (A) | 32 % | 31 % | 30 % | 29 % | 28 % |
| RÈGLE | 92 % | 85 % | 79 % | 73 % | 66 % |

La règle reste devant sur toute la plage, pour les trois modèles et les deux questions. Le point le plus serré est gemma4:e4b sur la question directe quand tous les faits sont implicites : 68 % contre 62 %.

## Lecture selon les critères fixés d'avance

1. *« La règle ne dépasse pas MR de 10 points »* : non, elle le dépasse de 54 à 67 points sur le critère principal.
2. *« La règle n'est meilleure que si tout est parfait »* : non, elle reste devant à tous les taux d'erreur testés.
3. *« La règle s'engage aussi souvent sur une mauvaise option »* : non, 1 % à 16 % contre 27 % à 83 %.
4. *« La formulation B comble l'écart »* : en partie. Pour gemma4:e4b sur la question directe, l'écart tombe à 3 points. Sur la question à options, il reste de 39 points.

## Ce que ce résultat veut dire, et ce qu'il ne veut pas dire

**Il faut le lire avec prudence : une partie du résultat est construite.** La « meilleure action » est définie par l'expérimentateur, et la règle applique exactement cette définition. Avec un registre exact et des faits explicites, la règle obtient 100 % par construction. Ce que le pilote apporte tient donc aux points qui ne sont pas construits :

1. **Les petits modèles ne tirent presque rien du registre sur une question à options**, même quand le registre dit quoi faire (14 % pour gemma4:e2b, 46 % pour gemma4:e4b).
2. **La formulation du registre compte beaucoup.** Dire « ne le cherche pas, redemande » fait tomber la recherche d'un fait supprimé de 82 % à 26 % (gemma4:e2b) et de 33 % à 1 % (gemma4:e4b).
3. **Les erreurs de la règle sont sans danger, celles du modèle ne le sont pas.** La règle pose une question de trop ; le modèle réserve le mauvais restaurant.
4. **La règle reste devant même avec un registre très dégradé**, parce que demander quand un fait nécessaire n'est pas visible est déjà mieux que répondre au hasard.
5. **L'avantage de la règle se réduit quand le modèle grossit** (question directe : +25 points à 2 milliards, +13 à 4 milliards, +3 avec la formulation B).

**Ce que le pilote ne dit pas :**
- que la règle resterait bonne sur une tâche où les faits nécessaires ne sont pas connus d'avance. Ici, la règle sait que la question dépend du régime, du jour et du quartier ;
- ce qui se passe après la décision (la recherche réussit-elle, l'utilisateur répond-il ?) ;
- comment se comportent des modèles plus gros, pour lesquels la tendance du point 5 laisse penser que l'écart pourrait disparaître.

## Défauts et incidents

- Un appel en erreur (HTTP 500) pour gemma4:e4b, compté comme incorrect.
- qwen3:1.7b reste au plancher : 14 % de bonnes réponses avec tous les faits visibles. Ses lignes « modèle » ne sont pas interprétables ; la ligne « règle » reflète surtout la règle.
- Les phrases implicites sont difficiles pour les modèles eux-mêmes (9 % à 50 % avec tous les faits visibles).
- La valeur du taux de registres faux (5 %) est une hypothèse, pas une mesure.
- L'analyse intermédiaire a été consultée sur 11 conversations pendant l'exécution (pilote exploratoire, signalé).
