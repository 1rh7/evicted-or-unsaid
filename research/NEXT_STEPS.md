# Prochaines étapes

1. **Lire en entier les 7 travaux les plus proches** (liste dans `novelty_assessment.md`), en cherchant surtout une comparaison « avec pointeurs / sans pointeurs » à stockage égal. Si elle existe, revoir encore la contribution.
2. **Décider avec l'auteur** : nouveau nom du projet (« TRACE » est très utilisé, et TRACE-Memory existe), nom de publication, erratum du README de knows-it-forgot, installation de `uv`.
3. **Compléter la revue** : axe interaction humain-IA, puis recherche par citations à partir des travaux les plus proches.
4. **MVT-0** : corriger le générateur (prix, lettres), puis mesurer le rappel de la récupération sans registre. Aucun modèle nécessaire.
5. **Écrire les fiches pédagogiques** `learning/06_uncertainty.md` et `learning/07_calibration.md`, en partant de l'erreur de normalisation trouvée par l'audit.
6. **Figer le protocole** (hypothèse nulle, contraste, effet minimal) avant le pilote.

Prochaine commande utile : `python research/audit/recompute.py`
