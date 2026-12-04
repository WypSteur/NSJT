# P3.5 intégré — option B adoptée, candidat finalisé

2026-11-27. **L'utilisateur a autorisé l'adoption expérimentale de B et la préparation. Aucun staging ni lancement n'est autorisé ou effectué.** Le fichier `configs/p35_option_b_approval_20261126.json` consigne ce périmètre sans le confondre avec une autorisation native.

## Paquet concret

`D:\NotSoJapanToge_Geodata\p35i\release01\not_so_japan_toge.zip`

- SHA-256 : `978115181dff3dc3ce8587fab612113d4641341f30e19b1028a6dc1c8e1b9660`.
- Taille : **584 031 538 octets**, environ 557 MiB ; 2043 membres.
- Un seul niveau : `not_so_japan_toge`, chargé nativement par le chemin logique `/levels/not_so_japan_toge/main.level.json`.
- Le format par dossiers accepté contient `main/items.level.json` et ses groupes ; il ne faut pas inventer un fichier littéral main.level.json pour satisfaire un test.

`tools/p35i_build.py` compose directement le ZIP accepté P3.1S et l'overlay P35 intégré03. Il n'extrait pas une autre bibliothèque complète. Le nouveau ZIP contient les deux régions entières, la seule liaison P33 `haruna_akagi_3_7500_3301`, landscape03 et les deux plans finis. Les anciens fichiers de viaduc générés et leur groupe sont exclus du nouveau paquet ; le ZIP accepté P3.1S reste intact. Les deux routes rejetées de 5 km ne sont pas activées.

Les quatre spawns d'origine restent à leurs positions transformées ; le sélecteur utilise maintenant Akina Parking comme défaut du test, à environ 300 m du départ de la liaison. Titre exact : **Not so Japan Toge - P3.5 Integrated Rural Test**. La description obsolète de régions déconnectées a été corrigée dans les seules métadonnées du nouveau paquet.

## Préservation et disposition

| Élément | Vérification statique |
|---|---|
| 1355 DAE originaux canoniques | Tous conservés octet pour octet, sans reconversion |
| Bibliothèque acceptée | 1962 payloads canoniques et 1969 identités du registre comparés indépendamment, inchangés |
| Registre final | 1985 entrées : append-only, y compris six ressources diagnostiques propres au projet |
| Scène source | 2448 enregistrements comptabilisés ; omissions et politiques globales conservées |
| Forêt | 69 337 placements, 35 types, positions/matrices transformées depuis les originaux ; échelle/ctxid/métadonnées préservées |
| Deux TerrainBlock plats | Ressources .ter, TerrainMaterial et provenance intactes ; seuls leurs consommateurs actifs sont remplacés dans cette variante par les deux plans finis approuvés |
| Géométrie des plans | Dimensions/bases/altitudes relatives et orientations mathématiques identiques à la référence bornée P35 ; aucune normalisation des petites déviations de matrice |
| Source montagnes/routes/banking/collisions | Payloads et champs inchangés ; translation XYZ+yaw rigide uniquement, échelle de stage 1 |
| Raccordements P33 | Deck et terrain latéral réutilisés octet pour octet, aucune nouvelle recherche XY ni déformation des stages |
| Propriété du monde | Un niveau, un Forest manager, un contrôleur, quatre spawns ; pas de CK concurrent, pas de transition régionale |

Les dispositions révisées sont dans `release01/source_disposition.json`, avec le SHA de l'accord B et les records natifs originaux des deux terrains. `registry.json`, `forest_manifest.json`, `diagnostic_assets.json` et `manifest.json` restent à côté du paquet. Les ZIP originaux sont des entrées de construction, jamais des dépendances actives du runtime.

Neuf objets diagnostiques clairement séparés accompagnent le test : huit marqueurs de coin non collidables et un petit contrôle positif collidable aux coordonnées `[10000,-10000,100]`, éloigné des routes. Aucune surface de substitution sous la route. Les deux plans sont séparés du terrain/corridor P33 d'au moins 71,195 m verticalement. Leur hauteur n'est pas ajustée pour masquer un défaut routier.

## Vérifications exécutées

```powershell
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B -m unittest discover -s tests -p 'test_p35*.py' -v
```

**56 tests passent, zéro skip** ; durée unittest observée 92,780 s. Le test de déterminisme recompose le **ZIP entier en mémoire** avec le même writer et compare le SHA final, pas seulement les fichiers décompressés. Pas de seconde archive de 557 MiB créée sur disque. Sortie : `D:\NotSoJapanToge_Geodata\p35i\verification01\tests.txt`.

La QA indépendante supplémentaire passe les 21 tests nouveaux et 12 contre-exemples du protocole. Elle compare directement les ZIP sources, scènes/matrices/AI, tous les placements forestiers, payloads, registre et paquet final. Preuves : `p35i/qa02/package_review_v2.json`, `protocol_review02.json`, puis `p35i/qa01/runtime_review.json` liant exactement code, paquet, manifeste et contrat.

Les défauts réellement corrigés avant lancement comprennent : exigence erronée d'un fichier main.level.json au lieu du format par dossiers, parseur sans l'espace injecté par le logger natif, possibilité d'accepter la mauvaise convention de matrice, propagation insuffisante d'un diagnostic raté, absence de bornes FOV et contrôle de stock car trop tardif. Les constats antérieurs restent archivés. Le code P34 consommé n'a pas été modifié.

## Référence protégée et état du plan

La préparation en lecture seule a créé `D:\NotSoJapanToge_RuntimeEvidence\p35i_runtime01\plan.local.json`, **sans créer le profil de jeu**. Les deux autorisations sont false et budgets à zéro. Le préflight Bootstrap en lecture seule passe, autorisé=false.

Une nouvelle référence protégée contient 66 fichiers. Comparée à la référence P34, elle constate **13 fichiers changés, trois ajoutés, zéro supprimé** ; les ajouts sont trois fichiers vbench_AE86. Origine et date précise de cette dérive ne sont pas attribuées au jeu, à l'utilisateur ou à Codex. Aucun fichier n'a été restauré/écrasé. Le détail historique est conservé dans `historical_protected_comparison.local.json`. Les futurs contrôles comparent à cette nouvelle référence examinée, pas à une prétendue immutabilité depuis P34.

Les 15 pins sources/acceptés et 17 fichiers de la session native P34 sont vérifiés par le nouveau périmètre. Les 4415 chemins historiques démantérialisés demeurent dans les anciens registres ; aucune liste n'est raccourcie et aucun arbre de plusieurs Go n'est restauré.

Espace observé à la préparation : C: 7 575 359 488 octets (~7,06 GiB), D: 62 817 251 328 octets (~58,50 GiB). Les réserves déclarées passent ; elles seront recalculées avant copie et démarrage. Les mesures ne sont pas des exigences officielles de BeamNG.

## Prochaine validation

Le candidat est prêt pour **proposition** native, pas encore validé en jeu. Le périmètre concret est dans `P3_5_INTEGRATED_RUNTIME_PROPOSAL.md` : bootstrap neuf puis une session intégrée conditionnelle, arrêt immédiat sur échec, sans retry. Les vérifications des deux plans sont regroupées avec la traversée et l'observation des stages/paysages, sans déplacement diagnostique du véhicule.

Le shader terrain, son contact des roues, l'équivalence des API TerrainBlock, l'énumération native complète de la forêt et la vallée complète restent non acceptés. Le terrain présent le long de la nouvelle route est le composant landscape03, pas une vallée finale. Ne pas transformer une collecte complète ou une traversée réussie en équivalence physique numérique.
