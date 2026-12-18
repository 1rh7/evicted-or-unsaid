# Prochaines étapes

L'étude est publiée comme travail en cours (dépôt `evicted-or-unsaid`). Elle n'est pas terminée.

1. **LongMemEval** (licence MIT, 500 questions dont 30 d'abstention) : refaire la comparaison sur des conversations et des questions qui ne sont pas les miennes. C'est le test qui dira si les résultats tiennent hors de la tâche construite. Écrire et commiter le protocole avant tout lancement.
2. **Catégories non fournies** : laisser le système découvrir quels faits existent.
3. **Simuler la suite de la décision** : recherche réussie ou non, réponse de l'utilisateur, nombre d'échanges.
4. **Autres familles et tailles de modèles**, si du matériel est disponible.
5. **Fiches pédagogiques** restantes (`learning/08_statistics.md`, `learning/09_experimental_design.md`, `learning/defense_questions.md`).

Commandes utiles :
- `uv run python -m unittest discover -s tests`
- `uv run python experiments/mvt3_analyse.py`
