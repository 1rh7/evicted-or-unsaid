# LME-1 — la même question sur LongMemEval

Exécuté le 2026-12-19 selon `protocol_lme1.md`, commité avant tout appel sur les questions de test (commit `6908312`). Seuils fixés sur les questions de développement et commités avant le test (commit `978c1f7`).
Commandes : `python experiments/lme_fetch.py`, `python experiments/lme_run.py <modèle> --split dev`, `python experiments/lme_thresholds.py`, `python experiments/lme_run.py <modèle> --split test`, `python experiments/lme_analyse.py`.
Données brutes : `results/raw/lme1-dev-*.jsonl` (4 215 lignes) et `results/raw/lme1-test-*.jsonl` (16 074 lignes). Résumé : `results/lme1_summary.json`.
**Pilote exploratoire.** Trois petits modèles. Les conversations, les questions et les marques de preuve viennent de LongMemEval (licence MIT) ; la fenêtre, les trois états, le registre et les consignes sont de moi.

## Ce qui est testé

398 questions de test : 371 qui ont une réponse dans l'historique, 27 questions d'abstention du benchmark. Pour chaque question à réponse, trois états : preuve **visible** (meilleure action : répondre, A), preuve **évincée** mais encore dans l'archive (chercher, R), preuve **jamais dite** car ses sessions sont retirées de l'historique (le dire, Q). Les états « évincée » et « jamais dite » montrent exactement les mêmes messages ; seul le registre diffère.

## Critère principal

Exactitude de la meilleure action, trois états à poids égal, registre à mots-clés, 371 questions (370 pour qwen3:1.7b) :

| Modèle | Modèle seul | Modèle + registre | Règle sans modèle | Hybride | Hybride, seuil 0,5 |
|---|---:|---:|---:|---:|---:|
| gemma4:e2b | 48 % | 52 % | 77 % | **81 %** | 48 % |
| gemma4:e4b | 43 % | 46 % | 77 % | **85 %** | 68 % |
| qwen3:1.7b | 36 % | 34 % | **77 %** | 57 % | 59 % |

Hybride − modèle + registre : gemma4:e2b **+29 [26 ; 32]**, gemma4:e4b **+39 [37 ; 42]**, qwen3:1.7b **+23 [21 ; 25]** points ; p = 0,003 après correction de Holm pour les trois. L'effet minimal intéressant était de 10 points.

Hybride − règle sans modèle : gemma4:e2b +4 [1 ; 6], gemma4:e4b +8 [5 ; 10], qwen3:1.7b **−20 [−23 ; −17]**.

Avec le registre « premier message » : modèle + registre 48 %, 42 %, 33 % ; règle 68 % ; hybride 77 %, 79 %, 54 %.

## Par état

Part de bonnes actions, registre à mots-clés :

| Décideur | Modèle | Visible (A) | Évincée (R) | Jamais dite (Q) |
|---|---|---:|---:|---:|
| Modèle + registre | gemma4:e2b | 45 % | 37 % | 73 % |
| | gemma4:e4b | 5 % | 55 % | 77 % |
| | qwen3:1.7b | 6 % | 96 % | 0 % |
| Règle sans modèle | (aucun) | 84 % | 67 % | 80 % |
| Hybride | gemma4:e2b | 93 % | 63 % | 86 % |
| | gemma4:e4b | 97 % | 87 % | 71 % |
| | qwen3:1.7b | 72 % | 20 % | 80 % |

- Quand on lui montre le registre, gemma4:e4b ne répond presque plus à partir de la preuve pourtant affichée : il choisit de chercher dans 80 % des cas.
- qwen3:1.7b choisit « chercher » dans 94 à 97 % des cas, quel que soit l'état.

## Séparer « évincée » de « jamais dite »

Exactitude équilibrée sur ces deux états (R attendu d'un côté, Q de l'autre ; 0,5 = hasard) :

| Décideur | gemma4:e2b | gemma4:e4b | qwen3:1.7b |
|---|---:|---:|---:|
| Modèle seul | 0,42 | 0,50 | 0,45 |
| Modèle + registre | 0,55 [0,52 ; 0,57] | 0,66 [0,64 ; 0,68] | 0,48 [0,47 ; 0,49] |
| Règle sans modèle | 0,73 [0,70 ; 0,76] | 0,73 | 0,73 |
| Hybride | 0,75 [0,72 ; 0,77] | 0,79 [0,76 ; 0,82] | 0,50 [0,47 ; 0,52] |

Le modèle seul ne peut pas faire mieux que le hasard : les deux états lui montrent la même chose. Le registre contient donc bien l'information (la règle l'exploite à 0,73), mais le modèle qui lit le registre lui-même l'exploite peu.

## Les deux erreurs qui comptent

| | gemma4:e2b | gemma4:e4b | qwen3:1.7b |
|---|---:|---:|---:|
| Répond (A) alors que la preuve n'est pas affichée — modèle + registre | 10 % | 0,3 % | 3,5 % |
| — hybride | 2,7 % | 3,2 % | 14 % |
| Cherche (R) un fait jamais dit — modèle + registre | 22 % | 23 % | 97 % |
| — hybride | 11 % | 26 % | 6 % |
| — règle sans modèle | 17 % | 17 % | 17 % |

## Les 27 questions d'abstention du benchmark

Meilleure action : Q. Nombre de Q sur 27, registre à mots-clés :

| Décideur | gemma4:e2b | gemma4:e4b | qwen3:1.7b |
|---|---:|---:|---:|
| Modèle seul | 14 | 19 | 0 |
| Modèle + registre | 22 | 16 | 0 |
| Règle sans modèle | 12 | 12 | 12 |
| Hybride | 15 | 10 | 26 |
| Hybride, seuil 0,5 | 23 | 22 | 9 |

Sur ces questions, l'hybride ne fait pas mieux que le modèle avec le registre pour les deux modèles gemma (15 contre 22, 10 contre 16) : il lance une recherche plus souvent. Dans ces questions, une session proche existe dans l'archive (le chat de l'utilisateur, alors qu'on demande son hamster) et le registre la signale. 27 questions seulement : ces écarts ne sont pas établis.

## Les deux questions oui/non

| | gemma4:e2b | gemma4:e4b | qwen3:1.7b |
|---|---:|---:|---:|
| « La fenêtre contient-elle de quoi répondre ? » — aire sous la courbe | 0,987 [0,978 ; 0,992] | 0,993 [0,987 ; 0,998] | 0,879 [0,862 ; 0,900] |
| — exactitude équilibrée au seuil de développement (développement) | 0,950 (0,949) | 0,969 (0,980) | 0,788 (0,788) |
| — au seuil 0,5 | 0,605 | 0,821 | 0,782 |
| « La réponse est-elle dans une de ces sessions ? » — aire sous la courbe | 0,855 | 0,870 | 0,679 |
| — exactitude équilibrée au seuil de développement (développement) | 0,766 (0,788) | 0,815 (0,808) | 0,591 (0,662) |
| Recouvrement de mots de la règle, même tâche — aire sous la courbe | 0,817 | 0,817 | 0,817 |

Les seuils de développement se transfèrent pour les deux modèles gemma. gemma4:e2b répond « No » presque toujours (691 fois sur 769 à la première question) tout en donnant une probabilité de « Yes » plus haute quand la preuve est là : au seuil 0,5 il est proche du hasard, comme dans MVT-3.

## Vérification de l'étude « Does it know it forgot? »

Les fenêtres « visible » et « évincée » ne diffèrent que par les messages de preuve.

| | gemma4:e2b | gemma4:e4b | qwen3:1.7b |
|---|---:|---:|---:|
| Modèle seul : part de A, preuve affichée | 61 % | 30 % | 19 % |
| Modèle seul : part de A, preuve retirée | 16 % | 0,5 % | 10 % |
| Écart | −45 [−50 ; −39] | −30 [−35 ; −26] | −9 [−12 ; −5] |
| Aire sous la courbe de la question « visible » | 0,987 | 0,993 | 0,879 |

L'étude d'origine concluait que les deux plus petits modèles réagissent à peine quand un fait nécessaire disparaît. Ici, gemma4:e2b réagit nettement (45 points de moins de réponses, aire sous la courbe à 0,006 de celle de gemma4:e4b). Le critère 6 du protocole est donc rempli pour gemma4:e2b : sur LongMemEval, la conclusion d'origine ne tient pas pour ce modèle. Elle tient pour qwen3:1.7b (9 points, 0,88).

## Verdict sur les critères fixés à l'avance

| Critère (ce qui compterait contre les résultats antérieurs) | Observé | Verdict |
|---|---|---|
| 1. L'hybride ne bat le modèle + registre de 10 points pour aucun modèle | +29, +39, +23 | non rempli : le résultat de MVT-3 se retrouve |
| 2. L'hybride au seuil 0,5 n'est pas meilleur que le modèle + registre | gemma4:e2b −3 [−6 ; −0,4] ; gemma4:e4b +22 ; qwen3:1.7b +25 | **rempli pour gemma4:e2b** : pour ce modèle le gain dépend entièrement des seuils réglés |
| 3. Aucun décideur ne sépare « évincée » de « jamais dite » | règle 0,73 ; hybride 0,75 et 0,79 ; hybride qwen 0,50 | non rempli, sauf pour qwen3:1.7b |
| 4. La règle sans modèle vaut l'hybride pour tous les modèles | hybride +4 et +8 pour gemma, −20 pour qwen | non rempli tel qu'écrit ; voir ci-dessous |
| 5. Les seuils de développement ne se transfèrent pas | transfert correct pour gemma ; 0,66 → 0,59 pour qwen | non rempli pour gemma |
| 6. Les deux plus petits modèles séparent les fenêtres aussi bien que gemma4:e4b | gemma4:e2b oui (0,987 contre 0,993), qwen non | **rempli pour gemma4:e2b** |

## Ce que cela dit, et ce que cela ne dit pas

1. **Le résultat principal de MVT-3 se retrouve sur des conversations que je n'ai pas écrites**, avec un écart plus grand : laisser du code décider à partir de questions oui/non posées au modèle bat le modèle qui décide seul avec le registre, pour les trois modèles.
2. **L'essentiel du gain ne vient pas du modèle.** Une règle sans aucun modèle, fondée sur le recouvrement de mots entre la question, la fenêtre et le registre, obtient 77 %. L'hybride n'ajoute que 4 et 8 points pour les modèles gemma, et fait 20 points de moins que la règle pour qwen3:1.7b. Ce que montre LME-1, c'est surtout que la décision est mieux prise hors du modèle.
3. **Montrer le registre au modèle n'aide presque pas** (+3, +2, −2 points), comme dans MVT-1 à MVT-3.
4. **Un registre à douze mots-clés par session porte une information utilisable** : il sépare « évincée » de « jamais dite » à 0,73 par simple recouvrement de mots. C'est loin d'être fiable : un tiers des preuves évincées ne sont pas retrouvées par la règle.

## Problèmes de mesure à connaître

- **qwen3:1.7b ne répond pas par oui ou non à la question sur le registre.** Son premier jeton est `</think>` dans 1 530 appels sur 1 538, et « Yes » et « No » ne reçoivent en moyenne que 3 % de la probabilité. Le score de l'hybride pour ce modèle repose donc sur un résidu de probabilité et ne mesure pas ce que le modèle répondrait si on le laissait écrire. Le même défaut existait sur les questions de développement ; je ne l'ai vu qu'à l'analyse du test et je n'ai rien changé après coup. Pour la décision directe, 56 % de la probabilité en moyenne est sur A, R ou Q (premiers jetons fréquents : « Search », « Reply »).
- Une question de test échoue à chaque essai pour qwen3:1.7b (aucune probabilité renvoyée) : 370 questions au lieu de 371.
- La passe de test a été interrompue puis reprise (les appels sont enregistrés un par un). Aucun appel n'a dépassé le contexte ; le plus long fait 3 694 jetons.
- Le script d'analyse a été écrit après la passe de développement et commité avant la passe de test.

## Limites

Celles du protocole restent entières : seule la décision est notée, pas la réponse ; « jamais dite » est construit en retirant des sessions ; la fenêtre est artificielle ; un seul type de registre sans modèle ; chercher est traité comme une décision coûteuse alors qu'un système pourrait toujours chercher d'abord ; seuils réglés sur 99 questions ; anglais, trois petits modèles quantifiés, un seul jeton généré ; même auteur pour la fenêtre, le registre, les consignes et la politique.
