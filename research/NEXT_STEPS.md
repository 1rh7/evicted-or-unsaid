# Prochaines étapes

Les trois pilotes sont faits (MVT-0, MVT-1, MVT-2). À décider avec l'auteur :

1. **Rédiger et publier** une quatrième étude, au format des trois autres : question, méthode, résultats, limites. Le fil : « un registre des pertes ne sert presque à rien si on le montre au modèle ; il sert si c'est le système qui le lit ». Rien n'est publié sans accord explicite.
2. **Rendre la comparaison moins construite.** Tester une tâche où les faits nécessaires ne sont pas connus d'avance : l'analyse des dépendances devient alors une vraie source d'erreur pour la règle.
3. **Simuler la suite de la décision** : la recherche trouve-t-elle le fait, l'utilisateur répond-il, combien d'échanges en plus ?
4. **Modèles plus gros**, si du matériel est disponible : l'avantage de la règle se réduit de 2 à 4 milliards de paramètres.
5. **Banc d'essai externe** (LongMemEval, licence MIT) avant toute affirmation générale.
6. **Fiches pédagogiques** restantes (`learning/08_statistics.md`, `learning/09_experimental_design.md`, `learning/defense_questions.md`).

Commandes utiles :
- `E:\tools\uv\uv.exe run python -m unittest discover -s tests`
- `E:\tools\uv\uv.exe run python experiments/mvt2_analyse.py`
