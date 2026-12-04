# P3.5 intégré — protocole de preuves

2026-11-27. **Vérifié hors jeu ; aucune acceptation native nouvelle.** Ce protocole accompagne le candidat intégré, sans nouveau niveau diagnostique séparé. L'adoption expérimentale de B est autorisée ; staging et lancement restent interdits avant le prochain accord explicite.

## Contrat réellement préparé

`D:\NotSoJapanToge_Geodata\p35i\release01\runtime_contract.json` est dérivé du **ZIP final**, pas d'un ancien arbre ou d'un inventaire supposé. SHA-256 : `46ed9ce3f32a1ddf54e68e196cfcfc472677f4f504c65fab559e0c6d8d2dd65b`.

Il couvre 2 410 consommateurs spatiaux, 134 Material avec mapTo, 35 ForestItemData, quatre spawns, quatre vues utiles, douze sondes et onze points de progression ordonnés. Les 69 337 placements forestiers sont contrôlés statiquement ; aucun nombre d'instances natives n'est inventé à partir de la seule présence du manager ou des types.

Le logger `tools/nsjtP35Integrated.lua` lit position, colonnes de matrice, échelle, classes, shapeName, collisionType, bornes, définitions/material groundType, types forestiers et contexte de mission. Il n'écrit ni objets ni matériaux. Seules les quatre commandes de vue et le retour déplacent la **caméra**, jamais le véhicule.

## Précontrôle avant conduite

Le véhicule doit être la configuration stock `vehicles/vivace/ardente_S_410Q_DCT.pc`, sélectionnée avant `start()`. Le logger refuse un véhicule ou une mission incorrects et vérifie les ressources/transforms/sondes avant `P35I_START_PASSED`. L'écho console d'une commande ne constitue pas ce marqueur.

Les colonnes natives attendues sont les colonnes mathématiques de la matrice monde calculée, soit la transposée des trois lignes sérialisées selon la convention P33. Une autre interprétation du tableau est conservée comme indice diagnostique, **jamais acceptée comme orientation correcte**. Toute divergence arrête la session avant la traversée. Cette question n'a pas été prouvée nativement par les anciennes matrices diagonales P34 ; le test intégré doit la résoudre.

Les douze sondes verticales de 10 m utilisent, pour chaque plan, centre/intérieur proche du bord/extérieur/zone tournée seulement/zone non tournée seulement, plus un contrôle positif et un négatif indépendants. Altitude attendue explicite ; aucun target ID n'est fabriqué. Le petit témoin positif de 2×2×1 m, sommet `[10000,-10000,100]`, est séparé du corridor et ne soutient aucune route. Huit marqueurs de coin colorés sont explicitement non collidables.

`evidence01/clearance01.json` vérifie, pour ce contrat exact, les boîtes conservatrices de 701 consommateurs potentiellement collidables et des 69 337 placements forestiers, les bornes des ressources générées, les polygones finis des plans et le témoin. Une marge de 2 cm est incluse autour des courts segments. Les anciens proxies terrain de 3570 m ne sont pas réutilisés. Les douze colonnes n'ont aucun candidat statique inattendu. **Cette exclusion statique ne transforme pas castRayStatic, qui retourne une distance, en API d'attribution physique.** Contact des roues et friction restent distincts.

## Traversée et vues dans la même mission

Départ au spawn original Akina Parking. Onze points enregistrent l'ordre Akina → neuf régions du corridor → Himeyuri sur la route originale d'Akagi. Échantillonnage du véhicule environ une fois par seconde ; contrôle de changement de mission/véhicule et de grands sauts de position. Ce contrôle borné ne prouve pas l'absence de toute discontinuité sous le seuil : le rapport humain confirme la conduite continue et l'absence de téléportation/F7.

À l'arrivée, stationner avec frein de parking avant les quatre vues : `akina_whole`, `akina_edge`, `akagi_whole`, `akagi_edge`. Le helper attend des mises à jour après application puis **trois lectures consécutives** conformes de la caméra finale. Position, quaternion, direction et FOV effectifs sont enregistrés ; arguments demandés seuls insuffisants. Délai dépassé ou FOV inutilisable → `P35I_STOP`, aucun retry.

Les vues complètes sont à 4000 m au-dessus des plans ; FOV vertical accepté 55–100°. Le minimum donne environ 4164 m de couverture verticale, supérieur à l'empreinte de 3584 m et aux marqueurs. Les vues rapprochées de bord sont à 120 m ; FOV 40–100°. Aucun réglage graphique/renderer ou shader n'est modifié. L'interprétation verticale du FOV et les getters sont observés dans le code installé `core/camera.lua` et `util/screenshotCreator/framing/procedural.lua`. Les images doivent avoir un cadrage paysage utile et être effectivement examinées ; aucune capture ne vaut acceptation automatique.

Attendre chaque `P35I_VIEW_READY` avant Ctrl+P, puis seulement demander la suivante. `resume()` revient à la caméra du véhicule sans le déplacer. `finish()` ne produit `P35I_CAPTURE_COMPLETE` qu'après les quatre vues et la progression complète. Quitter normalement à ce marqueur et laisser PowerShell terminer la collecte. En cas d'échec, conserver les preuves et arrêter, sans relancer ni réparer.

## Collecteur et régressions P34

`tools/p35i_collect.py` importe le helper existant `scene_failures`. Les outils et la session P34 consommés restent inchangés. Le parseur accepte le **véritable espacement natif après le nom du producteur**, vérifié avec un préfixe extrait du log P34 ; il rejette les échos console et les autres producteurs.

Le résultat sépare code de sortie du jeu, exécution/erreurs de collecte, contrôles natifs en lecture seule et acceptation humaine. Une collecte complète ne masque ni sortie non nulle ni contrôle raté. Le CLI sort en échec si le diagnostic échoue ; le wrapper relit également le JSON et ne se fie pas au seul code du processus. Les captures manquantes, quaternion/direction incohérents, FOV trop étroit, lectures non différées, matrices transposées au mauvais sens, sondes invalides et parcours incomplet sont testés négativement.

Les tests exécutent le vrai CLI avec un protocole synthétique explicitement identifié, ses contre-exemples, et le vrai log P34 retenu : ce dernier doit être collecté sans erreur de module mais rejeté par ce nouveau protocole. Il ne devient jamais un test P35 réussi. Les images/progrès synthétiques de test ne sont pas des preuves de jeu.

Le helper Lua n'a pas été exécuté dans BeamNG à ce stade. Ses appels sont confrontés au code installé et son comportement attendu est contrôlé statiquement ; le premier précontrôle natif reste un véritable gate. Aucun appel à un éditeur, setter de matériau, déplacement du véhicule, réparation ou changement de mission n'est inclus.

## Limites à conserver au compte rendu

- Rendu/source terrain shader/UV : observation humaine des deux plans et des régions, pas équivalence déduite des noms de Material.
- Collision des plans : résultat de sondes contrôlées avec attribution de cible toujours inconnue ; **pas de test des roues sur ces deux plans éloignés** dans ce périmètre sans téléportation.
- Routes/raccords : support, roulage, direction et freinage humains pendant la traversée, sans coefficient de friction inventé.
- Forêt : conservation complète statique et enregistrement des types ; visibilité des placements échantillonnée humainement.
- Paysage : terrain latéral présent, vallée complète encore inachevée ; signaler les vides/ruptures au lieu d'annoncer un paysage final.
- Performance : logs de chargement et échantillons mémoire disponibles ; aucun FPS/VRAM/friction chiffré sans instrument fiable.
