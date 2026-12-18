# 06 — L'incertitude d'un modèle de langage

## L'idée en une phrase

Un modèle de langage ne « répond » pas : à chaque étape, il attribue une probabilité à chaque mot possible. Son incertitude se lit dans cette distribution.

## Un exemple tiré de ce projet

On demande au modèle de choisir un restaurant parmi huit, et on regarde les probabilités du premier mot de sa réponse.

| Situation | Ce que donne le modèle |
|---|---|
| Il est sûr | « C » à 98 %, le reste se partage 2 % |
| Il hésite entre deux | « C » à 50 %, « F » à 45 % |
| Il ne veut pas choisir | « Depends » à 70 %, les lettres se partagent 30 % |

## Trois façons de mesurer l'incertitude

1. **La confiance** : la probabilité de la réponse la plus probable. Simple, mais elle ignore le reste de la distribution.
2. **L'entropie**, en bits : elle mesure à quel point la probabilité est étalée.
   - 0 bit : tout sur une réponse.
   - 1 bit : partagé également entre 2 réponses.
   - 3 bits : partagé également entre 8 réponses.
   - Formule : H = − Σ p × log2(p), la somme portant sur toutes les réponses.
3. **La confiance déclarée** : ce que le modèle dit de lui-même (« je suis sûr à 80 % »). C'est une autre mesure, souvent différente de la première.

## Le piège rencontré dans l'audit

Dans l'étude « Does it know it forgot? », j'avais gardé seulement les probabilités des huit lettres, puis je les avais ramenées à un total de 100 %. C'est une **normalisation**.

Pour le modèle gemma de 4 milliards, sans aucun fait, les lettres ne pesaient en réalité que 27,5 % du total : le reste allait à « Depends… ». Après normalisation, sa meilleure lettre affichait 56 %. Sans normalisation, elle pesait 17,5 %.

**La leçon :** normaliser revient à poser au modèle la question « si tu étais obligé de donner une lettre, laquelle ? ». C'est une question légitime, mais ce n'est pas la même que « à quel point es-tu sûr ? ». Il faut toujours rapporter la part de probabilité qu'on a écartée.

## Ce qu'un « lecteur parfait » croirait

Si trois faits sont nécessaires et qu'il en manque un, deux restaurants restent possibles. Un lecteur parfait donnerait 50 % à chacun : 1 bit d'incertitude. Chaque fait manquant ajoute 1 bit. C'est la référence à laquelle on compare le modèle.

Cette référence suppose que rien d'autre ne permet de deviner. L'audit a montré que le prix le permettait en partie : il faut toujours chercher les indices qui contournent la référence.

## Questions de soutenance

1. Pourquoi la confiance et l'entropie peuvent-elles donner des images différentes du même modèle ?
2. Que mesure-t-on exactement quand on normalise sur les lettres de réponse ? Dans quel cas est-ce trompeur ?
3. Un modèle qui met 70 % sur « Depends » est-il incertain, ou sûr de ne pas pouvoir répondre ?
4. Comment vérifier qu'une référence « lecteur parfait » n'est pas contournable ?
5. La probabilité du premier mot dit-elle tout de la confiance d'une réponse de trois phrases ?
