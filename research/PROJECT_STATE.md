# État du projet TRACE

Dernière mise à jour : 2026-12-18.

**Statut : projet de recherche en phase 1–2. Aucune expérience TRACE n'a été réalisée. L'architecture n'est pas nouvelle ; une question empirique contrôlée reste ouverte (voir `novelty_assessment.md`).**

| Phase | Travail | État |
|---|---|---|
| 0 | Auditer les trois dépôts et le matériel | **Terminé** — voir `preliminary_studies.md`, `COMPUTE_BUDGET.md` |
| 1 | Revue de littérature | **Premier passage terminé** — 71 travaux, résumés seulement ; voir `novelty_assessment.md`. Lecture complète des 7 travaux les plus proches à faire. |
| 2 | Concevoir le protocole | Commencé — test minimal de réfutation écrit dans `EXPERIMENT_PLAN.md`, à figer après la revue |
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
