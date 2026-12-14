"""Normalized local-time distributions for monthly inventory totals."""

from calendar import monthrange
from configparser import ConfigParser, Error as ConfigError
from dataclasses import dataclass
from datetime import datetime, timedelta
import json

import numpy as np

from .inventories import SECTORS

PROFILE_NAMES = ('total', *SECTORS, 'shipping')
PROFILE_FIELDS = ('hourly', 'weekly', 'vertical')


@dataclass
class Profile:
    hourly: np.ndarray
    weekly: np.ndarray
    vertical: np.ndarray

    def temporal(self, year, month, offsets, monthly):
        days = monthrange(year, month)[1]
        if monthly:
            weights = self.hourly[(np.arange(24)[:, None] + offsets) % 24]
            return weights / weights.sum(axis=0) / days
        start = datetime(year, month, 1)
        # Include local dates on either side of the UTC month boundary.
        local_hours = np.arange(days * 24)[:, None] + offsets
        hourly = self.hourly[local_hours % 24]
        sunday_first = (start.weekday() + 1 + local_hours // 24) % 7
        weights = hourly * self.weekly[sunday_first]
        return weights / weights.sum(axis=0)


def load_profiles(path, levels, legacy_overrides=None):
    settings = ConfigParser(interpolation=None, inline_comment_prefixes=('#', ';'))
    try:
        with path.open(encoding='utf-8-sig') as config_file:
            settings.read_file(config_file)
    except ConfigError as error:
        raise ValueError(f'{path}: {error}') from error

    missing = set(PROFILE_NAMES) - set(settings.sections())
    unknown = set(settings.sections()) - set(PROFILE_NAMES)
    if settings.defaults():
        unknown.add('DEFAULT')
    if missing or unknown:
        raise ValueError(f'{path}: invalid profile sections (missing {sorted(missing)}, '
                         f'unknown {sorted(unknown)})')

    profiles = {}
    for name in PROFILE_NAMES:
        section = settings[name]
        if set(section) != set(PROFILE_FIELDS):
            raise ValueError(f'{path} [{name}]: expected hourly, weekly and vertical')
        profiles[name] = {key: section[key].rstrip(',').split(',') for key in PROFILE_FIELDS}
    if legacy_overrides:
        overrides = json.loads(legacy_overrides.read_text(encoding='utf-8'))
        for name, override in overrides.items():
            if name not in profiles or set(override) - set(PROFILE_FIELDS):
                raise ValueError(f'{legacy_overrides}: unknown profile or field under {name}')
            profiles[name].update(override)

    result = {}
    for name, section in profiles.items():
        arrays = {}
        for key, expected_size in (('hourly', 24), ('weekly', 7), ('vertical', None)):
            try:
                values = np.asarray(section[key], dtype=float)
            except (ValueError, TypeError) as error:
                raise ValueError(f'{path} [{name}] {key}: expected numeric coefficients') from error
            size = values.size if expected_size is None else expected_size
            if (values.shape != (size,) or not np.isfinite(values).all()
                    or np.any(values < 0) or not (0 < values.sum() < np.inf)):
                count = 'one or more' if expected_size is None else str(expected_size)
                raise ValueError(f'{path} [{name}] {key}: expected {count} nonnegative '
                                 'coefficients with a positive, finite sum')
            arrays[key] = values

        vertical = arrays['vertical']
        fractions = np.zeros(levels)
        fractions[:min(levels, len(vertical))] = vertical[:levels]
        fractions[-1] += vertical[levels:].sum()
        result[name] = Profile(arrays['hourly'], arrays['weekly'], fractions / fractions.sum())
    return result


def hour_range(start, end):
    """Hourly timestamps in the closed UTC interval."""
    return [start + timedelta(hours=i)
            for i in range(int((end - start).total_seconds() // 3600) + 1)]
