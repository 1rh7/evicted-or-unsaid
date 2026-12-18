# Budget de calcul

Matériel détecté le 2026-12-18 (et non supposé) :

| Élément | Valeur |
|---|---|
| Carte graphique | NVIDIA GeForce RTX 2070 SUPER, 8 Go de VRAM (pas une RTX 2080) |
| Processeur | Intel Core i7-9700K |
| Mémoire vive | 16 Go |
| Système | Windows 11 Famille |
| Disque E: | 108 Go libres sur 932 Go |
| Outils | Python 3.13.7, Node 22.14, Ollama 0.40.18 ; `uv` n'est pas installé |

Débits mesurés pendant les études préliminaires (prompt d'environ 900 tokens) :

| Modèle | Appel d'un seul token | Réponse rédigée (~200 tokens) |
|---|---|---|
| gemma4:e2b | ~0,14 s | ~4 s |
| qwen3:1.7b | ~0,4 s | ~3,5 s |
| gemma4:e4b | ~1 s | non mesuré séparément |
| qwen3:8b | ~14 s | trop lent |
| gemma4:12b | plus lent encore | trop lent |

Conséquences : le pilote se limite aux trois petits modèles. Une grille de 1 000 conversations × 4 états × 2 systèmes × 3 modèles en appel d'un token représente environ 24 000 appels, soit 2 à 7 heures selon le modèle. Les modèles de 7–8 milliards et plus demandent un autre matériel. Aucun achat, location de GPU ou appel payant n'est engagé sans accord explicite de l'auteur.

Contrainte connue : Ollama a planté sur cette machine quand deux modèles différents étaient chargés en même temps. Une seule expérience à la fois.
