# MVT-3 — la même question, sans dire au système ce dont la question a besoin

Exécuté le 2026-12-18 selon `protocol_mvt3.md`, commité avant le lancement (commit `c2ae615`).
Commandes : `python experiments/mvt3_run.py <modèle> --n 150`, puis `python experiments/mvt3_analyse.py`.
Données brutes : `results/raw/mvt3-*.jsonl` (32 400 mesures, aucune erreur). Résumé : `results/mvt3_summary.json`.
**Pilote exploratoire.** Trois petits modèles, une tâche synthétique.

## Ce qui change par rapport à MVT-2

Les faits nécessaires varient selon la question et ne sont pas donnés au système. Le système **hybride** interroge le modèle par oui ou non (« ce fait est-il visible ? », « est-il nécessaire ? »), puis du code applique la décision. L'ancienne règle à mots-clés de MVT-2 est conservée telle quelle pour comparaison.

## Critère principal

Exactitude de la meilleure action, mélange de conditions fixé d'avance, quatre variantes de question à poids égal :

| Modèle | Modèle seul | Modèle + registre | Règle à mots-clés | Hybride | Hybride, seuil 0,5 | Borne supérieure |
|---|---:|---:|---:|---:|---:|---:|
| gemma4:e2b | 32 % | 33 % | 67 % | 68 % | 47 % | 83 % |
| gemma4:e4b | 47 % | 59 % | 69 % | 77 % | 74 % | 88 % |
| qwen3:1.7b | 15 % | 18 % | 56 % | 34 % | 35 % | 62 % |

Hybride − modèle + registre : gemma4:e2b **+35 [33 ; 37]**, gemma4:e4b **+18 [16 ; 20]**, qwen3:1.7b **+16 [13 ; 19]**. p = 0,0015 après correction de Holm pour les trois. L'effet minimal intéressant était de 10 points.

La borne supérieure applique la même décision avec les vrais ensembles « nécessaire » et « visible ». Elle n'atteint pas 100 % parce que le modèle se trompe encore en choisissant l'option quand il doit répondre.

## Par situation

| gemma4:e4b | Modèle + registre | Règle à mots-clés | Hybride |
|---|---:|---:|---:|
| Rien ne manque | 79 % | 73 % | 65 % |
| Fait évincé | 42 % | 56 % | 70 % |
| Fait jamais dit | 51 % | 71 % | 85 % |
| Fait supprimé | 64 % | 75 % | 88 % |
| Fait manquant mais **inutile** pour la question | 71 % | 0 % | 66 % |

| gemma4:e2b | Modèle + registre | Règle à mots-clés | Hybride |
|---|---:|---:|---:|
| Rien ne manque | 75 % | 66 % | 53 % |
| Fait évincé | 19 % | 56 % | 61 % |
| Fait jamais dit | 18 % | 71 % | 76 % |
| Fait supprimé | 18 % | 75 % | 80 % |
| Fait manquant mais **inutile** pour la question | 74 % | 0 % | 37 % |

## Erreurs dangereuses

Part des cas où le décideur s'engage sur une mauvaise option :

| Modèle | Modèle + registre | Règle à mots-clés | Hybride |
|---|---:|---:|---:|
| gemma4:e2b | 47 % | 2 % | 8 % |
| gemma4:e4b | 15 % | 0 % | 8 % |
| qwen3:1.7b | 49 % | 14 % | 28 % |

## Qualité de la perception par le modèle

Exactitude équilibrée des deux questions par oui ou non, sur les graines de test, avec les seuils fixés sur les graines de développement (entre parenthèses : valeur obtenue en développement) :

| Modèle | « Ce fait est-il visible ? » | « Est-il nécessaire ? » |
|---|---:|---:|
| gemma4:e2b | 0,886 (0,885) | 0,765 (0,770) |
| gemma4:e4b | 0,953 (0,951) | 0,938 (0,947) |
| qwen3:1.7b | 0,595 (0,654) | 0,507 (0,533) |

Avec le seuil ordinaire de 0,5, gemma4:e2b tombe à 0,533 sur la première question : il répond « non » presque toujours.

## Lecture selon les critères fixés d'avance

1. *« L'hybride ne dépasse pas MR de 10 points »* : non. Il le dépasse de 16 à 35 points.
2. *« L'hybride au seuil 0,5 ne fait pas mieux que MR »* : non, il fait mieux de 14 à 17 points. Mais pour gemma4:e2b, le seuil réglé apporte 21 points de plus que le seuil 0,5.
3. *« Les seuils ne se transfèrent pas »* : non pour les deux modèles gemma (écarts de moins de 0,01). Pour qwen3:1.7b la perception est proche du hasard, en développement comme en test.
4. *« L'hybride pose plus de questions inutiles que MR quand le fait manquant n'est pas nécessaire »* : **oui.** 37 % de bonnes actions contre 74 % pour gemma4:e2b, 66 % contre 71 % pour gemma4:e4b.
5. *« L'hybride s'engage aussi souvent sur une mauvaise option »* : non. 8 % contre 47 % (gemma4:e2b), 8 % contre 15 % (gemma4:e4b), 28 % contre 49 % (qwen3:1.7b).

## Ce que le pilote établit

**Observé.**
- Sans ses avantages, la règle à mots-clés s'effondre là où on l'attendait : 0 % de bonnes actions quand le fait manquant n'est pas nécessaire, car elle suppose que tout l'est.
- Un système qui laisse le modèle percevoir et le code décider fait mieux que le modèle seul face au registre, de 16 à 35 points, et s'engage moins souvent sur une mauvaise option.
- Ce système se trompe plus que le modèle quand rien ne manque : 53 % contre 75 % (gemma4:e2b), 65 % contre 79 % (gemma4:e4b). Il pose des questions inutiles.
- Tout dépend de la perception. Pour qwen3:1.7b, dont la perception est proche du hasard, l'hybride fait 22 points de moins que la règle à mots-clés.
- L'avantage diminue quand le modèle grossit : +35 points à 2 milliards de paramètres, +18 à 4 milliards. Le modèle de 4 milliards tire lui-même 12 points du registre ; celui de 2 milliards, 1 point.

**Déduit.**
- Séparer « comprendre » et « décider » aide les petits modèles sur cette tâche, au prix de questions inutiles et de six appels supplémentaires d'un token par question.
- Le gain vient des cas où un fait nécessaire manque, parce que le modèle livré à lui-même répond quand même.
- La tendance avec la taille laisse penser que l'écart se réduirait encore avec des modèles plus gros. Deux tailles d'une seule famille ne suffisent pas à l'affirmer.

**Reste hypothétique.**
- La généralisation à une autre tâche, à des catégories non fournies, à d'autres familles de modèles.
- Le comportement après la décision.

## Limites

- Les noms des trois catégories sont donnés au système. Dans une conversation réelle, il faudrait aussi les découvrir.
- La question « est-il nécessaire ? » contient une indication (« seulement si les restaurants diffèrent sur ce point »).
- Les seuils ont été réglés sur 40 conversations issues du même générateur que le test. Pour gemma4:e2b, le seuil retenu (3,6 × 10⁻⁷) est extrême ; il se transfère ici, mais rien ne garantit qu'il tiendrait ailleurs.
- qwen3:1.7b reste au plancher : avec tous les faits visibles, la borne supérieure n'atteint que 28 %.
- Un seul pas de décision, une tâche synthétique, en anglais, trois modèles quantifiés, réponse forcée en un token.
- Le même auteur a écrit le générateur, les consignes et la règle de décision.
- Le mélange de conditions du critère principal repose en partie sur une hypothèse (5 % de registres faux).
