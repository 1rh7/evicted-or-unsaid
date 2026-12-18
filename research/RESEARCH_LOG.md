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

## 2026-12-18 — MVT-0b et MVT-1 (pilote)

**Fait.** MVT-0b sur des conversations de 40, 100 et 200 tours. Protocole MVT-1 commité avant exécution (`bea81bd`). 9 900 mesures sur gemma4:e2b, qwen3:1.7b, gemma4:e4b. Analyse écrite avant de voir les résultats complets, rendue tolérante à une exécution en cours après un premier plantage.

**Observé.** Critère principal (question à options) : S2 contre S1 = 0 % contre 0 % (e2b), 12 % contre 3 % (qwen, mais 11 % avec un registre hors sujet), 4 % contre 1 % (e4b). Question directe : +13 points pour e4b avec lecture du contenu ; e2b cherche un fait supprimé dans 100 % des cas avec registre.

**Déduit.** Le registre ne change pas la décision d'un petit modèle face à des options. Quand il est lu, il peut pousser à utiliser un fait supprimé. La décision gagnerait à être prise hors du modèle.

**Reste hypothétique.** Généralisation à d'autres formulations, tâches et modèles.

**Écarts au protocole.** Aucun sur les critères. L'analyse intermédiaire a été consultée avant la fin du troisième modèle (pilote exploratoire, signalé). Deux appels en erreur comptés comme incorrects, comme prévu.

## 2026-12-18 — Corrections publiques et MVT-2

**Fait.** Corrections publiées sur knows-it-forgot (confiance non renormalisée, limites, travaux proches, note datée), context-budget (indice du prix chiffré) et le profil. Tâche corrigée (jours d'ouverture formulés positivement), vérifiée sur 30 graines de développement. Protocole MVT-2 commité avant exécution (`b795cd0`). 18 000 mesures sur trois modèles.

**Observé.** Critère principal : RÈGLE 70–85 %, MR 10–31 %, écart de +54 à +67 points. Engagements sur une mauvaise option : 1–16 % pour la règle, 27–83 % pour les modèles. La formulation B réduit fortement la recherche d'un fait supprimé.

**Déduit.** La décision gagne à être prise par le système. Une partie du résultat est construite (la règle applique la définition de la meilleure action) ; les points non construits sont listés dans `results_mvt2.md`.

**Reste hypothétique.** La tenue du résultat quand les faits nécessaires ne sont pas connus d'avance, sur d'autres tâches et sur des modèles plus gros.

## 2026-12-18 — MVT-3

**Fait.** Variantes de question où les faits nécessaires changent (N3, N2+, N2−, N1+). Système hybride : perception par le modèle (oui/non), décision par le code. Trois formulations de la question de perception essayées sur graines de développement ; seuils réglés sur 40 conversations de développement et figés (`results/mvt3_thresholds.json`). Protocole commité avant exécution (`c2ae615`). 32 400 mesures, aucune erreur.

**Observé.** Hybride − MR : +35 (gemma4:e2b), +18 (gemma4:e4b), +16 (qwen3:1.7b). Quatrième critère défavorable atteint : l'hybride pose plus de questions inutiles que MR. Règle à mots-clés : 0 % quand le fait manquant n'est pas nécessaire. Perception de qwen3:1.7b proche du hasard.

**Déduit.** Séparer comprendre et décider aide les petits modèles sur cette tâche, avec un coût mesuré. L'avantage diminue avec la taille du modèle.

**Reste hypothétique.** Tout ce qui dépasse cette tâche synthétique et ces trois modèles.

**Écarts au protocole.** Aucun. L'analyse a été lancée une fois sur 10 conversations pendant l'exécution pour vérifier le script (signalé).
