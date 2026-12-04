# P4.0 rural land use

2026-12-01 — Procedural dry landscape prototype, not cadastral reconstruction.

`tools/p40_environment.py` consumes the **serialized** regional mesh and adapted MLIT land-use samples. `D:/NotSoJapanToge_Geodata/p40/environment02` contains 1,373 broad zones and **722 procedural agricultural parcels covering 2.57629 km²**. Polygon boundaries are deterministic generated design data; they are not the nominal 100 m raster cells presented as real fields.

Parcel generation uses broad agricultural classes, varied local cuts, road/source exclusions and the union of actual terrain facets with slope at most 10°. Boundary/interior samples additionally reject unsupported terrain. The 10° value is an engineering prototype setting, not a claim about crop suitability or Japanese agricultural regulation. Terrain height, normal and land-use queries use barycentric interpolation from actual generated triangles.

Forest, grassland, agricultural and approach contexts remain traceable to mapped classification plus explicit procedural rules. Mapping residuals of up to 571 m prevent exact crop, settlement or river attribution. The compiler assigns green/dry field materials by terrain-triangle centroid, so the first rendered parcel outline is coarser than its retained GeoJSON polygon. Exact parcel-edge rendering refinement is still open; it is not concealed as a texture-resolution result.

The source archive/texture provenance and GSI/MLIT/OSM licensing records remain unchanged. No new external asset pack, settlement, city or motorway was acquired or generated.

Water policy: MLIT water-class masks exclude plants, but coarse retained evidence does not establish a credible connected stream/ditch/culvert network after gameplay compression. The prototype is explicitly **dry**. No invented large river, bridge, hydraulic model or guaranteed drainage coherence is claimed. Ditches, access tracks and limited roadside infrastructure remain missing components for a later context-qualified environment pass.

Zone and parcel files are packaged only in the ignored engineering overlay. Original source landscapes, original Forest and the road deck remain unchanged.
