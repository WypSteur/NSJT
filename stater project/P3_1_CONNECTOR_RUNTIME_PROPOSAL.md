# P3.1 — Traversée native Akina–Akagi : proposition bornée

Statut : **préparation non autorisée au runtime**. Les résultats géométriques statiques ne prouvent ni import natif du nouveau tablier ni continuité du contact des roues. Aucun profil P3.1 n'est créé et aucun paquet n'est copié par la préparation Python.

Le paquet proposé est celui de `build/p30_connector/release02`. La fermeture statique et indépendante est terminée : `static_ready: true`, `package_created: true`, `independent_qa_passed: true`, aucun bloqueur. Un second ZIP réellement construit a exactement la même empreinte. Le plan est figé, avec les deux autorisations à `false` et budgets à `0`. **Cette préparation n'autorise aucun démarrage.**

| Élément figé | SHA-256 |
|---|---|
| `not_so_japan_toge.zip`, 578 086 628 octets | `a9b7aa26ced329e191b573124010affcaf43c9b72136eced49b7c0516ed36255` |
| `tools/nsjtP31Connector.lua` | `6ecb913fc16101df27c95790a6e1f93c779c717669b14e774846c9d1aec5581e` |
| Nouvelle référence protégée, 98 fichiers | `53bd83ae0b111c4920fa33f88d009526a039b6597bab5eec5b0246e3cf574b29` |

Plan : `reports/p31_runtime01/plan.local.json`. Préparation réussie : `reports/p31_preparation02/`. Les 13 archives sources, 22 550 fichiers conservés et le code installé sont vérifiés. Le profil proposé n'existe pas encore. La comparaison avec la précédente référence observe 32 fichiers ajoutés et 20 entrées modifiées, aucune manquante ; les différences et la référence historique sont conservées sans attribution ni restauration. La future intégrité sera évaluée contre cette nouvelle référence explicitement identifiée.

Le précontrôle réel en lecture seule passe, avec `authorized: false`, budget `0`, aucun staging ni lancement : `reports/p31_runtime01/read_only_preflight.local.json`. Les 10 tests de garde passent. La première préparation a échoué dans l'hôte PowerShell historique de l'outillage, où `Get-FileHash` était indisponible ; `reports/p31_preparation01/failure.local.json` conserve cet événement. La préparation suivante emploie PowerShell 7 pour cette découverte en lecture seule. Le lancement humain natif, ses arguments et son répertoire Bin64 restent ceux déjà éprouvés ; aucun diagnostic historique du jeu n'est rouvert.

## Contexte exact

- Un seul niveau : `/levels/not_so_japan_toge/main.level.json`.
- Profil neuf proposé : `C:\Users\WypSteur\BeamNG_P31\connector01`, userpath effectif attendu : `connector01\current`.
- Exécutable : `D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe`.
- Version attendue : `0.40.5.0.302427` ; SHA-256 : `43f546374d820e7249d0307cb44767f1253922c3334b4c03f59585ca93a53aea`.
- Répertoire de travail : le même `Bin64` ; renderer par défaut, D3D12 attendu dans les preuves.
- Arguments inchangés : `-userpath C:\Users\WypSteur\BeamNG_P31\connector01 -nosteam -notelemetry -nosubmitcrashreport -nocmdlistener`.
- Deux départs maximum, opérés par l'utilisateur en PowerShell Windows natif **non élevé, hors Codex**, avec revue entre eux. Aucun lancement automatique par Codex.

## Contrôles de préparation

`python tools/p31_runtime.py prepare` effectue une découverte en lecture seule, vérifie l'installation et les 13 archives, puis fige les empreintes du paquet, du logger et de l'outillage dans `reports/p31_preparation02`. L'outil préfère PowerShell 7 (`pwsh`), après un contrôle en lecture seule de la disponibilité de `Get-FileHash` ; le PowerShell historique n'est qu'un recours également contrôlé. La première préparation statique a échoué faute de ce cmdlet dans son hôte historique ; `reports/p31_preparation01` est conservé. Ce problème d'outillage n'a créé aucun profil de jeu, lancé BeamNG ni consommé d'autorisation native.

Un nouvel état protégé courant est enregistré ; sa comparaison avec la référence historique conserve les écarts sans attribution ni restauration. Tous les profils terminés et rapports conservés sont hachés, sans copier leurs volumineux caches ou ZIP.

Un plan non approuvé est écrit dans `reports/p31_runtime01/plan.local.json` avec deux autorisations `false` et budgets `0`. Il ne devient utilisable qu'après l'accord explicite portant sur les empreintes finales, y compris le nouvel état protégé. Une éventuelle dérive historique n'est jamais masquée en réécrivant les anciens rapports.

La validation seule, une fois ce plan disponible, est :

```powershell
& .\tools\p31_native.ps1 -Phase Bootstrap -ValidateOnly
```

Elle n'ouvre pas le jeu, ne crée aucun profil/session et ne copie rien. La préparation Python échoue volontairement si le paquet n'est pas prêt.

## Porte A — Bootstrap vide

Après autorisation enregistrée seulement :

```powershell
Set-Location -LiteralPath 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter'
& .\tools\p31_native.ps1 -Phase Bootstrap -Approved
```

Atteindre le menu, quitter normalement et laisser le PowerShell collecter les preuves. Ne charger aucune carte. La revue doit confirmer sortie 0, build/D3D12/userpath exacts, Steam Cloud inactif, mods vides, intégrité des sources et état protégé. Le départ Crossing reste interdit tant que cette revue n'est pas enregistrée avec l'empreinte du log et sa référence protégée.

## Porte B — Une traversée continue

Après revue du bootstrap et dans le même périmètre approuvé seulement :

```powershell
& .\tools\p31_native.ps1 -Phase Crossing -Approved
```

Le script copie sans écrasement **uniquement** le nouveau `not_so_japan_toge.zip` autonome et `nsjtP31Connector.lua`, après vérification des empreintes avant/après. Aucun ZIP original n'est monté. Un seul paquet est actif.

1. Sélectionner Not so Japan Toge et **le départ original Akina Parking** (`p24_akina_27288423006793eedb93`, position source `[1798.93677,1986.24426,665.180603]`). Le raccord Akina est à environ 309 m à vol d'oiseau ; cette distance n'est pas une longueur routière mesurée.
2. Sélectionner par le sélecteur ordinaire la voiture stock Cherrier Ardente S 410Q Frisson (DCT). Ne changer ni réglages graphiques ni configuration physique du véhicule.
3. À l'arrêt, exécuter une fois en console **GE Lua** :

```lua
extensions.load("nsjtP31Connector"); extensions.nsjtP31Connector.start()
```

Continuer uniquement au message **`P31_START_PASSED`**. Le logger vérifie mission, un Forest/deux TerrainBlocks, objets du connecteur et champs de collision/matériaux. Il relève aussi position, identifiant, modèle JBeam et champ `partConfig` du véhicule joueur au début et à la fin, via les getters déjà utilisés par les diagnostics acceptés et le code installé. Un champ indisponible reste Unknown ; aucune sélection de configuration n'est automatiquement déclarée correcte. Ces lectures ne prouvent pas le contact des roues, les draw bindings ou une traversée continue.

4. Parcourir prudemment l'approche Akina originale, le raccord A, **toute la liaison générée**, le raccord B et la route originale Akagi. Aucun F7, safeTeleport, déplacement de véhicule, portail, changement de mission ou rechargement. Tester maintien à l'arrêt, roulage lent, direction et freinage aux deux raccords et sur le connecteur. S'arrêter à la première chute, surface invisible, problème de collision, torsion inattendue ou erreur inexpliquée.
5. Sauvegarder quelques captures locales utiles avec Ctrl+P, notamment raccords et milieu. Les relevés facultatifs, à l'arrêt, sont `extensions.nsjtP31Connector.capture("junctionA")`, `capture("mid")`, `capture("junctionB")`. Aucune séquence complexe n'est imposée ; une vue manquante restera Unknown.
6. Après la traversée, observer la carte globale puis rapprochée et, si utile, F8 pour comparer l'absence des arrière-plans exclus. F8 reste une caméra seule ; aucun F7. Capture facultative `extensions.nsjtP31Connector.capture("map")`. Ne rien masquer ou modifier pour obtenir une image.
7. Terminer une fois avec :

```lua
extensions.nsjtP31Connector.finish()
```

Au message **`P31_CAPTURE_COMPLETE`**, quitter normalement. Laisser le PowerShell ouvert jusqu'au chemin de preuves et au message STOP. Rapporter la traversée réellement accomplie et toute observation non réalisée. Le marqueur final ne prouve pas que le véhicule a traversé.

## Arrêt et limites

Sur `P31_STOP`, import/NoMesh, crash, gel, perte de soutien, erreur d'intégrité ou absence du marqueur requis : arrêter, préserver les preuves, aucune nouvelle tentative. Chaque départ est consommé avant staging/lancement ; l'existence d'un dossier de session interdit sa réutilisation. Aucun enchaînement automatique n'existe.

F11/Material Editor, modifications de shaders/matériaux/source, réparation, registre, sécurité, options Steam, profils terminés/normaux et installation sont exclus. Les seules écritures runtime permises seraient données ordinaires du nouveau profil, preuves locales et horodatage du fichier INI global à contenu identique. Les ressources de soutien générées ne doivent pas se substituer au tablier collisionnant ; cette configuration sera relevée séparément du contact humain.

Mesures : durée de chargement issue du log, mémoire du processus échantillonnée environ une fois par seconde. Un échec de mesure optionnelle n'efface pas une sortie native sauvegardée. Aucun FPS, VRAM ou coefficient de friction n'est inventé. La comparaison avec Akina seule et P2.5 demeure descriptive, pas un benchmark contrôlé.

## Acceptation et autorisation finale à demander

Une traversée acceptée exige : mission unique autonome, deux régions fonctionnelles, nouveau tablier visible/collisionnant, passage continu Akina → liaison → Akagi sans placement diagnostique, soutien/direction/freinage observés, deux raccords sans défaut, logs/intégrité revus. L'absence effective des huit shells exige les vues natives correspondantes. L'équivalence physique numérique demeure Unknown. La liaison mesure environ 4,87 km, avec une pente locale statique maximale de 10,66 %. Le viaduc est un support technique provisoire, avec de très hauts piliers vers un datum généré ; il ne représente pas le futur paysage ni une structure certifiée. Ses supports sont non collisionnants pour que seul le tablier puisse soutenir le véhicule.

La demande finale porte sur les empreintes ci-dessus, le profil neuf, les deux départs conditionnels, le bootstrap obligatoire et la traversée sans téléportation. Elle est requise par la section 16 de P3.0 avant toute copie dans un profil ou ouverture du jeu. Aucune autorisation antérieure n'est réutilisée.

Tests de préparation exécutables sans jeu :

```powershell
python -m unittest discover -s tests -p test_p31_runtime.py -v
```
