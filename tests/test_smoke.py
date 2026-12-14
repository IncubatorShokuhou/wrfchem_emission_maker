"""Smoke tests that run without downloading inventories."""

from pathlib import Path
import unittest

import numpy as np
import shapely

from wrf_emissions.__main__ import default_config
from wrf_emissions.grid import conservative_weights, read_domains
from wrf_emissions.profiles import load_profiles

ROOT = Path(__file__).resolve().parents[1]


class SmokeTests(unittest.TestCase):
    def test_default_profiles_conserve_month_totals(self):
        profiles = load_profiles(default_config(), levels=7)
        offsets = np.array([-5, 0, 8, 9])
        for name, profile in profiles.items():
            with self.subTest(profile=name):
                np.testing.assert_allclose(profile.vertical.sum(), 1)
                np.testing.assert_allclose(profile.temporal(2024, 2, offsets, False).sum(axis=0), 1)
                np.testing.assert_allclose(profile.temporal(2024, 2, offsets, True).sum(axis=0) * 29, 1)

    def test_example_wps_grid(self):
        _, domains = read_domains(ROOT / 'examples' / 'namelist.wps')
        self.assertEqual([domain.shape for domain in domains], [(36, 42), (36, 36), (30, 30)])
        np.testing.assert_allclose([domain.dx for domain in domains], [30000, 10000, 10000 / 3])

    def test_partial_source_cell_conservation(self):
        source = shapely.box([0], [0], [2], [1])
        target = shapely.box([0, 1], [0, 0], [1, 2], [1, 1])
        excluded = shapely.box(0.5, 0, 1.5, 1)
        weights, covered, error = conservative_weights(target, source, excluded)
        np.testing.assert_allclose(weights @ [12], [3, 3])
        np.testing.assert_allclose(covered, [0.5])
        self.assertLess(error, 1e-12)


if __name__ == '__main__':
    unittest.main()
