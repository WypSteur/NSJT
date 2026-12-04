# P3.5R2 — Proposition de traversée intégrée

2026-11-29. **Préparation uniquement : aucune copie dans un profil et aucun lancement autorisés.** Tous les anciens budgets restent consommés. Nouvelle autorisation requise par P3.5R2 §11.

## Contexte et contenu exacts

Profil neuf : `D:\NotSoJapanToge_Runtime\rural_r2_01`, userpath effectif attendu `D:\NotSoJapanToge_Runtime\rural_r2_01\current`.

Preuves neuves : `D:\NotSoJapanToge_RuntimeEvidence\p35r2_runtime01`. Le plan conserve deux autorisations `false`, deux budgets `0`, aucune approbation et aucune revue Bootstrap acquise avant décision explicite.

Exécutable : `D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe`, version `0.40.6.0.312033`, SHA-256 `e3d05c05332676aa0b90c869b61002e9ab0aaee020a93611715ae7871a4c929a`. CWD : son dossier `Bin64`. PowerShell Windows natif non élevé, opéré par l'utilisateur hors Codex. Renderer par défaut ; D3D12 à confirmer au Bootstrap.

Arguments exacts, sans ajout :

```text
-userpath D:\NotSoJapanToge_Runtime\rural_r2_01 -nosteam -notelemetry -nosubmitcrashreport -nocmdlistener
```

Seuls trois fichiers seront copiés après revue Bootstrap, sans écrasement :

| Fichier | SHA-256 | Destination dans `current` |
| --- | --- | --- |
| `D:\NotSoJapanToge_Geodata\p35r\integrated01\not_so_japan_toge.zip` (584 032 285 octets) | `73e756d2a44d77745a150cc94b70bf42230dce06f4d5555413a33e6cdb7f3b0d` | `mods/not_so_japan_toge.zip` |
| `tools/nsjtP35R2Integrated.lua` | `58d8cbefcad076a38262c1ee249c0d22aa526a051cd552cd62cf18cef06f82ac` | `lua/ge/extensions/nsjtP35R2Integrated.lua` |
| `D:\NotSoJapanToge_Geodata\p35r2\protocol01\contract.json` | `6431060389ce8ba49dbda87fb8d88070c3c8df8b408711e934319a6e1a5fc14f` | `lua/ge/extensions/nsjtP35R2Integrated.contract.json` |

Le reçu hors jeu `evidence_receipt.json`, SHA-256 `a00805c49a0f3285ef28bc7b98dcdc65d43815226a4500f4eef9b6a4f6ab5d41`, lie le contrat aux anciennes preuves natives. Il n'est pas un mod supplémentaire.

Le ZIP est strictement inchangé. Il contient les deux stages complets, 69 337 placements forestiers, 35 types, les deux représentations planes Option B approuvées et la liaison rurale de 7,5 km avec son paysage existant. Aucun ZIP source, nouvelle géométrie ou nouvelle conversion. Un seul niveau `not_so_japan_toge`. P3.1S reste la référence fonctionnelle conservée.

## Deux démarrages conditionnels au maximum

1. **Bootstrap :** créer ce profil neuf, ouvrir uniquement le menu vide, quitter normalement. Attendre ma revue de la sortie 0, du userpath effectif, de la version/D3D12, de Steam Cloud inactif, des mods vides, de l'espace C:/D: et de l'intégrité des sources, fichiers protégés, outils et preuves historiques.
2. **Integrated :** seulement après cette revue, copier les trois fichiers épinglés, lancer une fois et sélectionner **Not so Japan Toge - P3.5R Corrected Integrated Rural Test**, départ **Akina Parking**. Choisir la voiture stock **Cherrier Ardente S410Q Frisson (DCT)**, configuration `vehicles/vivace/ardente_S_410Q_DCT.pc`, avant le précontrôle.

Ni passage automatique, ni retry. Le coordinateur ne lance pas le jeu. Un arrêt ou une collecte incomplète consomme la tentative et conserve ses preuves.

## Précontrôle et traversée

À l'arrêt au départ, console **GE Lua**, une seule fois :

```lua
extensions.load('nsjtP35R2Integrated'); extensions.nsjtP35R2Integrated.start()
```

Attendre **`P35R2_START_PASSED`** avant de conduire. Les trois groupes `source_world`, `finite_geometry`, `physics_pattern` doivent passer séparément. Les quatre différences physiques Z=0 connues sont conservées et classées individuellement ; tout changement non reconnu provoque **`P35R2_STOP`**. Ce précontrôle ne prouve pas le contact des roues.

Vérifier visuellement la route et les arbres au Parking, le soutien à l'arrêt, la direction et le freinage doux. Puis conduire sans interruption : **Akina Parking → raccord Akina → liaison rurale → raccord Akagi → Himeyuri Parking**. Onze points de passage ordonnés, avec marqueurs `P35R2_PROGRESS`, sont requis. Suivre la route ; aucun F7, téléport, reset, changement de mission ou remplacement de véhicule après `start()`.

Signaler les impacts inattendus, défauts de soutien, torsions/raccords, arbres dans la route, trous, paysages manquants/vides et premières impressions de conduite. Arrêter sur un défaut inexpliqué. Des captures Ctrl+P locales des raccords, de la vallée et des approches sont utiles si elles peuvent être prises sans risque. Aucun test de grip limite ou conduite agressive demandé.

## Quatre vues après l'arrivée seulement

Après le onzième point de passage, arrêter la voiture sur la route à Himeyuri Parking. Exécuter **une commande à la fois, dans cet ordre** :

```lua
extensions.nsjtP35R2Integrated.view('akagi_whole')
```

Attendre **`P35R2_VIEW_READY`** pour cet identifiant, fermer la console, appuyer **une fois sur Ctrl+P**, puis attendre **`P35R2_IMAGE_RECORDED`** (rouvrir la console pour le lire). Ne pas bouger la caméra pendant l'association. Ensuite seulement :

```lua
extensions.nsjtP35R2Integrated.view('akagi_edge')
```

Même séquence VIEW_READY → console fermée → Ctrl+P → IMAGE_RECORDED, puis :

```lua
extensions.nsjtP35R2Integrated.view('akina_whole')
```

Même séquence, puis :

```lua
extensions.nsjtP35R2Integrated.view('akina_edge')
```

Après la quatrième association confirmée :

```lua
extensions.nsjtP35R2Integrated.resume()
extensions.nsjtP35R2Integrated.finish()
```

`resume()` remet la caméra de conduite, sans déplacer la voiture. Si le retour paraît incorrect, le signaler. Quitter normalement **seulement au marqueur `P35R2_CAPTURE_COMPLETE`**, ou immédiatement sur **`P35R2_STOP`**/défaut. Un simple écho de commande n'est pas un marqueur de réussite. Garder PowerShell ouvert jusqu'à la fin de collecte.

Les vues emploient trois lectures stables différées et des contrôles de position/direction/plage de FOV, puis un nouveau job natif full/color terminé avec un fichier réellement sauvegardé. Elles ne prouvent ni contact/friction sur les plans distants, ni roll de caméra inchangé, ni retour différé de son propriétaire actif. Le compte rendu humain reste indispensable.

## Effets autorisés et limites

Données ordinaires du **nouveau** profil, caches/settings/logs, contrôleur du monde inchangé, nouveau helper d'observation, quatre déplacements de caméra bornés, commande de retour caméra, captures locales non publiées et échantillons mémoire du processus. Seule exception globale : horodatage de l'INI de version à contenu identique. Référence protégée courante revue, historique des dérives conservé sans restauration/attribution. Contrôles d'espace C:/D: avant staging et lancement.

Aucune modification des archives, assets canoniques, route/paysage/forêt, profils terminés ou normal, installation, Steam, sécurité, renderer ou paramètres graphiques. Aucun éditeur, mod additionnel, nouveau stage, détour sur les plans pour revendiquer du contact, diagnostic isolé supplémentaire ou transition de mission. Arrêt sur import/matériau/transformation/rendu/contact/intégrité inexpliqué, sortie anormale ou collecte incomplète.

Le collecteur garde distincts : preuves automatisées, préservation des transformations, géométrie finie, motif physique observé, apparence des plans, contact/friction des plans, traversée humaine et continuité paysagère. Une traversée réussie ne serait pas une équivalence physique numérique complète. Les durées/working set/private bytes seront rapportés si disponibles ; FPS/VRAM restent inconnus sans mesure fiable.

## Commandes futures — après accord enregistré uniquement

```powershell
& 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter\tools\p35r2_native.ps1' -Phase Bootstrap -Approved
```

Après ma revue explicite du Bootstrap uniquement :

```powershell
& 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter\tools\p35r2_native.ps1' -Phase Integrated -Approved
```

Ces commandes sont bloquées tant que l'accord exact et les budgets ne sont pas enregistrés. Résultats hors jeu, hashes des outils et état des contrôles : `P3_5R2_VERIFICATION.md`.

## État de préparation vérifié

33 tests, 102 contrôles indépendants du collecteur et 31 contrôles de branches runtime passent ; revue indépendante des interfaces caméra/capture passée dans ses limites explicites. Le wrapper réel en `-ValidateOnly` passe sans staging/lancement. La référence courante de 67 fichiers protégés ne montre aucune dérive depuis la session de rayons terminée. Les 15 sources/références acceptées et les preuves historiques épinglées sont inchangées. Réserves C:/D: passées ; espace mesuré lors de la préparation : 6,67 / 55,42 GiB libres. Profil et deux sessions absents, deux autorisations `false` et budgets `0`.

Scope préparé SHA-256 : `d198db81f9ff439429ec834924389267c16ab7b7543ca18e90fe5129ef47eee2`. Reçu QA final : `fb065d435e55ce17fed6236410f4343f98f74ea7b6b9acedca8fc324c4619ab4`. Rien ici ne consomme ni n'accorde un nouveau démarrage.
