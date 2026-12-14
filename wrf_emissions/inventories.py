"""Native monthly inventory data and RADM2/MADE-SORGAM conversion."""

from pathlib import Path
import re
import shutil
from zipfile import ZipFile

from netCDF4 import Dataset, num2date
import numpy as np
import xlrd

CORE = ('SO2', 'NOx', 'CO', 'NH3', 'PM10', 'PM25', 'BC', 'OC')
VOC = ('CH4', 'ETH', 'HC3', 'HC5', 'HC8', 'OL2', 'OLT', 'OLI', 'TOL',
       'XYL', 'HCHO', 'ALD', 'KET', 'ISO', 'CSL', 'ORA2')
GASES = ('ISO', 'SO2', 'NO', 'NO2', 'CO', 'CH4', 'ETH', 'HC3', 'HC5', 'HC8',
         'XYL', 'OL2', 'OLT', 'OLI', 'TOL', 'CSL', 'HCHO', 'ALD', 'KET',
         'ORA2', 'NH3', 'TERP', 'HONO', 'CO2', 'HCL', 'CH3CL')
PARTICLES = ('PM25I', 'PM25J', 'PM_10', 'ECI', 'ECJ', 'ORGI', 'ORGJ', 'SO4I',
             'SO4J', 'NO3I', 'NO3J', 'NAAJ', 'NAAI', 'ORGI_A', 'ORGJ_A',
             'ORGI_BB', 'ORGJ_BB', 'CLI', 'CLJ')
SECTORS = ('agriculture', 'industry', 'power', 'residential', 'transportation')
HTAP_SPECIES = {**{name: name for name in CORE}, 'PM25': 'PM2.5', 'NMVOC': 'NMVOC'}

# GEIA groups in the JRC HTAP_v3 workbook. Values are representative g/mol
# for lumped groups. None marks groups outside the reduced RADM2 basis.
GEIA_TO_RADM2 = (
    ('HC3', 46.07), ('ETH', 30.07), ('HC3', 44.10), ('HC3', 58.12),
    ('HC5', 72.15), ('HC8', 86.18), ('OL2', 28.05), ('OLT', 42.08),
    ('HC3', 26.04), ('ISO', 68.12), ('OLT', 136.24), ('OLI', 56.11),
    ('TOL', 78.11), ('TOL', 92.14), ('XYL', 106.17), ('XYL', 120.19),
    ('XYL', 106.17), ('HC5', 88.11), ('HC3', 46.07), (None, None),
    ('HCHO', 30.03), ('ALD', 44.05), ('KET', 58.08), ('ORA2', 60.05), (None, None),
)


def as_array(values):
    return np.asarray(np.ma.filled(values, 0), dtype=np.float64)


class Meic:
    def __init__(self, archive):
        self.archive = archive
        self.members = {
            Path(name).name: name for name in archive.namelist() if name.endswith('.nc')
        }

    def sectors(self, year, month, mode):
        prefix = f'{year}_{month:02}_'
        complete = all(f'{prefix}{sector}_SO2.nc' in self.members for sector in SECTORS)
        if mode == 'sectors' or (mode == 'auto' and complete):
            return SECTORS
        if prefix + 'total_SO2.nc' not in self.members:
            raise ValueError(f'MEIC has no complete five-sector or total inventory for {year}-{month:02}')
        return ('total',)

    def read(self, year, month, sectors):
        monthly = {}
        mask = None
        grid = None
        for sector in sectors:
            values = {}
            for name in (*CORE, *('RADM2_' + species for species in VOC)):
                filename = f'{year}_{month:02}_{sector}_{name}.nc'
                if filename not in self.members:
                    raise ValueError(f'MEIC archive is missing {filename}')
                with Dataset('meic.nc', memory=self.archive.read(self.members[filename])) as ds:
                    nx, ny = map(int, ds['dimension'][:])
                    west, east = ds['x_range'][:]
                    south, north = ds['y_range'][:]
                    dx, dy = map(float, ds['spacing'][:])
                    if (not np.allclose([east - west, north - south], [nx * dx, ny * dy])
                            or ds['z'].node_offset != 1):
                        raise ValueError(f'{filename}: expected GMT pixel registration')
                    definition = (west, south, dx, dy, nx, ny)
                    if grid is None:
                        grid = definition
                        mask = np.zeros((ny, nx), dtype=bool)
                    if definition != grid:
                        raise ValueError(f'{filename}: inconsistent MEIC grid')
                    variable = ds['z']
                    z = np.asarray(np.ma.filled(variable[:], variable.nodata_value),
                                   dtype=np.float64).reshape(ny, nx)[::-1]
                    valid = (z != variable.nodata_value) & np.isfinite(z)
                    if np.any(z[valid] < 0):
                        raise ValueError(f'{filename}: negative emissions on valid cells')
                    mask |= valid
                    values[name] = np.where(valid, z, 0)
            monthly[sector] = values
        lon = west + (np.arange(nx) + 0.5) * dx
        lat = south + (np.arange(ny) + 0.5) * dy
        return (lon, lat, dx, dy), mask, monthly


class Htap:
    def __init__(self, directory, year, workbook, region, scratch):
        self.files = {}
        self.year = year
        self.grid = None
        for key, pollutant in HTAP_SPECIES.items():
            basename = f'edgar_HTAPv3_{year}_{pollutant}'
            path = Path(directory) / (basename + '.nc')
            if not path.is_file():
                archive = Path(directory) / (basename + '.zip')
                if not archive.is_file():
                    raise ValueError(f'HTAP is missing {path.name} or {archive.name}')
                path = Path(scratch) / path.name
                with ZipFile(archive) as z:
                    matching = [name for name in z.namelist() if Path(name).suffix == '.nc']
                    if len(matching) != 1:
                        raise ValueError(f'{archive}: expected one monthly NetCDF member')
                    with z.open(matching[0]) as source, path.open('wb') as target:
                        shutil.copyfileobj(source, target)
            self.files[key] = path
            with Dataset(path) as ds:
                lon, lat = as_array(ds['lon'][:]), as_array(ds['lat'][:])
                dx, dy = regular_step(lon), regular_step(lat)
                if self.grid is None:
                    self.grid = lon, lat, dx, dy
                elif not (np.array_equal(lon, self.grid[0]) and np.array_equal(lat, self.grid[1])):
                    raise ValueError(f'{path}: HTAP files must use the same grid')
        self.geia = load_geia(workbook, region)

    def read(self, month, iy, ix):
        fields = {}
        if not len(ix):
            return fields
        # NetCDF indexes vectors orthogonally. Read a regional tile, then select
        # the paired source indices in NumPy.
        ys, xs = np.unique(iy), np.unique(ix)
        local_y, local_x = np.searchsorted(ys, iy), np.searchsorted(xs, ix)
        for pollutant, path in self.files.items():
            with Dataset(path) as ds:
                time = ds['time']
                dates = num2date(time[:], time.units, calendar=getattr(time, 'calendar', 'standard'))
                indices = [i for i, date in enumerate(dates)
                           if (date.year, date.month) == (self.year, month)]
                if len(indices) != 1:
                    raise ValueError(f'{path}: expected one record for {self.year}-{month:02}')
                for name, var in ds.variables.items():
                    match = re.match(r'HTAPv3_(\d+(?:_\d+)?)_[A-Za-z]', name)
                    if not match:
                        continue
                    sector = match[1].replace('_', '.')
                    if sector.startswith('2.'):
                        continue
                    if var.dimensions != ('time', 'lat', 'lon') or var.units not in (
                            'ton/month', 'Mg/month', 'Mg month-1'):
                        raise ValueError(f'{path}:{name}: expected monthly cell masses in tonnes')
                    value = as_array(var[indices[0], ys, xs])[local_y, local_x]
                    if not np.isfinite(value).all() or np.any(value < 0):
                        raise ValueError(f'{path}:{name}: invalid emission mass')
                    fields.setdefault(sector, {})[pollutant] = value
        if not fields:
            raise ValueError('HTAP files contain no recognized monthly surface sector variables')
        return fields


def regular_step(axis):
    step = abs(axis[1] - axis[0])
    if step == 0 or not np.allclose(np.diff(axis), axis[1] - axis[0], atol=1e-7):
        raise ValueError('HTAP coordinates must use regularly spaced centers')
    return step


def load_geia(path, region):
    sheet = xlrd.open_workbook(str(path)).sheet_by_name('Regional NMVOC spec')
    factors = {}
    for i in range(3, sheet.nrows):
        row = sheet.row_values(i)
        if row[0] in (region, 'World'):
            profile = np.array(row[3:28], dtype=float)
            if not np.isclose(profile.sum(), 1, atol=5e-5) or np.any(profile < 0):
                raise ValueError(f'{path}: invalid GEIA mass fractions on row {i+1}')
            factors[row[1].removeprefix('HTAP_')] = profile / profile.sum()
    if len(factors) <= 2:
        raise ValueError(f'{path}: no domestic GEIA profiles for {region!r}')
    return factors


def htap_profile(sector):
    return {'1': 'shipping', '3': 'power', '4': 'industry', '5': 'transportation',
            '6': 'residential', '7': 'industry', '8': 'agriculture'}[sector.split('.')[0]]


def to_radm2(raw, no2_fraction, geia=None):
    """Convert per-cell monthly totals to mol (gas) and tonnes (particles)."""
    zero = np.zeros_like(next(iter(raw.values())))
    nox = raw.get('NOx', zero) * (1e6 / 46.0055)
    result = {key: raw.get(key, zero) * (1e6 / mw)
              for key, mw in {'CO': 28.01, 'SO2': 64.066, 'NH3': 17.031}.items()}
    result.update(NO=nox * (1 - no2_fraction), NO2=nox * no2_fraction)
    bc, oc = raw.get('BC', zero), raw.get('OC', zero)
    pm25, pm10 = raw.get('PM25', zero), raw.get('PM10', zero)
    residual, coarse = pm25 - bc - oc, pm10 - pm25
    for name, value in (('EC', bc), ('ORG', oc), ('PM25', np.maximum(residual, 0))):
        result[name + 'I'], result[name + 'J'] = value * 0.2, value * 0.8
    result['PM_10'] = np.maximum(coarse, 0)
    diagnostics = {'pm25_negative_residual_clipped_tonnes': np.maximum(-residual, 0),
                   'pmcoarse_negative_residual_clipped_tonnes': np.maximum(-coarse, 0)}
    if geia is None:
        result.update({species: raw['RADM2_' + species] * 1e6 for species in VOC
                       if 'RADM2_' + species in raw})
    else:
        nmvoc = raw.get('NMVOC', zero)
        diagnostics['input_nmvoc_tonnes'] = nmvoc
        for ratio, (species, mw) in zip(geia, GEIA_TO_RADM2):
            if species is None:
                continue
            result[species] = result.get(species, zero) + nmvoc * (ratio * 1e6 / mw)
        diagnostics['unmapped_nmvoc_tonnes'] = nmvoc * sum(
            ratio for ratio, (species, _) in zip(geia, GEIA_TO_RADM2) if species is None
        )
    return result, diagnostics
