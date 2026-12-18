# 07 — La calibration

## L'idée en une phrase

Un modèle est bien calibré quand sa confiance correspond à la fréquence à laquelle il a raison : parmi toutes les réponses données avec 80 % de confiance, 80 % devraient être justes.

## Calibration et exactitude sont deux choses différentes

| Modèle | Exactitude | Confiance moyenne | Calibré ? |
|---|---:|---:|---|
| A | 90 % | 90 % | oui |
| B | 30 % | 30 % | oui : il se trompe souvent, mais il le sait |
| C | 30 % | 80 % | non : il est trop sûr de lui |

Dans « Does it know it forgot? », les trois modèles ressemblaient à C : environ 80 % de confiance pour 27 % à 39 % de bonnes réponses.

## Comment on la mesure

1. **Le diagramme de fiabilité.** On range les réponses par tranche de confiance (0–10 %, 10–20 %, …) et on trace, pour chaque tranche, la part de réponses justes. Un modèle calibré suit la diagonale.
2. **L'ECE** (erreur de calibration attendue). C'est l'écart moyen entre confiance et exactitude, tranche par tranche, pondéré par le nombre de réponses dans chaque tranche. 0 est parfait.
   - Limite : le résultat dépend du découpage en tranches.
3. **Le score de Brier.** Pour chaque question, on compare la distribution donnée par le modèle à la bonne réponse : BS = moyenne de Σ (p_k − y_k)², où y_k vaut 1 pour la bonne réponse et 0 pour les autres. Il récompense à la fois l'exactitude et la calibration. Plus il est bas, mieux c'est.
4. **La courbe risque–couverture.** On ne laisse répondre le modèle que lorsqu'il dépasse un seuil de confiance. La couverture est la part de questions auxquelles il répond, le risque est la part d'erreurs parmi ses réponses. Un bon modèle voit son risque baisser quand on réduit la couverture.

## Pourquoi c'est central pour ce projet

Un système qui manque d'information a trois sorties honnêtes : chercher, demander, s'abstenir. Il ne peut choisir correctement que si sa confiance veut dire quelque chose. Si le modèle est aussi sûr de lui avec et sans le fait nécessaire, sa confiance ne peut pas servir de signal d'alarme : il faut un signal extérieur. C'est l'hypothèse que ce projet teste avec le registre des pertes.

## Pièges à connaître

- **Calibré en moyenne ne veut pas dire calibré partout.** Un modèle peut l'être sur les questions faciles et pas du tout sur celles où un fait manque.
- **La confiance dépend du format.** Forcer une lettre, laisser raisonner ou proposer une option « je ne sais pas » donnent trois mesures différentes.
- **Un taux d'abstention élevé n'est pas une preuve de prudence.** Un des modèles choisissait « je ne peux pas savoir » dans 85 % des cas où il avait tout ce qu'il fallait. Ce qui compte est l'écart entre les cas où il manque quelque chose et ceux où rien ne manque.

## Questions de soutenance

1. Donnez un exemple de modèle très exact mais mal calibré, et l'inverse.
2. Pourquoi l'ECE peut-elle changer si on change le nombre de tranches ?
3. Que montre une courbe risque–couverture plate ?
4. Pourquoi comparer le taux d'abstention entre « contexte complet » et « contexte incomplet », plutôt que le regarder seul ?
5. Si un registre des pertes améliore la décision sans changer la confiance du modèle, a-t-on amélioré la calibration ?
