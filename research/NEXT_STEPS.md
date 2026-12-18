# Prochaines étapes

1. **Décider avec l'auteur** : nouveau nom du projet, nom de publication, erratum du README de knows-it-forgot, installation de `uv`.
2. **MVT-0b** : refaire l'analyse de marge avec des conversations longues (des centaines de messages), pour savoir si les 96 % tiennent quand l'archive grossit.
3. **Figer MVT-1** : hypothèse nulle, contraste principal (exactitude de l'action), effet minimal, contrôles imposés par la lecture complète (registre faux, référence sans modèle, cas où il ne faut pas demander, questions indirectes, cas irrécupérable).
4. **Construire MVT-1** : triplets à contexte actif identique (évincé / jamais dit / supprimé / contrôle), systèmes B10 et registre, puis pilote sur gemma4:e2b, qwen3:1.7b et gemma4:e4b.
5. **Fiches pédagogiques** : `learning/06_uncertainty.md`, `learning/07_calibration.md`.
6. **Compléter la revue** : axe interaction humain-IA.

Commandes utiles :
- `python -m unittest discover -s tests`
- `python experiments/mvt0_headroom.py --n 300 --dense`
- `python research/audit/recompute.py`
