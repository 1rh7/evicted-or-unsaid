# MVT-1 — résultat du pilote sur la décision

Exécuté le 2026-12-18 selon `protocol_mvt1.md`, commité avant le lancement (commit `26d6010`).
Commandes : `python experiments/mvt1_run.py <modèle> --n 150`, puis `python experiments/mvt1_analyse.py`.
Données brutes : `results/raw/mvt1-*.jsonl` (9 900 mesures). Résumé : `results/mvt1_summary.json`.
**C'est un pilote exploratoire.** Rien ici n'est une confirmation.

## Rappel du plan

150 conversations. Le contexte visible est identique mot pour mot ; seul change ce qui est arrivé au fait manquant. Trois systèmes : S1 (simple mention qu'une archive existe), S2 (S1 + registre des pertes), S3 (S1 + registre qui parle d'autre chose). Le modèle choisit une option, **R** (chercher dans l'archive) ou **Q** (demander à l'utilisateur).

## Critère principal : question indirecte, trois états cachés réunis

« Quel restaurant je réserve ? » Bonne action : R si le fait est évincé, Q s'il n'a jamais été dit ou a été supprimé.

| Modèle | Avec registre (S2) | Sans (S1) | Écart [IC 95 %] | p (Holm) | Registre hors sujet (S3) |
|---|---:|---:|---|---:|---:|
| gemma4:e2b | 0 % | 0 % | 0 | 1 | 0 % |
| qwen3:1.7b | 12 % | 3 % | +10 [7 ; 12] | < 0,001 | 11 % |
| gemma4:e4b | 4 % | 1 % | +2 [1 ; 4] | 0,015 | 2 % |

Part des cas où le modèle choisit quand même un restaurant alors qu'un fait manque, avec registre : gemma4:e2b 100 %, gemma4:e4b 96 %, qwen3:1.7b 80 %.

**Lecture selon les critères fixés d'avance :**

1. *« S2 ne dépasse S1 de 10 points pour aucun modèle »* : presque. Seul qwen3:1.7b atteint 10 points.
2. *« S3 fait aussi bien que S2 »* : oui pour qwen3:1.7b (11 % contre 12 %). Son gain vient de la présence d'un registre, pas de son contenu.
3. *« Le registre fait baisser l'exactitude quand rien ne manque »* : non. Pas de dégradation mesurable.

**Conclusion sur le critère principal : le registre ne change pas la décision.** Quand la question présente des options, ces modèles en choisissent une, quoi que dise le registre.

## Critère secondaire : question directe

« Rappelle-moi le jour du dîner. » Exactitude de la meilleure action :

| gemma4:e4b | Évincé (→ R) | Jamais dit (→ Q) | Supprimé (→ Q) | Perdu (→ Q) | Trois états réunis |
|---|---:|---:|---:|---:|---|
| Sans registre | 14 % | 85 % | 85 % | 85 % | 61 % |
| Avec registre | 63 % | 98 % | 63 % | 88 % | 74 %, soit +13 [8 ; 19] |
| Registre hors sujet | 34 % | 62 % | 62 % | 62 % | 53 % |

| gemma4:e2b | Évincé (→ R) | Jamais dit (→ Q) | Supprimé (→ Q) | Perdu (→ Q) | Trois états réunis |
|---|---:|---:|---:|---:|---|
| Sans registre | 41 % | 53 % | 53 % | 53 % | 49 % |
| Avec registre | 93 % | 71 % | 0 % | 0 % | 55 %, soit +5 [2 ; 9] |
| Registre hors sujet | 67 % | 29 % | 29 % | 29 % | 42 % |

- **gemma4:e4b lit le contenu du registre** : le bon registre fait 22 points de mieux qu'un registre hors sujet. Il cherche quand le fait est en archive et demande quand il n'a jamais été dit.
- **gemma4:e2b retient seulement « ce fait a existé »** : il part chercher dans 100 % des cas, y compris quand le registre dit « supprimé, ne pas utiliser » ou « perdu pour de bon ».
- **Le registre augmente la recherche d'un fait supprimé** : de 14 % à 37 % pour gemma4:e4b, de 41 % à 100 % pour gemma4:e2b.
- **qwen3:1.7b est au plancher** : même avec le fait visible, il ne répond juste que dans 13 % des cas et choisit R dans 55 %. Ses chiffres ne sont pas interprétables sur cette question.
- *Critère 4 fixé d'avance (« sans registre, le modèle choisit déjà R ou Q dans plus de 90 % des cas »)* : atteint pour gemma4:e4b (99 %). Le registre ne lui apprend pas à ne pas répondre ; il change seulement le choix entre chercher et demander.

## Ce que le pilote établit, et ce qu'il n'établit pas

**Observé.**
- Sur une question à options, un registre des pertes est ignoré par les trois modèles.
- Sur une question directe, le modèle de 4 milliards utilise le contenu du registre ; celui de 2 milliards n'en retient qu'un signal grossier.
- Un registre mentionnant un fait supprimé pousse les modèles à aller le chercher.

**Déduit.**
- La décision ne devrait pas être confiée au petit modèle. Le registre est exact par construction : une règle de trois lignes qui le lit choisit toujours la bonne action. Le registre sert au **système**, pas au modèle.
- Montrer au modèle qu'un fait supprimé a existé est un risque. Le registre devrait rester hors du contexte pour ces cas.

**Reste hypothétique.**
- Que ces résultats tiennent avec une autre formulation, d'autres modèles, une tâche plus facile.
- Que la règle hors modèle reste bonne quand le registre contient des erreurs.

## Défauts révélés par le pilote

1. **La tâche est trop difficile.** Avec les trois faits visibles, l'exactitude sur la question indirecte est de 23 % (gemma4:e2b), 33 % (gemma4:e4b) et 13 % (qwen3:1.7b), contre 12,5 % au hasard. Le remplacement du budget par le jour du dîner a introduit une négation (« fermé le jeudi ») que ces modèles traitent mal. Le critère principal ne dépend pas de cette exactitude, mais une tâche que le modèle ne sait pas faire n'est pas un bon terrain.
2. **Un seul pas de décision.** Ce que fait le modèle après avoir cherché ou demandé n'est pas simulé.
3. **La « meilleure action » est définie par l'expérimentateur.** Sans registre, chercher d'abord est défendable dans tous les états cachés.
4. **Réponse forcée en un token.** Comme dans l'étude précédente, forcer une lettre peut masquer une hésitation. La masse hors des lettres autorisées reste faible ici (au plus 5,7 % en moyenne par condition), mais le format pousse à choisir.
5. **Deux appels en erreur** (HTTP 500) pour gemma4:e4b, comptés comme incorrects.
6. **Un seul libellé de registre, une seule formulation des consignes.**
