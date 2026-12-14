"""WPS ARW mass grids and first-order conservative remapping."""

from dataclasses import dataclass
from pathlib import Path

import f90nml
from netCDF4 import Dataset
import numpy as np
from pyproj import Proj
from scipy.sparse import csr_matrix
import shapely
from shapely.strtree import STRtree

RADIUS = 6370000.0


def unwrap(longitude, center):
    return (longitude - center + 180) % 360 - 180 + center


def equal_area(longitude, latitude):
    # Cylindrical equal-area coordinates on the WRF sphere.
    return RADIUS * np.deg2rad(longitude), RADIUS * np.sin(np.deg2rad(latitude))


@dataclass
class Domain:
    number: int
    nx: int
    ny: int
    dx: float
    dy: float
    west: float
    south: float
    projection: Proj
    central_lon: float
    attributes: dict

    @property
    def shape(self):
        return self.ny, self.nx

    def centers(self):
        x = self.west + (np.arange(self.nx) + 0.5) * self.dx
        y = self.south + (np.arange(self.ny) + 0.5) * self.dy
        lon, lat = self.projection(*np.meshgrid(x, y), inverse=True)
        return unwrap(lon, 0), lat

    def polygons(self):
        # Shared edges use the same sample locations. Subdivision approximates
        # curved projected boundaries in the equal-area plane.
        pieces = max(2, int(np.ceil(max(self.dx, self.dy) / 5000)))
        u = np.arange(pieces) / pieces
        local_x = np.concatenate((u, np.ones(pieces), 1 - u, np.zeros(pieces)))
        local_y = np.concatenate((np.zeros(pieces), u, np.ones(pieces), 1 - u))
        ix, iy = np.meshgrid(np.arange(self.nx), np.arange(self.ny))
        x = self.west + (ix.ravel()[:, None] + local_x) * self.dx
        y = self.south + (iy.ravel()[:, None] + local_y) * self.dy
        lon, lat = self.projection(x, y, inverse=True)
        lon = unwrap(lon, self.central_lon)
        if not np.isfinite(lat).all() or np.ptp(lon) >= 180:
            raise ValueError(f'd{self.number:02}: domain spans a projection seam or pole')
        polygons = shapely.polygons(np.stack(equal_area(lon, lat), axis=-1))
        if not shapely.is_valid(polygons).all() or np.any(shapely.area(polygons) <= 0):
            raise ValueError(f'd{self.number:02}: invalid projected mass cells')
        return polygons

    def check_geogrid(self, directory):
        path = Path(directory) / f'geo_em.d{self.number:02}.nc'
        with Dataset(path) as dataset:
            lon, lat = self.centers()
            expected_lon = np.ma.filled(dataset['XLONG_M'][0], np.nan)
            expected_lat = np.ma.filled(dataset['XLAT_M'][0], np.nan)
            if (expected_lon.shape != lon.shape or expected_lat.shape != lat.shape or
                    not np.isfinite(expected_lon).all() or not np.isfinite(expected_lat).all() or
                    np.max(np.abs(unwrap(lon - expected_lon, 0))) > 5e-4 or
                    np.max(np.abs(lat - expected_lat)) > 5e-4):
                raise ValueError(f'{path}: WPS mass-grid coordinates differ')


def as_list(value):
    return value if isinstance(value, list) else [value]


def read_domains(path):
    nml = f90nml.read(path)
    shared, geo = nml['share'], nml['geogrid']
    if shared.get('wrf_core', 'ARW').upper() != 'ARW':
        raise ValueError('namelist.wps must use the ARW core')
    count = shared['max_dom']
    nx, ny, parents, ratios, starts_x, starts_y = [
        as_list(geo[name])[:count] for name in
        ('e_we', 'e_sn', 'parent_id', 'parent_grid_ratio', 'i_parent_start', 'j_parent_start')
    ]
    if any(len(values) != count for values in (nx, ny, parents, ratios, starts_x, starts_y)):
        raise ValueError('namelist.wps must define all domains')
    for field in ('s_we', 's_sn'):
        if any(value != 1 for value in as_list(geo.get(field, 1))):
            raise ValueError('WPS arrays s_we and s_sn must start at 1')
    dx, dy = float(geo['dx']), float(geo['dy'])
    if dx <= 0 or dx != dy:
        raise ValueError('WPS requires positive, equal dx and dy for these projections')
    lon0 = float(geo.get('stand_lon', geo['ref_lon']))
    lat1 = float(geo['truelat1'])
    lat2 = float(geo.get('truelat2', lat1))
    kind = geo['map_proj'].lower()
    if kind == 'lambert':
        parameters = dict(proj='lcc', lat_0=lat1, lat_1=lat1, lat_2=lat2)
        map_proj = 1
    elif kind == 'mercator':
        parameters = dict(proj='merc', lat_ts=lat1)
        map_proj = 3
    elif kind == 'polar':
        parameters = dict(proj='stere', lat_0=np.copysign(90, lat1), lat_ts=lat1)
        map_proj = 2
    else:
        raise ValueError('supported WPS map_proj values are lambert, mercator, and polar')
    projection = Proj(**parameters, lon_0=lon0, R=RADIUS)
    ref_x = float(geo.get('ref_x', nx[0] / 2))
    ref_y = float(geo.get('ref_y', ny[0] / 2))
    if ('ref_x' in geo) != ('ref_y' in geo):
        raise ValueError('WPS ref_x and ref_y must be set together')
    ref_lon, ref_lat = float(geo['ref_lon']), float(geo['ref_lat'])
    x, y = projection(ref_lon, ref_lat)
    domains = []
    for index in range(count):
        if min(nx[index], ny[index]) < 2:
            raise ValueError('e_we and e_sn must include at least one mass cell')
        if index == 0:
            west = x - (ref_x - 0.5) * dx
            south = y - (ref_y - 0.5) * dy
            step_x, step_y = dx, dy
        else:
            parent_id, ratio = parents[index], ratios[index]
            if not 1 <= parent_id <= index or ratio < 1:
                raise ValueError(f'd{index+1:02}: invalid parent or ratio')
            parent = domains[parent_id - 1]
            width, height = nx[index] - 1, ny[index] - 1
            i, j = starts_x[index] - 1, starts_y[index] - 1
            if (width % ratio or height % ratio or min(i, j) < 0 or
                    i + width // ratio > parent.nx or j + height // ratio > parent.ny):
                raise ValueError(f'd{index+1:02}: nest dimensions or location do not fit parent')
            west, south = parent.west + i * parent.dx, parent.south + j * parent.dy
            step_x, step_y = parent.dx / ratio, parent.dy / ratio
        center_lon, center_lat = projection(
            west + (nx[index] - 1) * step_x / 2,
            south + (ny[index] - 1) * step_y / 2, inverse=True,
        )
        attributes = {
            'MAP_PROJ': map_proj, 'MAP_PROJ_CHAR': kind,
            'DX': step_x, 'DY': step_y, 'TRUELAT1': lat1, 'TRUELAT2': lat2,
            'STAND_LON': lon0,
            'MOAD_CEN_LAT': domains[0].attributes['CEN_LAT'] if domains else center_lat,
            'CEN_LAT': center_lat, 'CEN_LON': center_lon,
            'POLE_LAT': 90.0, 'POLE_LON': 0.0, 'GRID_ID': index + 1,
            'PARENT_ID': parents[index], 'PARENT_GRID_RATIO': ratios[index],
            'I_PARENT_START': starts_x[index], 'J_PARENT_START': starts_y[index],
            'WEST-EAST_GRID_DIMENSION': nx[index], 'SOUTH-NORTH_GRID_DIMENSION': ny[index],
            'WEST-EAST_PATCH_START_UNSTAG': 1, 'WEST-EAST_PATCH_END_UNSTAG': nx[index] - 1,
            'WEST-EAST_PATCH_START_STAG': 1, 'WEST-EAST_PATCH_END_STAG': nx[index],
            'SOUTH-NORTH_PATCH_START_UNSTAG': 1, 'SOUTH-NORTH_PATCH_END_UNSTAG': ny[index] - 1,
            'SOUTH-NORTH_PATCH_START_STAG': 1, 'SOUTH-NORTH_PATCH_END_STAG': ny[index],
        }
        domains.append(Domain(index + 1, nx[index] - 1, ny[index] - 1, step_x, step_y,
                              west, south, projection, lon0, attributes))
    return nml, domains


def source_boxes(lon, lat, dlon, dlat, center, bounds, valid=None):
    """Return only source cells whose bounding boxes touch the WRF domain."""
    lon = unwrap(lon, center)
    left, bottom = equal_area(lon - dlon / 2, np.maximum(lat - dlat / 2, -90))
    right, top = equal_area(lon + dlon / 2, np.minimum(lat + dlat / 2, 90))
    xmin, ymin, xmax, ymax = bounds
    ix = np.flatnonzero((right > xmin) & (left < xmax))
    iy = np.flatnonzero((top > ymin) & (bottom < ymax))
    ix, iy = [a.ravel() for a in np.meshgrid(ix, iy)]
    if valid is not None:
        included = valid[iy, ix]
        ix, iy = ix[included], iy[included]
    return shapely.box(left[ix], bottom[iy], right[ix], top[iy]), iy, ix


def conservative_weights(target, source, excluded=None):
    """Allocate native source-cell totals by physical overlap/source-cell area."""
    source_area = shapely.area(source)
    usable = source
    if excluded is not None and not shapely.is_empty(excluded):
        usable = shapely.difference(source, excluded)
    rows, cols = STRtree(usable).query(target, predicate='intersects')
    fractions = shapely.area(shapely.intersection(target[rows], usable[cols])) / source_area[cols]
    weights = csr_matrix((fractions, (rows, cols)), shape=(len(target), len(source)))
    weights.eliminate_zeros()
    # Independently measure coverage from the union of the destination cells.
    footprint = shapely.union_all(target)
    coverage = shapely.area(shapely.intersection(footprint, usable)) / source_area
    error = np.max(np.abs(np.asarray(weights.sum(axis=0)).ravel() - coverage), initial=0)
    if error > 5e-8 or np.any(coverage > 1 + 5e-8):
        raise ValueError(f'inconsistent source coverage, maximum weight error {error:.3g}')
    return weights, coverage, float(error)
