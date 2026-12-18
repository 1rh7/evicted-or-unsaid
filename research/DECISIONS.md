# Décisions

| Date | Décision | Raison | État |
|---|---|---|---|
| 2026-12-18 | L'audit se fait sur des copies figées (`git archive`), les trois dépôts ne sont pas modifiés. | Consigne du prompt maître ; garder les dépôts publics intacts. | Appliqué |
| 2026-12-18 | Recalcul avec un script Python indépendant, sans réutiliser le code d'analyse des dépôts. | Un audit qui réutilise le code audité ne vérifie rien. | Appliqué |
| 2026-12-18 | Le premier test sera une analyse de marge sans modèle (MVT-0), avant toute architecture. | Si la récupération sans registre réussit déjà presque toujours, le registre ne peut rien apporter par ce mécanisme. | Planifié |
| 2026-12-18 | Le critère principal de MVT-1 est l'exactitude de l'action, pas l'exactitude de la réponse. | Le registre agit sur la décision (récupérer, demander, s'abstenir). | À figer après la revue |
| 2026-12-18 | Le dépôt TRACE reste local. Rien n'est publié, déposé ou soumis sans accord explicite. | Consigne du prompt maître. | Appliqué |
