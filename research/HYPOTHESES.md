# Hypothèses

Les huit hypothèses du prompt maître (H1 à H8) sont reprises telles quelles. Pour chacune, l'hypothèse nulle, le contraste, l'unité d'analyse, l'effet minimal et le critère de réfutation seront écrits **avant** le test, après la revue de littérature.

État au 2026-12-18 :

| ID | Hypothèse | État |
|---|---|---|
| H1 | Un budget réduit augmente les pertes pertinentes. | Déjà observé dans context-budget (étude préliminaire, tâche unique). |
| H2 | La confiance reste trop élevée quand les faits disparaissent. | Observé pour qwen3:1.7b et gemma4:e2b. **Non établi pour gemma4:e4b** après l'audit (voir `preliminary_studies.md`, §4.1). |
| H3 | Le registre améliore la détection d'insuffisance. | **Pilote défavorable** sur la question à options (aucun gain utile) ; gain de 13 points pour gemma4:e4b sur la question directe. Voir `results_mvt1.md`. Non confirmatoire. |
| H4 | La récupération ciblée améliore les réponses. | Non testé. |
| H5 | Le système réduit les erreurs dangereuses. | **Pilote favorable pour une règle hors modèle** : 1–16 % d'engagements sur une mauvaise option contre 27–83 % (MVT-2). Pas pour le registre montré au modèle. Non confirmatoire. |
| H6 | TRACE améliore le compromis coût–fiabilité. | Non testé. |
| H7 | Le gain est plus grand pour les petits modèles. | Non testé. Trois modèles de deux familles ne suffisent pas à l'établir. |
| H8 | L'abstention contrôlée évite des erreurs sans excès de refus. | Non testé. |

**Contraste principal pressenti :** exactitude de l'action, TRACE-Metadata contre B10, sur des triplets à contexte actif identique. À figer avant le pilote.
