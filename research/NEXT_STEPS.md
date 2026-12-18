# Prochaines étapes

1. **Intégrer la revue de littérature** quand les deux axes sont revenus : fusionner les CSV dans `related_work_matrix.csv`, écrire `literature_review.md`, `research_gap.md`, `novelty_assessment.md`, `search_protocol.md`, `references.bib`. Vérifier les homonymes de « TRACE ».
2. **Décider avec l'auteur** : nom de publication, erratum du README de knows-it-forgot, installation de `uv` (voir `OPEN_QUESTIONS.md`).
3. **Réviser `EXPERIMENT_PLAN.md`** à la lumière des travaux les plus proches. Si un équivalent existe, réorienter vers une comparaison contrôlée ou un benchmark.
4. **MVT-0** : corriger le générateur (prix, lettres), puis mesurer le rappel de la récupération sans registre. Aucun modèle nécessaire.
   Prochaine commande utile : `python research/audit/recompute.py` (vérifie que l'audit tourne toujours), puis création de `benchmark/generators/`.
5. **Initialiser le dépôt** (`pyproject.toml`, tests hors ligne) seulement après l'étape 3.
