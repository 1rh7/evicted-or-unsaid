# Journal de recherche

## 2026-12-18 — Phase 0 : audit

**Fait.**
- Versions figées des trois dépôts (SHA dans `preliminary_studies.md`), copies exportées par `git archive` dans `research/audit/_work/` (non versionné).
- Relance des deux expériences déterministes : résultats identiques aux fichiers publiés.
- Script indépendant `research/audit/recompute.py` : 61 affirmations chiffrées sur 61 recalculées.
- Analyse de la masse de probabilité hors lettres par condition (`research/audit/letter_mass_by_condition.json`).
- Test d'un indice par le prix sur les 120 conversations de knows-it-forgot.
- Matériel détecté, plan de test minimal écrit.
- Revue de littérature lancée sur deux axes.

**Observé.** Tous les chiffres publiés se recalculent. Pour gemma4:e4b en format à huit options sans aucun fait, le premier token le plus probable n'est jamais une lettre (« Depends », « The »).

**Déduit.** La normalisation sur les lettres masque l'hésitation du plus gros modèle. Le résultat « les modèles restent sûrs d'eux sans aucun fait » ne vaut que pour les deux plus petits.

**Reste hypothétique.** Tout ce qui concerne l'utilité d'un registre des pertes.

**État de vérification.** Audit reproductible par les commandes de `preliminary_studies.md`, §2.

## 2026-12-18 — Phase 1 : premier passage de la revue de littérature

**Fait.** Deux axes de recherche, 76 entrées, 71 après dédoublonnage (`related_work_matrix.csv`). Existence de quatre travaux vérifiée directement sur arXiv : Context Bookmarking, ARC, « Will My Assistant Remember My Allergy? », TRACE-Memory.

**Observé.** Des systèmes qui laissent un pointeur vers le contenu évincé sont déjà publiés (2026). La perte silencieuse de faits par compression est déjà mesurée. Le nom « TRACE » est porté par au moins six projets, dont TRACE-Memory.

**Déduit.** L'architecture n'est pas une contribution. Reste une étude contrôlée de l'effet du registre sur la décision et la calibration, à stockage et budget égaux, sur de petits modèles.

**Reste hypothétique.** Que cette question soit réellement ouverte : seuls les résumés ont été lus.

**État de vérification.** Références non vérifiées dans le texte complet. `references.bib` à contrôler entrée par entrée.

## 2026-12-18 — MVT-0 et lecture complète des travaux proches

**Fait.** Générateur pilote en Python (`benchmark/generator.py`) avec trois corrections issues de l'audit : la contrainte de budget est remplacée par le jour du dîner (plus d'indice par le prix), la lettre de la bonne réponse est équilibrée, une formulation implicite sans mot-clé est ajoutée. Références : BM25, recherche dense (embeddinggemma local), extraction par règles. 7 tests hors ligne. MVT-0 exécuté sur 300 conversations. Neuf articles lus en entier.

**Observé.** Sans registre, mémoire structurée + recherche dense par catégorie retrouvent 96 % [95–98] des faits évincés à 512 tokens. Avec la question elliptique comme requête, seulement 18 à 24 %.

**Déduit.** L'argument « la recherche rate un fait qui existe » ne tient pas sur ce banc d'essai. Le critère fixé d'avance était mal posé (il visait la question brute, pas la requête par catégorie) ; les deux lectures sont rapportées.

**Reste hypothétique.** L'effet du registre sur la décision (MVT-1). La tenue des 96 % sur de longues archives.

**Écart au protocole.** Le critère de réfutation de MVT-0 a été réinterprété après coup ; c'est noté dans `results_mvt0.md` et dans `DECISIONS.md`.
