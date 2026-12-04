"""Explicit JGD2011 metric frame; no vertical or source-stage transformation.

The local frame is true-east/north oriented at its origin. Grid convergence varies
over the AOI: it is not a claim that all meridians are parallel in a planar world.
"""
from __future__ import annotations
from dataclasses import dataclass
import math

@dataclass(frozen=True)
class GeoFrame:
    origin_lon: float = 139.0
    origin_lat: float = 36.48

    def __post_init__(self):
        from pyproj import CRS, Proj, Transformer
        if not (138 <= self.origin_lon <= 141 and 35 <= self.origin_lat <= 38):
            raise ValueError('Origin outside bounded Gunma frame')
        crs = CRS.from_epsg(6677)
        object.__setattr__(self, '_crs', crs)
        object.__setattr__(self, '_projection', Proj(crs))
        object.__setattr__(self, '_forward', Transformer.from_crs(6668, 6677, always_xy=True))
        object.__setattr__(self, '_inverse', Transformer.from_crs(6677, 6668, always_xy=True))
        object.__setattr__(self, '_origin', self._forward.transform(self.origin_lon, self.origin_lat))
        # theta is the projected true-north vector angle east of projected +Y.
        # PROJ convergence has the opposite sign; a rotation by theta yields EN.
        theta = -math.radians(self._projection.get_factors(self.origin_lon, self.origin_lat).meridian_convergence)
        object.__setattr__(self, '_theta', theta)

    def projected(self, lon, lat):
        """Explicit always_xy: longitude/latitude -> easting/northing, metres."""
        return self._forward.transform(lon, lat)

    def to_local(self, lon, lat):
        import numpy as np
        east, north = self.projected(lon, lat)
        dx, dy = np.asarray(east) - self._origin[0], np.asarray(north) - self._origin[1]
        c, s = math.cos(self._theta), math.sin(self._theta)
        return c * dx - s * dy, s * dx + c * dy

    def to_geographic(self, x, y):
        import numpy as np
        c, s = math.cos(self._theta), math.sin(self._theta)
        east = c * np.asarray(x) + s * np.asarray(y) + self._origin[0]
        north = -s * np.asarray(x) + c * np.asarray(y) + self._origin[1]
        return self._inverse.transform(east, north)

    def convergence(self, lon, lat):
        return self._projection.get_factors(lon, lat).meridian_convergence

    def metadata(self):
        import pyproj
        from pyproj import database
        return {'schema': 'nsjt-geographic-frame-1', 'projected_crs': self._crs.to_json_dict(),
                'epsg_database': database.get_database_metadata('EPSG.VERSION'),
                'proj_version': pyproj.proj_version_str, 'pyproj_version': pyproj.__version__,
                'geographic_crs': 'EPSG:6668 JGD2011; OSM coordinates treated WGS84-like, epoch uncertainty retained',
                'always_xy': True, 'projected_native_axis_order': [a.name for a in self._crs.axis_info],
                'output_axes': ['X East at origin', 'Y North at origin'], 'horizontal_units': 'metre',
                'origin_lonlat': [self.origin_lon, self.origin_lat], 'origin_projected_EN': list(self._origin),
                'origin_grid_convergence_deg': self.convergence(self.origin_lon, self.origin_lat),
                'projected_to_local_rotation_deg': math.degrees(self._theta),
                'north_policy': 'true north at origin; pointwise convergence available; no global parallel-meridian claim',
                'vertical': 'No vertical transformation. GSI elevation datum/epoch separate; source-stage Z immutable and uncalibrated.'}
