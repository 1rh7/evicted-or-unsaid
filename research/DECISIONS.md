# Décisions

| Date | Décision | Raison | État |
|---|---|---|---|
| 2026-12-18 | L'audit se fait sur des copies figées (`git archive`), les trois dépôts ne sont pas modifiés. | Consigne du prompt maître ; garder les dépôts publics intacts. | Appliqué |
| 2026-12-18 | Recalcul avec un script Python indépendant, sans réutiliser le code d'analyse des dépôts. | Un audit qui réutilise le code audité ne vérifie rien. | Appliqué |
| 2026-12-18 | Le premier test sera une analyse de marge sans modèle (MVT-0), avant toute architecture. | Si la récupération sans registre réussit déjà presque toujours, le registre ne peut rien apporter par ce mécanisme. | Planifié |
| 2026-12-18 | Le critère principal de MVT-1 est l'exactitude de l'action, pas l'exactitude de la réponse. | Le registre agit sur la décision (récupérer, demander, s'abstenir). | À figer après la revue |
| 2026-12-18 | Le dépôt TRACE reste local. Rien n'est publié, déposé ou soumis sans accord explicite. | Consigne du prompt maître. | Appliqué |
| 2026-12-18 | Remplacer la contrainte de budget par le jour du dîner dans le générateur pilote. | Le prix laissait deviner la bonne option sans le fait (audit, §4.2). Un jour de fermeture n'a pas ce biais. | Appliqué |
| 2026-12-18 | Abandonner l'argument de la récupération pour le premier article ; ne garder que l'effet sur la décision. | MVT-0 : 96 % des faits évincés sont retrouvés sans registre. | Appliqué, à revoir après MVT-0b |
| 2026-12-18 | Le critère de réfutation de MVT-0 a été réinterprété après le test (requête par catégorie au lieu de la question elliptique). | Le critère initial ne correspondait pas à ce que ferait un système sans registre. Écart signalé, les deux lectures sont rapportées. | Signalé |
| 2026-12-18 | Le projet s'appelle désormais « Evicted or unsaid? » (dépôt `evicted-or-unsaid`). | « TRACE » est porté par au moins six projets, dont TRACE-Memory. Choix laissé par l'auteur. | Appliqué |
| 2026-12-18 | Nom de publication : Ryad Hamzaoui. | Décision de l'auteur. | Appliqué |
| 2026-12-18 | `uv` installé (binaire officiel) pour gérer l'environnement Python. | Environnement reproductible via `uv.lock`. | Appliqué |
| 2026-12-18 | Protocole de MVT-1 écrit et commité avant toute requête à un modèle. | Séparer ce qui est décidé d'avance de ce qui est observé. | Appliqué |
| 2026-12-18 | Corrections publiées sur knows-it-forgot, context-budget et le profil GitHub. | Accord de l'auteur. knows-it-forgot : confiance non renormalisée (18 % et non 56 % pour gemma4:e4b sans fait), deux limites ajoutées, trois travaux proches cités, note de correction datée. context-budget : indice du prix chiffré (22 %). | Appliqué |
| 2026-12-18 | Suite retenue : option B (qui doit décider, le modèle ou une règle hors modèle ?), avec les corrections de l'option C. | Recommandation acceptée par l'auteur. | En cours |
| 2026-12-18 | Publication du dépôt comme travail en cours, avec LongMemEval annoncé comme prochaine étape. | Accord explicite de l'auteur. | Appliqué |
| 2026-12-19 | LME-1 : registre à mots-clés choisi comme principal sur les questions de développement, avant tout modèle ; seuils gelés avant le test ; rien changé après avoir vu le défaut de mesure de qwen3:1.7b. | Protocole `protocol_lme1.md`. | Appliqué |
