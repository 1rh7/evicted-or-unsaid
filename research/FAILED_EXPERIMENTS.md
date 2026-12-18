# Expériences échouées ou abandonnées

| Date | Expérience | Ce qui s'est passé | Leçon |
|---|---|---|---|
| 2026-12-18 | Question à 4 options (context-budget, première version) | La bonne réponse se devinait sans la conversation : elle partageait chaque attribut avec la majorité des options. | Passer au plan factoriel complet à 8 options. |
| 2026-12-18 | Modèles qwen3:8b et gemma4:12b (knows-it-forgot) | ~14 s par appel d'un token, abandonnés. | Limiter le pilote aux modèles de 4 milliards et moins sur ce matériel. |
| 2026-12-18 | gemma4:e4b chargé en même temps qu'un autre modèle | Plantage d'Ollama (0xc0000409). | Un seul modèle chargé à la fois. |
| 2026-12-18 | MVT-0b à 100 et 200 tours, premières exécutions | Erreur 400 du serveur d'embeddings (lots trop gros, puis erreur intermittente). | Lots de 32 et réessais. |
| 2026-12-18 | Générateur pilote : contrainte « jour du dîner » | La tâche est devenue trop difficile : 13 % à 33 % de bonnes réponses avec tous les faits visibles. | Éviter les contraintes exprimées par une négation dans les options. |
