"""WRF-Chem auxinput5 NetCDF files."""

from pathlib import Path
from tempfile import NamedTemporaryFile

from netCDF4 import Dataset
import numpy as np

from .inventories import GASES, PARTICLES

STAMP = '%Y-%m-%d_%H:%M:%S'


def write_file(path, domain, dates, levels, area, fields, metadata, nc_format):
    """Write a complete file before publishing its standard WRF name."""
    lon, lat = domain.centers()
    shape = (len(dates), levels, *domain.shape)
    with NamedTemporaryFile(dir=path.parent, suffix='.nc.tmp', delete=False) as handle:
        temporary = Path(handle.name)
    try:
        with Dataset(temporary, 'w', format=nc_format) as out:
            for key, value in (domain.attributes | metadata).items():
                if isinstance(value, float):
                    value = np.float32(value)
                elif isinstance(value, int):
                    value = np.int32(value)
                out.setncattr(key, value)
            out.setncattr('TITLE', 'WRF-Chem V4.7 RADM2/MADE-SORGAM anthropogenic emissions')
            out.setncattr('START_DATE', dates[0].strftime(STAMP))
            out.setncattr('SIMULATION_START_DATE', metadata['SIMULATION_START_DATE'])
            out.setncattr('BOTTOM-TOP_GRID_DIMENSION', np.int32(levels))
            out.createDimension('Time', None)
            out.createDimension('DateStrLen', 19)
            out.createDimension('emissions_zdim', levels)
            out.createDimension('south_north', domain.ny)
            out.createDimension('west_east', domain.nx)
            times = out.createVariable('Times', 'S1', ('Time', 'DateStrLen'))
            times[:, :] = np.array([list(t.strftime(STAMP)) for t in dates], dtype='S1')
            xy = ('south_north', 'west_east')
            for name, values, units in (('XLONG', lon, 'degrees_east'),
                                        ('XLAT', lat, 'degrees_north'),
                                        ('AREA2D', area, 'm2')):
                variable = out.createVariable(name, 'f4', ('Time', *xy))
                variable.units = units
                variable[:] = np.broadcast_to(values, (len(dates), *domain.shape))
            options = {}
            if nc_format == 'NETCDF4_CLASSIC':
                options = {'zlib': True, 'complevel': 2, 'shuffle': True,
                           'chunksizes': (1, levels, min(domain.ny, 64), min(domain.nx, 64))}
            dims = ('Time', 'emissions_zdim', *xy)
            zero = np.zeros(shape[1:], dtype=np.float32)
            for name in (*GASES, *PARTICLES):
                variable = out.createVariable('E_' + name, 'f4', dims, fill_value=False, **options)
                variable.setncatts({
                    'FieldType': np.int32(104), 'MemoryOrder': 'XYZ', 'stagger': 'Z',
                    'description': name + ' anthropogenic emissions', 'coordinates': 'XLONG XLAT',
                    'units': 'mol km^-2 hr^-1' if name in GASES else 'ug/m3 m/s',
                })
                components = fields.get(name, ())
                for frame in range(len(dates)):
                    if components:
                        rate = np.zeros(shape[1:], dtype=np.float64)
                        for base, vertical, time_factors, offset_index in components:
                            rate += vertical[:, None, None] * (base * time_factors[frame, offset_index])
                        variable[frame] = rate
                    else:
                        variable[frame] = zero
        temporary.chmod(0o644)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)
