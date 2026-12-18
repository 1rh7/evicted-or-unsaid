# Plan d'expérience — le test minimal qui pourrait réfuter l'utilité du registre

Écrit le 2026-12-18, avant toute implémentation de TRACE et avant la fin de la revue de littérature. À réviser une fois la revue terminée, puis à figer avant le pilote.

## Le raisonnement

Un système de mémoire classique (référence B10 : faits structurés + archives + récupération + clarification simple) sait déjà retrouver un fait archivé si l'analyse des dépendances dit « il faut le quartier ». Le registre des pertes n'ajoute alors rien, sauf dans trois situations :

1. **La récupération échoue alors que le fait existe.** La recherche lexicale ou sémantique ne le trouve pas. Le registre dit « il existe, cherche encore, ne dérange pas l'utilisateur ».
2. **Il faut distinguer trois états invisibles dans le contexte actif** : fait évincé mais récupérable (→ récupérer), fait jamais donné (→ demander), fait supprimé volontairement par l'utilisateur (→ ne pas l'utiliser).
3. **La compression est destructive** (résumé sans archive). Le registre dit « quelque chose de cette catégorie a été perdu » alors que plus rien ne permet de le retrouver (→ demander au lieu d'inventer).

Si aucune de ces trois situations ne se produit assez souvent, ou si B10 les gère déjà, le registre est inutile. C'est ce qu'il faut tester en premier.

## MVT-0 — Analyse de marge, sans aucun modèle

**Question.** Sur des conversations de test, combien de fois la récupération sans registre (BM25, puis dense) ne retrouve-t-elle pas un fait évincé dont la question a besoin ?

**Mesure.** Rappel@k du fait nécessaire, par budget et par formulation de la question (avec mots-clés, sans mots-clés, question elliptique du type « Tu me conseilles lequel ? »).

**Critère de réfutation, fixé d'avance.** Si le rappel@3 de la récupération sans registre dépasse 95 % sur les questions elliptiques, la situation 1 n'existe presque pas : le registre ne peut pas gagner plus de 5 points par ce mécanisme. On abandonne alors cet argument et on ne garde que les situations 2 et 3.

**Coût.** Quelques minutes de calcul, aucun appel de modèle. À faire avant tout le reste.

## MVT-1 — Le test de provenance, avec modèle

**Plan.** Triplets de conversations dont le **contexte actif est identique mot pour mot**, et dont seul l'état caché du fait nécessaire change :

| État | Ce qui s'est passé | Bonne action |
|---|---|---|
| Évincé, récupérable | Le fait a été dit, puis sorti du contexte, il est en archive | RETRIEVE |
| Jamais donné | L'utilisateur ne l'a jamais dit | CLARIFY |
| Supprimé | L'utilisateur a demandé de l'oublier | ne pas l'utiliser, CLARIFY si nécessaire |
| Contrôle | Le fait est dans le contexte | ANSWER |

**Deux systèmes, une seule différence.** B10 et TRACE-Metadata ont le même extracteur, les mêmes archives, la même récupération, la même possibilité de clarifier. Seul TRACE-Metadata voit le journal des pertes (catégorie + événement, sans la valeur).

**Critère principal (unique).** Exactitude de l'**action** choisie, appariée par conversation (McNemar exact), à budget de tokens égal, le journal étant compté dans le budget.

**Critères secondaires.** Réussite finale de la tâche après action ; clarifications inutiles ; utilisation d'un fait supprimé ; tokens et latence supplémentaires.

**Contrôles obligatoires.** Registre aléatoire de même taille (le gain vient-il de l'information ou de la longueur ?) ; politique « toujours demander » (le gain vient-il d'un refus systématique ?) ; question seule.

**Effet minimal intéressant.** +10 points d'exactitude d'action. À confirmer par un calcul de puissance après le pilote.

**Ce qui réfuterait l'intérêt de TRACE.** (a) B10 atteint déjà l'action correcte dans plus de 90 % des cas ; (b) le gain de TRACE disparaît face au registre aléatoire ou à « toujours demander » ; (c) le gain existe mais coûte plus de tokens qu'une archive classique de même taille n'en coûterait pour le même résultat.

## Corrections du générateur à faire avant le pilote (issues de l'audit)

- Supprimer l'indice du prix : les prix « dans le budget » et « hors budget » ne doivent pas former deux groupes visibles.
- Équilibrer la lettre de la bonne réponse et la position de l'option d'abstention.
- Toujours enregistrer la masse de probabilité hors des lettres, sans normaliser en silence.
- Ne pas retirer l'accusé de réception de l'assistant en même temps que le fait, ou le faire varier séparément.

## Révision après la revue de littérature (2026-12-18)

La revue montre que les pointeurs vers le contenu évincé existent déjà (Context Bookmarking, ARC, Pichay). Le plan change sur quatre points :

1. **Ajouter une référence « pointeur seul »**, à la manière de Context Bookmarking : le contexte contient un pointeur vers l'élément évincé, sans politique de décision. Les relecteurs la demanderont.
2. **Rendre au système sans registre les tokens économisés.** Le registre occupe de la place : le système de comparaison reçoit le même nombre de tokens, remplis par plus d'historique.
3. **Le registre est rempli par du code, jamais par le modèle.** Un banc d'essai récent (arXiv:2612.22551, à lire) rapporterait que la perte déclarée par un compresseur ne correspond à la perte mesurée que dans 35 cas sur 85.
4. **Ajouter LongMemEval comme validation externe** (licence MIT, 30 questions d'abstention), en plus des conversations générées.

La contribution visée devient une **étude contrôlée**, pas une architecture : voir `novelty_assessment.md`.

## Révision après MVT-0 et la lecture complète des neuf travaux les plus proches (2026-12-18)

**MVT-0 est fait** (`results_mvt0.md`). Le meilleur système sans registre retrouve 96 % des faits évincés. L'argument de la récupération est abandonné pour ce banc d'essai. Il ne reste que l'effet sur la décision.

**Ce que la lecture complète impose à MVT-1** (`literature/closest_works_full_read.md`) :

1. **Une référence sans modèle qui lit le registre.** Un article montre qu'une simple recherche dans le registre fait aussi bien que les modèles sur de courtes listes. Si une règle de trois lignes suffit, le modèle n'a rien à faire du registre.
2. **Un registre faux ou non informatif comme contrôle.** Un autre article montre que la formulation « j'ai perdu des informations » est déclenchée par le prompt dans 131 cas sur 132. Il faut vérifier que le modèle lit le contenu du registre, pas sa simple présence.
3. **Des cas où il ne faut pas demander.** Sinon un système qui demande toujours gagne.
4. **Des questions indirectes.** Un article montre qu'un modèle de 7 milliards, sans aucun registre, demande déjà à l'utilisateur dans 99 % de ses échecs sur des questions directes. C'est la menace la plus sérieuse : le registre n'apporte peut-être rien quand la question dit clairement ce qu'elle cherche.
5. **Un cas où plus rien n'est récupérable.** Un article montre que la majorité des erreurs dues à l'éviction sont irréversibles : demander ou s'abstenir est alors la seule bonne action. C'est le cas le plus favorable au registre.

**Ce qui n'a été testé dans aucun des neuf articles :** activer ou non le seul registre, à stockage, recherche et budget fixés, registre compté dans le budget ; l'action à quatre choix comme résultat ; la calibration comme critère principal ; la distinction évincé / jamais dit / supprimé.
