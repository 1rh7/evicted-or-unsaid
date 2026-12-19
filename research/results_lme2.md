# LME-2 — les réponses, un système qui cherche toujours, et la mesure corrigée de qwen3:1.7b

Exécuté le 2026-12-19 selon `protocol_lme2.md`, commité avant toute réponse sur les questions de test (commit `28914bb`). Scripts d'analyse commités avant que les réponses de test existent (commit `fc4812d`).
Données brutes : `results/raw/lme2-answers-*.jsonl` (909 réponses de développement, 3 501 de test), `results/raw/lme2-judged-*.jsonl`, `results/raw/lme1b-*.jsonl`. Résumés : `results/lme2_summary.json`, `results/lme1b_summary.json`.
**Pilote exploratoire.** Les réponses sont notées par un modèle local (gemma4:12b) avec les consignes de notation du benchmark, copiées mot pour mot. **Ce juge n'a pas été comparé à un humain.** Les exactitudes ne sont pas comparables aux chiffres publiés de LongMemEval, qui utilisent GPT-4o comme juge.

## Partie A — les réponses, sur le benchmark tel quel

398 questions de test (371 à réponse, 27 d'abstention), historique inchangé, preuve hors de la fenêtre. Trois lecteurs écrivent une réponse à partir de la fenêtre seule, de la fenêtre plus 5 échanges trouvés par BM25, ou de la fenêtre plus les échanges de preuve (référence).

### Critère principal : l'hybride contre « toujours chercher »

Part de réponses jugées correctes :

| Lecteur | Sans mémoire | **Toujours chercher** | Modèle seul | Modèle + registre | Règle | **Hybride** | Hybride, seuil 0,5 | Preuve fournie (référence) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| gemma4:e2b | 8 % | **41 %** [36 ; 46] | 26 % | 21 % | 31 % | 29 % [25 ; 33] | 16 % | 53 % [48 ; 58] |
| gemma4:e4b | 7 % | **49 %** [44 ; 54] | 21 % | 30 % | 36 % | 44 % [38 ; 48] | 26 % | 61 % [56 ; 65] |
| qwen3:1.7b | 9 % | **33 %** [28 ; 38] | 31 % | 32 % | 26 % | 15 % [12 ; 19] | 25 % | 40 % [35 ; 45] |
| qwen3:1.7b, lecture corrigée | 9 % | **33 %** | 31 % | 32 % | 26 % | 21 % [17 ; 26] | 25 % | 40 % |

Hybride − toujours chercher : gemma4:e2b **−12 [−16 ; −9]**, gemma4:e4b **−6 [−8 ; −3]**, qwen3:1.7b **−18 [−22 ; −13]** (lecture corrigée : −12 [−16 ; −8]) ; p = 0,003 après correction de Holm pour les trois.

**Chercher à chaque question bat le système hybride pour les trois lecteurs.** C'est ce que j'avais écrit attendre dans le protocole : ici la preuve n'est jamais à l'écran, donc chercher est toujours la bonne action sur les 371 questions à réponse, et décider ne peut que faire perdre.

### Ce que la décision fait gagner

| | gemma4:e2b | gemma4:e4b | qwen3:1.7b (lecture corrigée) |
|---|---:|---:|---:|
| Questions où l'hybride lance une recherche | 61 % | 85 % | 18 % (40 %) |
| Questions d'abstention réussies sur 27 — toujours chercher | 23 | 25 | 13 |
| — hybride | 26 | 26 | 26 (22) |
| — sans mémoire | 27 | 27 | 18 |

- L'hybride évite 39 % et 15 % des recherches pour les deux modèles gemma, au prix de 12 et 6 points d'exactitude.
- Sur les questions d'abstention, l'hybride fait un peu mieux que « toujours chercher » pour gemma (26 contre 23 et 25) et nettement mieux pour qwen3:1.7b (26 ou 22 contre 13) : ce lecteur invente une réponse une fois sur deux quand on lui montre des résultats de recherche proches. Avec 27 questions, seul l'écart de qwen est net.
- Le système sans mémoire réussit toutes les questions d'abstention pour gemma : il n'a rien sous les yeux, donc il dit qu'on ne lui a rien dit. Ce n'est pas une qualité.

### Ce qui limite vraiment : la recherche, puis le lecteur

| | gemma4:e2b | gemma4:e4b | qwen3:1.7b |
|---|---:|---:|---:|
| Toujours chercher − sans mémoire | +33 [29 ; 38] | +42 [37 ; 47] | +24 [19 ; 29] |
| Preuve fournie − toujours chercher | +12 [8 ; 16] | +12 [7 ; 16] | +7 [3 ; 11] |
| Réponse correcte quand la recherche a trouvé une preuve (323 questions) | 41 % | 51 % | 34 % |
| Réponse correcte quand elle n'en a trouvé aucune (48 questions) | 15 % | 13 % | 15 % |

La recherche BM25 ramène au moins un échange de preuve parmi les 5 dans 87 % des questions à réponse, et tous les échanges de preuve dans 62 %. Même avec la preuve fournie, les lecteurs ne dépassent pas 53 %, 61 % et 40 %.

Par type de question, avec la preuve fournie, gemma4:e4b : un seul message de l'utilisateur 94 %, mise à jour d'une information 72 %, plusieurs sessions 53 %, message de l'assistant 52 %, raisonnement sur les dates 47 %, préférences 28 %.

### Vérifications du juge

| Vérification | Résultat |
|---|---|
| Second juge (qwen3:8b) sur 300 réponses tirées au hasard | accord sur 279 (93 %) ; dans 20 des 21 désaccords, c'est le second juge qui dit « correct » |
| Réponses contenant la bonne réponse mot pour mot (509) | 87 % jugées correctes |
| Part de réponses jugées correctes en tout | 32 % |
| Étiquetage à la main | **non fait.** 60 réponses tirées au hasard attendent dans `research/judge_sample_to_label.csv` |

Le juge principal est donc plutôt sévère par rapport au second. Si on prenait le second juge, les exactitudes monteraient ; rien n'indique que l'ordre des systèmes changerait, mais ce n'est pas vérifié.

### Verdict sur les critères fixés à l'avance

| Critère (ce qui compterait contre une couche de décision) | Observé | Verdict |
|---|---|---|
| 1. « Toujours chercher » est au moins aussi exact que l'hybride pour chaque lecteur | −12, −6, −18 (−12) | **rempli** |
| 2. L'hybride n'est pas plus exact que « toujours chercher » sur les questions d'abstention non plus | 26 contre 23, 26 contre 25, 26 (22) contre 13 | non rempli ; net seulement pour qwen3:1.7b |
| 3. Les réponses avec recherche sont à peine meilleures que sans (moins de 10 points) | +33, +42, +24 | non rempli : la recherche compte |

## Partie B — LME-1b : la lecture corrigée pour qwen3:1.7b

Les deux questions oui/non sont reposées avec 8 jetons au plus ; la probabilité de Yes et No est lue à la première position où le jeton le plus probable est l'un des deux. Sur 2 307 appels de test, un Yes ou un No apparaît toujours dans les 8 jetons, et au premier jeton dans 770 cas. Yes et No reçoivent alors 98 % de la probabilité à la question sur le registre, contre 3 % dans LME-1.

| qwen3:1.7b, registre à mots-clés | LME-1 (lecture d'origine) | LME-1b (lecture corrigée) |
|---|---:|---:|
| Hybride, exactitude de la meilleure action | 57 % | 60 % |
| Hybride − modèle + registre | +23 [21 ; 25] | +25 [23 ; 28] |
| Hybride − règle sans modèle | −20 [−23 ; −17] | −17 [−21 ; −15] |
| Séparer « évincée » de « jamais dite » | 0,50 | 0,56 [0,52 ; 0,59] |
| Question sur le registre : aire sous la courbe | 0,68 | 0,67 |
| — exactitude équilibrée au seuil de développement (développement) | 0,59 (0,66) | 0,63 (0,68) |

La mesure est maintenant valide, et la conclusion ne change pas : ce modèle répond mal à la question sur le registre (0,67, contre 0,82 pour le simple recouvrement de mots), et son système hybride reste 17 points sous la règle sans modèle. Cette correction a été faite après avoir vu les résultats de test de LME-1 ; les chiffres d'origine restent dans `results_lme1.md`.

## Ce que cela dit de l'ensemble de l'étude

1. Dans LME-1, l'hybride prenait de meilleures **décisions** que le modèle avec le registre. C'est toujours vrai.
2. Mais sur le benchmark tel quel, où la preuve n'est jamais à l'écran, **la meilleure décision est toujours la même : chercher.** Un système sans aucune couche de décision fait mieux, de 6 à 18 points.
3. La couche de décision ne se justifie donc ici que par le coût (recherches évitées) ou par les questions sans réponse, et seulement pour le plus petit lecteur de façon nette.
4. Ce qui limite l'exactitude finale n'est pas la décision : c'est la recherche (une preuve manquée dans 13 % des questions) et surtout la lecture (au mieux 61 % avec la preuve fournie).

## Limites

Celles du protocole : juge local non validé contre un humain ; une seule méthode de recherche, cinq résultats, une taille de fenêtre, 150 jetons de réponse ; décisions reprises de LME-1 ; fenêtre qui ne contient jamais la preuve, ce qui est le cas le plus défavorable à une décision ; trois petits modèles quantifiés, une exécution chacun.
