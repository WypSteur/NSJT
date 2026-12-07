"""Typed hybrid generated surfaces; original geometry is never edited.

Soil sampling is an explicit authoring policy, not native tire-ground selection.
Vertical/underside facets remain in the world geometry but cannot receive new
vegetation. No missing surface is filled from a different source or from zero.
"""
from pathlib import Path
import json
import numpy as np
import shapely
from scipy.spatial import Delaunay

class LegacyUpperSurfaceSampler:
    def __init__(self,vertices,triangles,roles=None,landuse=None,lonlat=None,soil_roles=(0,2,3,4)):
        self.v=np.asarray(vertices,float);self.t=np.asarray(triangles,int)
        if not np.isfinite(self.v).all():raise ValueError('Nonfinite hybrid vertices')
        self.roles=np.zeros(len(self.t),int)if roles is None else np.asarray(roles,int)
        self.land=np.zeros(len(self.v),int)if landuse is None else np.asarray(landuse,int)
        self.lonlat=np.full((len(self.v),2),np.nan)if lonlat is None else np.asarray(lonlat,float)
        q=self.v[self.t];normal=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);length=np.linalg.norm(normal,axis=1)
        if np.any(length<1e-12):raise ValueError('Degenerate hybrid facets require disposition')
        self.normal=normal/length[:,None]
        take=(self.normal[:,2]>1e-6)&np.isin(self.roles,soil_roles)
        self.ids=np.flatnonzero(take);self.polys=shapely.polygons(q[take,:,:2]);self.tree=shapely.STRtree(self.polys)
        self.coverage=shapely.union_all(self.polys)
    def sample(self,xy):
        xy=np.asarray(xy,float).reshape(-1,2);n=len(xy);z=np.full(n,np.nan);norm=np.full((n,3),np.nan);land=np.zeros(n,int);ll=np.full((n,2),np.nan);owner=np.full(n,-1,int);multiplicity=np.zeros(n,int)
        pairs=self.tree.query(shapely.points(xy),predicate='intersects')
        if pairs.size:
            query,local=pairs;ids=self.ids[local];q=self.v[self.t[ids]];m=np.stack((q[:,1,:2]-q[:,0,:2],q[:,2,:2]-q[:,0,:2]),axis=2);uv=np.linalg.solve(m,(xy[query]-q[:,0,:2])[...,None])[...,0];weights=np.c_[1-uv.sum(1),uv];height=np.sum(q[:,:,2]*weights,axis=1)
            # Explicit generated-soil upper-surface selection; report candidates
            # instead of silently confusing it with engine collision ownership.
            order=np.lexsort((ids,-height,query));sorted_query=query[order];_,first=np.unique(sorted_query,return_index=True);selected=order[first];qq=query[selected];tt=ids[selected];ww=weights[selected]
            z[qq]=height[selected];norm[qq]=self.normal[tt];land[qq]=self.land[self.t[tt,np.argmax(ww,axis=1)]];ll[qq]=np.einsum('ni,nij->nj',ww,self.lonlat[self.t[tt]]);owner[qq]=tt
            multiplicity=np.bincount(query,minlength=n)
        return {'z':z,'normal':norm,'landuse_code':land,'source_lonlat':ll,'slope_degrees':np.degrees(np.arccos(np.clip(norm[:,2],-1,1))),'valid':np.isfinite(z),'triangle_id':owner,'candidate_count':multiplicity}
    def __call__(self,x,y=None):return self.sample(np.asarray(x,float)if y is None else np.column_stack((x,y)))

class HybridSampler:
    """Production branch-qualified soil using the existing finite sampler.

    The historical highest-hit implementation is explicit evidence replay only.
    Missing/ambiguous production branches are never filled from another sheet.
    """
    def __init__(self,vertices,triangles,roles=None,landuse=None,lonlat=None,
                 soil_roles=(0,2,3,4),*,branch_ids=None,semantic_contract=None):
        from p40r3_domains import BranchSoilSampler
        self.v=np.asarray(vertices,float); self.t=np.asarray(triangles,int)
        self.roles=np.zeros(len(self.t),int) if roles is None else np.asarray(roles,int)
        self.land=np.zeros(len(self.v),int) if landuse is None else np.asarray(landuse,int)
        self.lonlat=np.full((len(self.v),2),np.nan) if lonlat is None else np.asarray(lonlat,float)
        if branch_ids is None:raise ValueError('Production soil requires explicit facet branches')
        self.branches=np.asarray(branch_ids)
        if self.roles.shape!=(len(self.t),) or self.land.shape!=(len(self.v),) or self.lonlat.shape!=(len(self.v),2):
            raise ValueError('Typed terrain metadata must align with actual geometry')
        mask=np.isin(self.roles,soil_roles)
        from p40_export import mesh_fingerprint
        if (semantic_contract is None or semantic_contract.get('schema')!='nsjt-generated-soil-contract/2'
                or semantic_contract.get('geometry_fingerprint')!=mesh_fingerprint(self.v,self.t)):
            raise ValueError('Production soil requires a semantic contract bound to actual geometry')
        dispositions=semantic_contract.get('generated_branches',{})
        if any(branch not in dispositions for branch in set(self.branches)):
            raise ValueError('Every generated branch needs a semantic disposition')
        mask &= np.array([dispositions[branch].get('qualified_soil') is True for branch in self.branches])
        self._sampler=BranchSoilSampler(self.v,self.t,self.branches,mask)
        self.normal=self._sampler.normal; self.ids=self._sampler.ids
        self.polys=shapely.polygons(self.v[self.t[self.ids],:2]);self.coverage=shapely.union_all(self.polys)

    def sample(self,xy,branch_ids=None):
        xy=np.asarray(xy,float).reshape(-1,2)
        if branch_ids is None:raise ValueError('Every production soil query needs an explicit branch')
        result=self._sampler.sample(xy,branch_ids)
        good=result['valid']; ti=result['triangle_id']; land=np.zeros(len(xy),int); ll=np.full((len(xy),2),np.nan)
        for i in np.flatnonzero(good):
            vertices=self.v[self.t[ti[i]]]; uv=np.linalg.solve((vertices[1:,:2]-vertices[0,:2]).T,xy[i]-vertices[0,:2]);weights=np.r_[1-uv.sum(),uv]
            land[i]=self.land[self.t[ti[i],int(np.argmax(weights))]]
            ll[i]=weights@self.lonlat[self.t[ti[i]]]
        result.update(landuse_code=land,source_lonlat=ll,
            slope_degrees=np.degrees(np.arccos(np.clip(result['normal'][:,2],-1,1))))
        return result

    def __call__(self,x,y=None,*,branch_ids=None):
        return self.sample(np.asarray(x,float) if y is None else np.column_stack((x,y)),branch_ids)


def vertex_metadata(vertices,reference_dir):
    """Retain the saved geographic mapping; classification remains reference data."""
    from p40_context import load,DATA
    from p32_geo_frame import GeoFrame
    import rasterio
    reference_dir=Path(reference_dir);saved=np.load(reference_dir/'mapping.npz');world=saved['world'];source=saved['source'];dt=Delaunay(world)
    if not np.array_equal(dt.simplices,saved['simplices']):raise ValueError('Saved mapping cannot be reproduced')
    xy=np.asarray(vertices)[:,:2];cell=dt.find_simplex(xy,tol=1e-10)
    if np.any(cell<0):raise ValueError('Generated vertex outside verified geographic mapping')
    tr=dt.transform[cell];uv=np.einsum('nij,nj->ni',tr[:,:2],xy-tr[:,2]);weights=np.c_[uv,1-uv.sum(1)];source_xy=np.einsum('ni,nij->nj',weights,source[dt.simplices[cell]])
    routes=load(DATA/'p40/context01/context.json');rr=load(routes['reference_routes_path']);gf=GeoFrame(*rr['frame']['origin_lonlat']);lon,lat=gf.to_geographic(source_xy[:,0],source_xy[:,1])
    with rasterio.open(DATA/'p32/processed/mlit_landuse_2021.tif')as raster:codes=np.array([v[0]for v in raster.sample(zip(lon,lat),indexes=1)],int)
    return {'source_xy':source_xy,'landuse':codes,'source_lonlat':np.c_[lon,lat],'confidence':np.full(len(xy),.5)}

def exact_boundary_snap(vertices,triangles,lane,tolerance=1e-6,allowed_vertices=None):
    """Repair coordinate-quantization slivers only; never move meaningful land.

    XY projection to the exact protected lane boundary is allowed only within
    the declared numerical band. Returns a new array and a measured ledger.
    """
    v=np.asarray(vertices,float).copy();boundary=lane.boundary;points=shapely.points(v[:,:2]);d=shapely.distance(points,boundary);allowed=np.ones(len(v),bool)if allowed_vertices is None else np.asarray(allowed_vertices,bool)
    if len(allowed)!=len(v):raise ValueError('Allowed generated vertex mask length mismatch')
    ids=np.flatnonzero((d<=tolerance)&allowed)
    if len(ids):
        feet=shapely.shortest_line(points[ids],boundary);coords=shapely.get_point(feet,1);v[ids,:2]=shapely.get_coordinates(coords)
    displacement=np.linalg.norm(v[:,:2]-np.asarray(vertices)[:,:2],axis=1)
    q=v[np.asarray(triangles)];signed=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])[:,2]
    if np.any(signed<=0):raise ValueError('Numerical snap invalidates regional facet orientation')
    return v,{'policy':'Exact boundary projection only within numerical band','tolerance_m':tolerance,'vertices_in_band':len(ids),'vertices_moved':int((displacement>0).sum()),'maximum_xy_displacement_m':float(displacement.max(initial=0)),'original_source_changed':False}
