"""Explicit P2.4R readiness and conservative direct-binding interpretation.

These policies never waive an unresolved mandatory terrain contract, modify a
canonical registry, stage assets or declare native contact/behavior acceptance.
"""
SOURCE_MISSION='/levels/gameproject_akina_day_dry/main.level.json'
SOURCE_TERRAIN='/levels/gameproject_akina_day_dry/terrain.ter'
VARIANTS={
    '/levels/gameproject_akina_day_dry/art/terrain/LookImTerrainLOL.dds':'available-Akina-texture-variant',
    'levels/st_kamuro_judge/art/terrain/LookImTerrainLOL.dds':'missing-external-texture-variant',
}


def interpret_terrain(observation):
    result={'status':'Unknown','dry_freeroam_ready':False,'native_contact_verified':False,
            'dictionary_registration_order_proven':False}
    if observation.get('mission')!=SOURCE_MISSION or observation.get('terrain',{}).get('terrainFile')!=SOURCE_TERRAIN:
        return {**result,'reason':'Expected original mission/TerrainBlock evidence absent'}
    selected=observation.get('selectedMaterials',[])
    if observation['terrain'].get('materialCount')!=1 or len(selected)!=1 or selected[0].get('nativeZeroBasedIndex')!=0:
        return {**result,'reason':'Exact single source TerrainBlock binding not observed'}
    material=selected[0].get('material',{})
    if material.get('className')!='TerrainMaterial' or material.get('internalName')!='ASPHALT' or material.get('groundmodelName')!='ASPHALT':
        return {**result,'reason':'Direct selected material class/internalName/ground association does not match source contract'}
    diffuse=material.get('diffuseMap')
    if not isinstance(diffuse,str) or diffuse not in VARIANTS:
        return {**result,'reason':'Effective diffuse path unavailable or not an exact source variant','observed_diffuse':diffuse}
    return {**result,'status':'Observed direct TerrainBlock material fields','variant':VARIANTS[diffuse],
            'effective_diffuse_path':diffuse,'reason':'Native binding fields discriminate texture variant; source dictionary winner/other behavior remains unproven'}


def readiness():
    return {
        'schema':'nsjt-p24r-readiness-1',
        'engineering_assembly':{'status':'Verified by accepted P2.4 static scope','source_geometry_scene_forest_accounted':True},
        'dry_freeroam_technical_candidate':{'status':'Blocked pending native source terrain selection and supported disposition',
            'mandatory':['TerrainMaterial binding/duplicate identity resolution without invented texture',
                         'Preserve complete canonical geometry, collision, scenery, forest, terrain, spawns and world ownership'],
            'not_native_verified':['Full-stage import/rendering/contact','Forest discovery','Terrain contact','Environment appearance']},
        'full_source_behavior_acceptance':{'status':'Unknown / incomplete',
            'requires':['Native mandatory-resource acceptance','Scoped wet/weather/time/emission/gameplay equivalents',
                        'Optional source audio/bigmap/editor contracts separately accepted']},
        'environment':{
            'cubemap_ckmorning':{'status':'Unknown native effect; retain exact CloudLayer field',
                'next_evidence':'Native field reflection; legacy volumetric documentation alone does not name cubemap0'},
            'cloneOrigin=clouds':{'status':'Unknown native effect; retain exact source provenance',
                'next_evidence':'Static/dynamic field metadata; dynamic storage alone is not proof no consumer uses it'},
            'Airplanes':{'status':'Optional local ambience declaration pending bounded native track observation',
                'blocks_geometry_physics_by_itself':False,'native_playback_verified':False},
            'satellite_authoring_uri':{'status':'Scoped disabled-bigmap limitation for dry freeroam',
                'source_flags_preserved':{'hidden':True,'isRenderEnabled':False,'collisionType':'None'},
                'geometry_and_cooked_texture_retained':True,'fabricated_image':False,
                'full_bigmap_equivalent':False,'native_import_warning_status':'Unknown; must inspect first complete-stage log'},
        },
        'canonical_package_released':False,'production_original_zip_runtime_dependencies':False,
        'reference_experiment_is_production_candidate':False,
    }
