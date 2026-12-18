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
