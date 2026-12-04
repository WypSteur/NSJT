# P3.4 — Proposition native ciblée : terrains tournés et transformations omises

2026-11-25. **Préparé, non lancé.** L'accord général de l'utilisateur a permis de préparer ce périmètre concret. Le plan conserve deux autorisations à false et deux budgets à0 jusqu'à l'accord sur les actions ci-dessous. Cette proposition applique la frontière explicite de P3.3 §17 ; elle ne réutilise aucune session antérieure.

## Question précise

Observer si les TerrainBlocks canoniques déjà acceptés suivent les placements XYZ/yaw de la proposition rurale7,5km, côté rendu, limites, échantillonnage et collision statique. Lire aussi les transformations réellement choisies par le moteur lorsque les champs source sont absents pour TSStatic, SFXEmitter et SFXSpace. Ne pas refaire les essais de conduite des stages.

Le niveau temporaire utilise le même identifiant `not_so_japan_toge`, avec seulement quatre terrains, cinq témoins et un environnement issu du template installé. Deux terrains de référence gardent yaw0 et reçoivent un décalage de laboratoire de12km vers le nord ; deux utilisent les placements P3.3 exacts. Aucun stage complet, forêt, route ou connecteur n'est chargé. Cette scène diagnostique n'est pas un deuxième monde de production.

Les16 points comprennent des zones intérieures, extérieures et des bandes appartenant uniquement au terrain tourné ou uniquement à son équivalent non tourné. La plus petite marge de discrimination dépasse6m ; les terrains sont séparés de plus de3,9km. Les originaux256×256 sont plats et à couche unique : **l'orientation du relief et des couches/textures ne peut pas être déclarée prouvée à partir de ces seules données**. Les résultats et limites seront séparés par sous-système.

## Contenu et identités épinglées

| Élément | Valeur |
|---|---|
| Paquet | `D:\NotSoJapanToge_Geodata\p34\fixture03\nsjt_p34_terrain.zip` |
| Taille | 119636 octets |
| SHA-256 paquet | `a21106817e6729684eff288b0fb211553fd8b3c8dce8d53731ba1756284d5bfa` |
| Logger manuel | `tools/nsjtP34Terrain.lua` |
| SHA-256 logger | `ae886faae979b6e87a498365d64db01c8df8528d228233362f51b92acf4a221b` |
| Exécutable | `D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe` |
| Version | `0.40.6.0.312033` |
| SHA-256 exécutable | `e3d05c05332676aa0b90c869b61002e9ab0aaee020a93611715ae7871a4c929a` |
| CWD | `D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64` |
| Nouveau profil | `D:\NotSoJapanToge_Runtime\terrain_transform01` |
| Userpath attendu | `D:\NotSoJapanToge_Runtime\terrain_transform01\current` |
| Plan/preuves | `D:\NotSoJapanToge_RuntimeEvidence\p34_terrain02` |

Les ressources acceptées sont copiées octet pour octet dans ce petit paquet. L'Akina utilise le terrain canonique d'origine ; l'Akagi utilise son dérivé canonique déjà accepté, dont le nom de matériau a été isolé. Il n'y a donc pas deux définitions concurrentes ASPHALT. Les archives originales ne seront pas montées. Les témoins audio conservent les omissions de transformation, avec suppression explicite des références audio et lecture désactivée pour ce test seulement. Aucun contrôleur source n'est exécuté.

## Deux départs conditionnels, opérés par l'utilisateur

1. **Bootstrap :** après accord enregistré, créer uniquement le nouveau profil, lancer une fois au menu vide avec le même exécutable/CWD, puis quitter normalement. Revue obligatoire : sortie0, userpath effectif exact, D3D12, Steam/Cloud inactifs, mods vides, intégrité. Aucune transition automatique.
2. **Diagnostic :** seulement après cette revue, copier uniquement le paquet épinglé dans `current/mods` et le logger dans `current/lua/ge/extensions`. Lancer une fois, sélectionner **P3.4 Terrain + defaults diagnostic**, exécuter l'unique capture GE Lua, prendre les vues utiles, quitter normalement. Arrêt sur crash, chargement invalide, isolation erronée ou autre échec ; aucun retry.

Flags inchangés, renderer par défaut :

```text
-userpath D:\NotSoJapanToge_Runtime\terrain_transform01 -nosteam -notelemetry -nosubmitcrashreport -nocmdlistener
```

Commandes **à exécuter seulement après accord et activation du premier budget**, dans PowerShell natif non élevé hors Codex :

```powershell
& 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter\tools\p34_native.ps1' -Phase Bootstrap -Approved
# Diagnostic seulement après la revue du Bootstrap par le coordinateur :
& 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter\tools\p34_native.ps1' -Phase Diagnostic -Approved
```

La capture mesure uniquement les getters et rayons supportés, par nom de TerrainBlock. Le helper global de terrain, qui sélectionne le premier bloc, n'est pas utilisé comme vérité spatiale :

```lua
extensions.load("nsjtP34Terrain"); extensions.nsjtP34Terrain.capture()
```

**`P34_CAPTURE_COMPLETE` signifie que les mesures sont collectées, pas que le moteur est accepté.** Après ce marqueur et les vues pratiques ci-dessous, quitter normalement. Garder la fenêtre PowerShell ouverte jusqu'à la fin de la collecte. Un protocole incomplet sera distingué d'un crash.

Quatre commandes facultatives, chacune positionnant uniquement la caméra au-dessus d'un point de bord épinglé ; Ctrl+P local après la vue si utile :

```lua
extensions.nsjtP34Terrain.view("p34_akina_reference")
extensions.nsjtP34Terrain.view("p34_akina_yaw")
extensions.nsjtP34Terrain.view("p34_akagi_reference")
extensions.nsjtP34Terrain.view("p34_akagi_yaw")
```

Ces commandes sont des **modifications de caméra explicites**, pas des getters. Elles n'affectent pas le véhicule ou les objets et ne constituent pas un système de transition de production. Les méthodes sont justifiées par les fichiers installés, voir `P3_4_NATIVE_METHODS.md` et `reports/p34_methods01/CAMERA_VIEW.md`. Aucune caméra n'est déplacée automatiquement à l'ouverture du logger.

## Protection et capacité

- Seules les nouvelles données de profil/cache/settings/logs/captures et les preuves locales sont autorisées, avec la réécriture d'horodatage INI global à contenu identique déjà observée.
- Nouvelle référence protégée de63 fichiers : INI global, startup.ini et fichiers surveillés du profil normal. Comparaison historique conservée séparément :16 contenus changés et17 ajouts depuis P3.1S, sans restauration ni attribution. Il ne s'agit pas d'une surveillance complète du système Windows.
- Quinze empreintes vérifient les13 archives originales, le paquet P3.1S et son registre. Les anciens profils ne sont jamais des cibles d'écriture.
- Capacité initialement observée : C:2503032832octets libres, D:63666028544. Réserve déclarée :2GiB sur C:, et1GiB caches+256MiB preuves+paquet sur D:. Contrôle renouvelé avant staging et lancement ; une réserve insuffisante provoque un échec bloquant. Ce sont des réserves techniques, pas des minima officiels ni une garantie d'usage.
- Aucune édition d'installation, Steam, registre, sécurité, sources, profils terminés ou paramètres graphiques. Pas de F7, éditeur, conduite, réparation, autre mod ou autre lancement.

## Vérification de la préparation

Sept tests automatisés passent, zéro skip, avec reconstruction exacte du paquet, conservation des omissions, absence de support de substitution, séparation des rayons/terrains/véhicule et refus des autorisations incomplètes, budgets consommés et capacité insuffisante. Revue indépendante : `reports/p34_qa01` ; métadonnées du plan vérifiées séparément après préparation.

Une première préparation en lecture seule a échoué parce que l'ancien hôte powershell.exe ne chargeait pas Get-FileHash. Aucun profil, staging ou départ de jeu n'a eu lieu. Son historique reste dans `p34_terrain01`. Le successeur02 réutilise le sélecteur de découverte PowerShell déjà éprouvé ; aucun environnement ou module système n'a été réparé ou installé. Les anciennes revues et les premières versions du paquet sont conservées.

Une réponse d'accord sur ce périmètre permettra d'enregistrer les deux budgets conditionnels ; elle ne permettra ni répétition automatique ni essai du monde rural complet. Le monde complet tourné reste bloqué tant que les résultats nécessaires ne sont pas observés et revus.
