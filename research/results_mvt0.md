# MVT-0 — résultat de l'analyse de marge (sans modèle)

Exécuté le 2026-12-18. Commande : `python experiments/mvt0_headroom.py --n 300 --dense`. Sortie brute : `results/mvt0.json`.
300 conversations générées (graines 1000 à 1299), fenêtre glissante, intervalles à 95 % par rééchantillonnage des conversations.

## Ce qui a été mesuré

Quand un fait nécessaire est sorti du contexte, un système **sans registre** le retrouve-t-il ?

| Budget | Faits nécessaires évincés |
|---|---:|
| 384 tokens | 93 % |
| 512 tokens | 75 % |
| 640 tokens | 56 % |

À 512 tokens, rappel des faits évincés (671 faits) :

| Système sans registre | Tous | Direct | Impersonnel | Enfoui | Implicite |
|---|---:|---:|---:|---:|---:|
| A. Mémoire structurée (extraction par règles) | 77 % | 100 % | 100 % | 100 % | 0 % |
| B. Recherche BM25, question avec options, 3 premiers | 74 % | 90 % | 96 % | 88 % | 16 % |
| B. Recherche BM25, question sans options | 48 % | 41 % | 85 % | 54 % | 12 % |
| B. Recherche BM25, question elliptique | 18 % | 19 % | 17 % | 23 % | 12 % |
| B. Recherche BM25, requête par catégorie | 73 % | 92 % | 49 % | 93 % | 56 % |
| B. Recherche dense, question elliptique | 24 % | 30 % | 16 % | 25 % | 26 % |
| B. Recherche dense, requête par catégorie | 87 % | 98 % | 88 % | 78 % | 84 % |
| **A puis B (dense, par catégorie, 3 premiers)** | **96 % [95–98]** | 100 % | 100 % | 100 % | 84 % |

Recharger tous les messages évincés coûterait en moyenne 495 tokens à ce budget, soit presque le budget lui-même.

## Lecture par rapport au critère fixé d'avance

Le critère écrit avant le test était : « si le rappel@3 sans registre dépasse 95 % sur les questions elliptiques, l'argument "la recherche rate un fait qui existe" est abandonné ».

- **Pris à la lettre, le critère n'est pas atteint** : avec la question elliptique comme requête, le rappel est de 18 % à 24 %.
- **Mais le critère était mal posé.** Un système de mémoire sérieux ne cherche pas avec la question brute : il cherche par catégorie de fait nécessaire. Dans ce cas, le meilleur système sans registre retrouve **96 % [95–98]** des faits évincés.

**Conclusion honnête : sur ce banc d'essai, l'argument de la récupération est presque mort.** Il reste 4 points de marge, tous sur les faits formulés implicitement.

## Ce qu'un registre rempli par du code ne peut pas rattraper

Les 4 % manquants sont des faits implicites que ni les règles ni la recherche ne reconnaissent. Un registre rempli par les mêmes règles a le même angle mort : il sait qu'un message a été évincé, pas qu'il contenait un régime alimentaire. Il ne peut donc pas diriger la recherche vers ce message.

## Ce qui reste possible pour le registre

Seulement l'effet sur la **décision** : savoir que quelque chose a été évincé (et quoi, quand la catégorie est connue), pour choisir entre chercher encore, demander à l'utilisateur ou s'abstenir, et pour distinguer « évincé » de « jamais dit ». C'est l'objet de MVT-1.

## Limites de ce résultat

- **L'archive est petite.** Une conversation compte environ 20 messages, et un seul contient chaque fait. Retrouver le bon message parmi les 3 premiers sur une quinzaine est facile. Sur des milliers de messages, le rappel baissera. À refaire avec des conversations longues avant de généraliser.
- **Les règles d'extraction et les formulations ont le même auteur.** Les 100 % sur les formulations connues et le 0 % sur les formulations implicites sont en partie construits.
- **Une seule tâche, en anglais, synthétique.**
- **Les requêtes par catégorie ont été écrites avant de voir les résultats**, mais par quelqu'un qui connaissait le générateur.

## MVT-0b — conversations longues (ajout du 2026-12-18)

Commande : `python experiments/mvt0_headroom.py --n <n> --turns <t> --budgets 512 --dense`. Sorties : `results/mvt0_turns{40,100,200}.json`.

Rappel des faits évincés par le meilleur système sans registre (mémoire structurée, puis recherche dense par catégorie, 3 premiers) :

| Tours | Conversations | Messages en archive | Faits retrouvés | Faits implicites retrouvés | Tokens pour tout recharger |
|---:|---:|---:|---:|---:|---:|
| 8–12 | 300 | 15 | 96 % [95–98] | 84 % | 495 |
| 40 | 200 | 74 | 94 % [92–96] | 71 % | 2 302 |
| 100 | 100 | 194 | 87 % [83–91] | 54 % | 5 956 |
| 200 | 60 | 394 | 91 % [85–95] | 58 % | 12 033 |

**Correction de la conclusion précédente.** « Presque mort » était trop fort. Le rappel baisse quand l'archive grossit, puis se stabilise autour de 87–91 % : il reste environ 10 points de marge sur les longues conversations. L'écart entre 100 et 200 tours est dans le bruit (60 conversations seulement à 200 tours).

**Ce qui ne change pas.** Les faits formulés explicitement sont retrouvés à 100 % à toutes les longueurs. Toute la marge est sur les faits implicites, et un registre rempli par les mêmes règles ne les reconnaît pas davantage. Le registre ne peut donc pas combler cette marge par lui-même ; il faudrait un meilleur extracteur, ce qui est une autre question.

**Ce que ça ajoute.** Tout recharger devient impossible : 12 000 tokens à 200 tours pour un budget de 512. Savoir *quoi* aller chercher compte de plus en plus quand la conversation s'allonge.

**Incident.** Deux exécutions ont échoué sur une erreur 400 du serveur d'embeddings, d'abord à cause de lots trop gros, puis de façon intermittente. Corrigé par des lots de 32 et des réessais.
