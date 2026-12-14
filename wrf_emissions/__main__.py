"""Generate hourly RADM2/MADE-SORGAM emissions on nested WPS grids."""

import argparse
from collections import defaultdict
from datetime import datetime, timedelta
import json
from pathlib import Path
import site
import sysconfig
from tempfile import TemporaryDirectory
from zipfile import BadZipFile, ZipFile

import numpy as np
import shapely

from .grid import as_list, conservative_weights, read_domains, source_boxes
from .inventories import GASES, Htap, Meic, htap_profile, to_radm2
from .output import STAMP, write_file
from .profiles import hour_range, load_profiles


def timestamp(value):
    try:
        return datetime.strptime(str(value), STAMP)
    except ValueError as error:
        raise ValueError(f'expected a UTC date like 2023-01-01_00:00:00, got {value!r}') from error


def month(value):
    try:
        return datetime.strptime(value, '%Y-%m')
    except ValueError as error:
        raise argparse.ArgumentTypeError('expected a month like 2023-01') from error


def groups(shared, domains, args):
    """Plan date-based files or a single pair of cyclic 12-hour files."""
    schedule = defaultdict(list)
    for domain in domains:
        index = domain.number - 1
        start = timestamp(args.start or as_list(shared['start_date'])[index])
        end = timestamp(args.end or as_list(shared['end_date'])[index])
        if args.mode == 'monthly':
            beginning = args.month
            key = beginning.year, beginning.month
            for hour in (0, 12):
                first = beginning + timedelta(hours=hour)
                name = f'wrfchemi_{hour:02}z_d{domain.number:02}'
                schedule[key].append((domain, name, hour_range(first, first + timedelta(hours=11)), start))
        else:
            if start > end or start.hour or start.minute or start.second or end.minute or end.second:
                raise ValueError('daily mode needs a UTC 00:00:00 start and an hourly end at or after it')
            cursor = start
            while cursor <= end:
                dates = hour_range(cursor, min(end, cursor + timedelta(hours=23)))
                name = f'wrfchemi_d{domain.number:02}_{cursor.strftime(STAMP)}'
                schedule[cursor.year, cursor.month].append((domain, name, dates, start))
                cursor += timedelta(days=1)
    return schedule


def geometry(target, grid, center, valid=None, excluded=None):
    bounds = shapely.total_bounds(target)
    boxes, iy, ix = source_boxes(*grid, center, bounds, valid)
    weights, coverage, error = conservative_weights(target, boxes, excluded)
    return boxes, iy, ix, weights, coverage, error


def remap(raw, weights, coverage, area, args, geia=None):
    species, diagnostics = to_radm2(raw, args.no2_fraction, geia)
    outputs, audit = {}, {}
    for name, values in species.items():
        mapped = weights @ values
        expected = float(coverage @ values)
        actual = float(mapped.sum())
        if not np.isclose(actual, expected, rtol=5e-8, atol=1e-9):
            raise ValueError(f'E_{name}: mapped {actual} versus domain-overlap total {expected}')
        unit = 'mol' if name in GASES else 'tonne'
        scale = 1e6 if name in GASES else 1e12 / 3600
        outputs[name] = mapped.reshape(area.shape) / area * scale
        audit['E_' + name] = {'units': unit, 'source_overlap': expected, 'mapped': actual}
    for name, values in diagnostics.items():
        audit[name] = float(coverage @ values)
    return outputs, audit


def contributions(target, domain, area, meic_data, htap, month_number, args):
    grid, mask, meic_fields = meic_data
    boxes, iy, ix, weights, coverage, error = geometry(target, grid, domain.central_lon, mask)
    audit = {'MEIC': {}, 'MEIC_max_coverage_error': error}
    for sector, raw in meic_fields.items():
        tile = {key: value[iy, ix] for key, value in raw.items()}
        result, audit['MEIC'][sector] = remap(tile, weights, coverage, area, args)
        yield sector, True, result, audit
    if htap:
        excluded = shapely.union_all(boxes)
        htap_boxes, iy, ix, weights, coverage, error = geometry(
            target, htap.grid, domain.central_lon, excluded=excluded,
        )
        audit.update(HTAP={}, HTAP_max_coverage_error=error)
        for sector, raw in htap.read(month_number, iy, ix).items():
            geia = htap.geia[sector] if 'NMVOC' in raw else None
            if sector == '1':
                # International shipping is separate from the MEIC national
                # inventory. Keep its coastal cells even where MEIC is valid.
                ship_weights, ship_coverage, ship_error = conservative_weights(target, htap_boxes)
                audit['HTAP_international_shipping_max_coverage_error'] = ship_error
                result, audit['HTAP'][sector] = remap(
                    raw, ship_weights, ship_coverage, area, args, geia,
                )
            else:
                result, audit['HTAP'][sector] = remap(raw, weights, coverage, area, args, geia)
            yield htap_profile(sector), False, result, audit


def generate(args, meic, htap, profiles, schedule, targets):
    report = {
        'mode': args.mode,
        'MEIC_archive': str(args.meic),
        'HTAP_year': args.htap_year,
        'HTAP_VOC_region': args.htap_voc_region if htap else None,
        'NO2_molar_fraction': args.no2_fraction,
        'domains_by_UTC_month': {},
    }
    for (year, month_number), files in sorted(schedule.items()):
        inventory_year = args.meic_year or year
        sectors = meic.sectors(inventory_year, month_number, args.meic_sectors)
        meic_data = meic.read(inventory_year, month_number, sectors)
        month_report = {}
        report['domains_by_UTC_month'][f'{year}-{month_number:02}'] = month_report
        for domain_number in sorted({file[0].number for file in files}):
            domain_files = [file for file in files if file[0].number == domain_number]
            domain = domain_files[0][0]
            target, area = targets[domain_number]
            lon, _ = domain.centers()
            # MEIC follows Beijing time. HTAP follows approximate local solar
            # time in whole hours at the destination mass-cell centers.
            offsets, index = np.unique(np.rint(lon / 15).astype(int), return_inverse=True)
            offset_grid = index.reshape(domain.shape)
            fields = defaultdict(dict)
            monthly = args.mode == 'monthly'
            temporal = {}
            for profile_name, is_meic, rates, audit in contributions(
                    target, domain, area, meic_data, htap, month_number, args):
                profile = profiles[profile_name]
                profile_key = profile_name, is_meic
                if profile_key not in temporal:
                    temporal[profile_key] = profile.temporal(
                        year, month_number, np.array([8]) if is_meic else offsets, monthly
                    )
                for species, base in rates.items():
                    if not np.any(base):
                        continue
                    by_profile = fields[species]
                    if profile_key in by_profile:
                        by_profile[profile_key] += base
                    else:
                        by_profile[profile_key] = base
            audit['MEIC_year'] = inventory_year
            month_report[f'd{domain_number:02}'] = audit
            for _, name, dates, start in domain_files:
                indices = [t.hour if monthly else (t.day - 1) * 24 + t.hour for t in dates]
                factors = {key: table[indices] for key, table in temporal.items()}
                components = {
                    species: [(base, profiles[key[0]].vertical, factors[key],
                               0 if key[1] else offset_grid)
                              for key, base in entries.items()]
                    for species, entries in fields.items()
                }
                metadata = {
                    'SIMULATION_START_DATE': start.strftime(STAMP),
                    'EMISSIONS_MODE': args.mode, 'MEIC_YEAR': inventory_year,
                    'INVENTORY_MONTH': month_number,
                    'HTAP_YEAR': args.htap_year or 0,
                    'HTAP_VOC_REGION': args.htap_voc_region if htap else '',
                }
                write_file(args.output / name, domain, dates, args.levels, area, components,
                           metadata, args.netcdf_format)
            print(f'{year}-{month_number:02} d{domain_number:02}: {len(domain_files)} file(s)', flush=True)
    (args.output / 'conservation.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')


def default_config():
    project = Path(__file__).resolve().parents[1] / 'config.ini'
    shared = Path('share', 'wrf-emissions', 'config.ini')
    candidates = (
        project,
        Path.cwd() / 'config.ini',
        Path(sysconfig.get_path('data')) / shared,
        Path(site.getuserbase()) / shared,
    )
    return next((candidate for candidate in candidates if candidate.is_file()), project)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--wps', type=Path, required=True, help='namelist.wps')
    parser.add_argument('--meic', type=Path, required=True, help='MEIC ZIP with native GMT NetCDF grids')
    parser.add_argument('--mode', choices=('daily', 'monthly'), required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--start', help='UTC override for all WPS start dates (daily mode)')
    parser.add_argument('--end', help='inclusive UTC override for all WPS end dates (daily mode)')
    parser.add_argument('--month', type=month, help='UTC reference month YYYY-MM (monthly mode)')
    parser.add_argument('--meic-year', type=int, help='override simulation year for the MEIC inventory')
    parser.add_argument('--meic-sectors', choices=('auto', 'total', 'sectors'), default='auto')
    parser.add_argument('--levels', type=int, default=7, help='number of emissions layers (WRF kemit)')
    parser.add_argument('--config', type=Path, default=default_config(),
                        help='hourly, weekly and vertical profiles (default: project or installed config.ini)')
    parser.add_argument('--profiles', type=Path, help='legacy JSON overrides applied after --config')
    parser.add_argument('--no2-fraction', type=float, default=0.1, help='molar NO2 fraction of NOx')
    parser.add_argument('--htap-dir', type=Path, help='directory with the nine monthly JRC NCs or ZIPs')
    parser.add_argument('--htap-year', type=int, help='explicit HTAP_v3 inventory year (2000–2018)')
    parser.add_argument('--htap-voc-workbook', type=Path, help='official JRC NMVOC speciation .xls')
    parser.add_argument('--htap-voc-region', default='Asia', choices=('Asia', 'Europe', 'North America', 'Other'))
    parser.add_argument('--geo-em-dir', type=Path, help='optional geo_em files for independent mass-grid checking')
    parser.add_argument('--netcdf-format', choices=('NETCDF4_CLASSIC', 'NETCDF3_64BIT_OFFSET'),
                        default='NETCDF4_CLASSIC')
    args = parser.parse_args()
    if args.levels < 1 or not 0 <= args.no2_fraction <= 1:
        parser.error('require --levels >= 1 and --no2-fraction in [0, 1]')
    if args.mode == 'monthly' and (args.month is None or args.start or args.end):
        parser.error('monthly mode requires --month and uses namelist.wps for the simulation start date')
    if args.mode == 'daily' and args.month:
        parser.error('--month is for monthly mode')
    if any((args.htap_dir, args.htap_year, args.htap_voc_workbook)):
        if not all((args.htap_dir, args.htap_year, args.htap_voc_workbook)):
            parser.error('HTAP requires --htap-dir, --htap-year and --htap-voc-workbook together')
        if not 2000 <= args.htap_year <= 2018:
            parser.error('HTAP_v3 is available for inventory years 2000–2018')
    try:
        nml, domains = read_domains(args.wps)
        profiles = load_profiles(args.config, args.levels, args.profiles)
        schedule = groups(nml['share'], domains, args)
        targets = {}
        for domain in domains:
            if args.geo_em_dir:
                domain.check_geogrid(args.geo_em_dir)
            target = domain.polygons()
            targets[domain.number] = target, shapely.area(target).reshape(domain.shape)
        args.output.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(prefix='wrf_emissions_') as scratch, ZipFile(args.meic) as archive:
            htap = (Htap(args.htap_dir, args.htap_year, args.htap_voc_workbook,
                         args.htap_voc_region, scratch) if args.htap_dir else None)
            generate(args, Meic(archive), htap, profiles, schedule, targets)
    except (OSError, ValueError, KeyError, BadZipFile) as error:
        parser.exit(1, f'error: {error}\n')


if __name__ == '__main__':
    main()
