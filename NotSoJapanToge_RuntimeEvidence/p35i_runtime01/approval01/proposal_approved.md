# P3.5 intégré — demande native concrète

2026-11-27. **Préparé ; NON AUTORISÉ.** L'accord B autorise le candidat expérimental, pas sa copie dans un profil ni son lancement. Aucun des deux démarrages ci-dessous n'a été effectué. Les deux budgets actuels sont zéro.

## Périmètre exact à approuver

Deux démarrages conditionnels opérés par l'utilisateur dans **PowerShell Windows natif non élevé, hors Codex** :

1. Créer le profil neuf `D:\NotSoJapanToge_Runtime\rural_integrated01` et démarrer une seule fois au menu vide. Quitter normalement. Aucune carte/mod n'est ajouté.
2. **Uniquement après revue du Bootstrap** : isolation effective `rural_integrated01/current`, sortie 0, build 312033 / D3D12, Steam/Cloud inactifs, mods vides et intégrité. Copier le seul ZIP généré ci-dessous, le logger et son contrat, puis une seule session complète dans `not_so_japan_toge`.

Pas de passage automatique entre ces étapes. Toute erreur/invisibilité/absence de support/décalage de base native/échec de collecte impose l'arrêt et la conservation des preuves, sans réessai ni réparation.

| Élément épinglé | SHA-256 |
|---|---|
| `D:\NotSoJapanToge_Geodata\p35i\release01\not_so_japan_toge.zip` | `978115181dff3dc3ce8587fab612113d4641341f30e19b1028a6dc1c8e1b9660` |
| `tools/nsjtP35Integrated.lua` | `644cfdaa035ceb5a81e53589f760d5a3448035461d4d40b44d94c898445e66dd` |
| `D:\NotSoJapanToge_Geodata\p35i\release01\runtime_contract.json` | `46ed9ce3f32a1ddf54e68e196cfcfc472677f4f504c65fab559e0c6d8d2dd65b` |
| Exécutable `D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe`, 0.40.6.0.312033 | `e3d05c05332676aa0b90c869b61002e9ab0aaee020a93611715ae7871a4c929a` |

CWD : `D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64`. Renderer par défaut, attendu D3D12. Arguments inchangés :

```text
-userpath D:\NotSoJapanToge_Runtime\rural_integrated01 -nosteam -notelemetry -nosubmitcrashreport -nocmdlistener
```

Le ZIP est copié sans écrasement vers `current/mods/not_so_japan_toge.zip`. Les deux petits fichiers vont vers `current/lua/ge/extensions/nsjtP35Integrated.lua` et `nsjtP35Integrated.contract.json`. Aucune archive originale n'est montée. Aucun ancien profil ou session n'est réutilisé.

## Session intégrée utile

Choisir **Not so Japan Toge - P3.5 Integrated Rural Test**, spawn original **Akina Parking** (libellé long Shibukawa…Parking Lot), puis la voiture stock **Cherrier Ardente S410Q Frisson (DCT)**. Ne pas changer de véhicule après `start()`.

1. Sur place, vérifier support initial/visibilité de la route et sélectionner la voiture, puis exécuter une seule fois en console **GE Lua** :

   ```lua
   extensions.load("nsjtP35Integrated"); extensions.nsjtP35Integrated.start()
   ```

   Attendre **P35I_START_PASSED** réel. Il vérifie ressources et transforms, y compris les colonnes mathématiques du yaw, et les douze sondes. **P35I_STOP = arrêter et quitter**, pas recommencer.

2. Conduire prudemment sur la route originale vers le début de la nouvelle liaison, traverser ses 7,5 km et rejoindre la route originale d'Akagi jusqu'à **Himeyuri Parking Lot**. Support, roulage, direction, freinage et deux raccords à observer. Les onze marqueurs de progression s'enregistrent automatiquement. Aucune mission changée, F7 ou téléportation. Ne pas forcer un passage si la route manque ou si le contact est anormal.

3. Captures Ctrl+P utiles aux deux raccords et sur la liaison ; observer décors, végétation, ruptures/vides et impressions de conduite. L'absence des anciens fonds lointains peut également être regardée en carte ou F8 caméra. Aucun objet n'est masqué ou modifié pendant le test. Pas de nouvelle campagne de chocs/barrières requise : relever les contacts réellement rencontrés.

4. À l'arrivée, stationner avec frein de parking. Effectuer les quatre vues **l'une après l'autre**, en attendant **P35I_VIEW_READY** et en prenant Ctrl+P pour chacune :

   ```lua
   extensions.nsjtP35Integrated.view("akina_whole")
   extensions.nsjtP35Integrated.view("akina_edge")
   extensions.nsjtP35Integrated.view("akagi_whole")
   extensions.nsjtP35Integrated.view("akagi_edge")
   ```

   Ne pas coller ces quatre lignes ensemble. Elles changent uniquement la caméra et vérifient sa pose/FOV effectifs sur trois mises à jour stables. Les marqueurs colorés rendent les empreintes visibles. Aucun déplacement du véhicule vers ces plans éloignés.

5. Revenir et terminer :

   ```lua
   extensions.nsjtP35Integrated.resume()
   extensions.nsjtP35Integrated.finish()
   ```

   Quitter normalement **au marqueur P35I_CAPTURE_COMPLETE**, puis laisser PowerShell finir la collecte. Un simple écho de commande n'est pas le marqueur de réussite.

## Autorisations incluses et limites

Sont demandés : données ordinaires du nouveau profil/cache/logs, un contrôleur de monde propre au projet, le logger de lecture seule, sélection de la voiture stock, conduite prudente continue, commandes ci-dessus, F8/carte pour observation, captures locales Ctrl+P sans publication, relevés mémoire et seule réécriture d'horodatage INI global à contenu identique. Les huit marqueurs sans collision et le petit contrôle positif isolé sont des objets diagnostiques déclarés du paquet.

Sont exclus : ZIP source au runtime, éditeur/F11/Material Editor, modification de géométrie/matériau/LOD, F7/téléportation ou changement de mission, autre mod, source/ancienne version/profil terminé ou normal/installation/Steam/sécurité, autre stage, réparation et retry. Ne pas modifier les paramètres graphiques pour obtenir une mesure favorable.

Le résultat attendu est **borné** : chargement/rendu natifs, transforms, sondes contrôlées, passage humain continu et qualité perçue. Les sondes à distance sans target ID ne prouvent pas l'attribution du matériau ou le contact des roues sur les deux plans. Les roues sont testées sur les routes et raccords. Équivalence TerrainBlock API/shader, friction numérique, tous les placements natifs et paysage final restent des inconnues distinctes. Une vallée complète n'est pas revendiquée par le terrain latéral actuel.

## Intégrité et collecteur

Plan : `D:\NotSoJapanToge_RuntimeEvidence\p35i_runtime01\plan.local.json`. Scope SHA-256 : `b33f429e90ba67b2ea2eeaeb044cc072254187589d197a70586b95a52330b31f`. La prochaine autorisation devra être enregistrée contre ce scope avant d'armer les deux budgets.

La nouvelle référence protégée comprend **66 fichiers**. La dérive historique P34 (13 modifiés, trois ajoutés) reste conservée sans attribution ni restauration. Contrôles sources/acceptés, code exact/QA, 17 fichiers P34 gelés et C:/D: libres avant copie et lancement. Aucune réhydratation des anciennes copies nettoyées et aucune réduction des listes historiques.

Les 56 tests passent, dont vrai CLI de collecte, préfixes réels des logs natifs, échecs de sondes/caméra/matrices/captures, propagation d'échec, parse PowerShell et reconstruction du ZIP entier en mémoire identique. QA indépendante du paquet et de douze contre-exemples passée ; le record lie exactement les hashes du paquet/manifeste/contrat/code. La sortie du jeu est écrite avant les mesures mémoire optionnelles. Les sessions P34 et son collecteur consommé restent inchangés.

## Commandes futures — seulement après l'accord et sa consignation

```powershell
& 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter\tools\p35i_native.ps1' -Phase Bootstrap -Approved
```

Après fermeture, revue obligatoire du coordinateur. Puis, seulement si le gate est validé :

```powershell
& 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter\tools\p35i_native.ps1' -Phase Integrated -Approved
```

`-Approved` ne crée pas l'autorisation : le script vérifie l'accord enregistré, le scope exact et le budget. Les commandes ci-dessus sont une proposition, pas une instruction de démarrer maintenant.

**Accord demandé : bootstrap neuf + une session intégrée conditionnelle dans ce périmètre exact.** Cette nouvelle demande découle de la limite explicite du dernier message utilisateur : l'accord B ne permet encore ni staging ni lancement.
