# État du projet TRACE

Dernière mise à jour : 2026-12-18. Le projet s'appelait TRACE au départ ; il s'appelle maintenant « Evicted or unsaid? ».

**Statut : quatre expériences pilotes réalisées et publiées comme travail en cours. L'architecture n'est pas nouvelle (voir `novelty_assessment.md`). Première vérification externe sur LongMemEval faite le 2026-12-19 (`results_lme1.md`) : la comparaison principale se retrouve, mais une règle sans modèle obtient l'essentiel du gain. Deuxième vérification (`results_lme2.md`) : une fois les réponses notées, chercher à chaque question bat le système hybride.**

| Phase | Travail | État |
|---|---|---|
| 0 | Auditer les trois dépôts et le matériel | **Terminé** — voir `preliminary_studies.md`, `COMPUTE_BUDGET.md` |
| 1 | Revue de littérature | **Premier passage terminé** — 71 travaux, résumés seulement ; voir `novelty_assessment.md`. Les 9 travaux les plus proches ont été lus en entier (`literature/closest_works_full_read.md`). |
| 2 | Concevoir le protocole | Protocole de MVT-1 figé avant exécution (`protocol_mvt1.md`). |
| 7 | Pilote | **Exécuté** — MVT-0, MVT-0b et MVT-1 (`results_mvt0.md`, `results_mvt1.md`). Résultat du pilote : le registre ne change pas la décision sur la question à options ; effet mitigé sur la question directe. MVT-2 (`results_mvt2.md`) : une règle hors modèle qui lit le registre choisit la bonne action bien plus souvent que le modèle, avec des erreurs moins dangereuses. MVT-3 (`results_mvt3.md`) : sans les avantages donnés à la règle, un système hybride (le modèle perçoit, le code décide) garde 16 à 35 points d'avance, mais pose plus de questions inutiles et dépend de la qualité de perception du modèle. |
| 3–12 | Dépôt, benchmark, références, TRACE, pilote, étude, analyse, rédaction, reproduction, diffusion | Non commencé |

## Ce qui est établi
- Les 61 chiffres vérifiés des trois README se recalculent depuis les données brutes.
- Les deux expériences sans modèle se reproduisent à l'identique.
- Le matériel : RTX 2070 SUPER 8 Go, 16 Go de RAM.

## Ce que l'audit a trouvé de problématique
- knows-it-forgot : pour gemma4:e4b sans aucun fait, 72,5 % de la probabilité tombe hors des lettres de réponse ; la « confiance de 56 % » publiée vaut 17,5 % en brut.
- Les deux études conversationnelles : le prix trahit en partie la bonne réponse (29 % en choisissant le moins cher, contre 12,5 % supposé).
- Les études mesurent la détection d'un contexte insuffisant, pas la détection d'un oubli.

## Où reprendre
Lire `NEXT_STEPS.md`.
