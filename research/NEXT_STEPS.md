# Prochaines étapes

L'étude est publiée comme travail en cours (dépôt `evicted-or-unsaid`). Elle n'est pas terminée. La première vérification externe (LongMemEval) est faite.

1. **LongMemEval, première passe : faite** (`results_lme1.md`). Reste : noter les réponses et pas seulement les décisions (juge local, vérifié sur un échantillon étiqueté à la main) ; corriger la mesure de qwen3:1.7b (laisser écrire quelques jetons) ; comparer à un système qui cherche toujours d'abord ; essayer un registre écrit par un modèle.
2. **Catégories non fournies** : laisser le système découvrir quels faits existent.
3. **Simuler la suite de la décision** : recherche réussie ou non, réponse de l'utilisateur, nombre d'échanges.
4. **Autres familles et tailles de modèles**, si du matériel est disponible.
5. **Fiches pédagogiques** restantes (`learning/08_statistics.md`, `learning/09_experimental_design.md`, `learning/defense_questions.md`).

Commandes utiles :
- `uv run python -m unittest discover -s tests`
- `uv run python experiments/mvt3_analyse.py`
- `uv run python experiments/lme_analyse.py`
