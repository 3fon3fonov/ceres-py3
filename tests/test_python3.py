"""Numerical smoke tests. Run from the repository root after install.py."""
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import importlib
from unittest.mock import patch

os.environ.setdefault('MPLCONFIGDIR', '/tmp/ceres-mpl')
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
for name in ('GLOBALutils', 'CCF', 'OptExtract', 'Continuum', 'SSEphem'):
    sys.path.insert(0, str(ROOT/'utils'/name))
sys.path.insert(0, str(ROOT/'feros'))

import numpy as np
from astropy.io import fits
from astropy.time import Time
from astropy.utils import iers
iers.conf.auto_download = False
import CCF
import FunNorm
import GLOBALutils as g
import ferosutils
import jplephem
import update_ssephem
from ceres_compat import pickle, py2_div, py2_round, scalar_array, medfilt, medfilt2d, order_filter, simps


class CompatibilityTests(unittest.TestCase):
    def test_polynomial_matches_legacy_numpy(self):
        from ceres_legacy_numerics import LegacyLstsq
        libraries = list((ROOT/'utils/legacy_numerics').glob('libopenblas*.so*'))
        if not libraries:
            self.skipTest('install standalone legacy numerical backend first')
        solver = LegacyLstsq(libraries[0])
        try:
            module = importlib.import_module('numpy.lib._polynomial_impl')
        except ImportError:
            module = importlib.import_module('numpy.lib.polynomial')
        with np.load(ROOT/'tests/data/polyfit_numpy116.npz') as fixture:
            with patch.object(module, 'lstsq', solver):
                actual = np.polyfit(fixture['x'], fixture['y'], 4)
            np.testing.assert_array_equal(actual, fixture['coefficients'])

    def test_extraction_matches_ceres_opt_native_arithmetic(self):
        import Marsh
        # Generated with the recovered Python 2 Marsh.so, not the port. This
        # ill-conditioned profile detects compiler optimization of its sums.
        with np.load(ROOT/'tests/data/marsh_ceres_opt_profile.npz') as fixture:
            image, trace = fixture['image'], fixture['trace']
            p = fixture['parameters']
            parameters = list(p[:5]) + [int(value) for value in p[5:]]
            actual = Marsh.ObtainP(image.ravel(), trace, image.shape[0],
                                   image.shape[1], image.shape[1], *parameters)
            actual = np.asarray(actual).reshape(image.shape)
            np.testing.assert_allclose(actual, fixture['profile'], rtol=0., atol=1e-12)

    def test_fits_endian_filtering_and_integration(self):
        from scipy.signal import medfilt as reference_filter
        from scipy.integrate import simpson
        data = np.array([0., 1., 9., 3., 4., 5., 0.], dtype='>f8')
        before = data.tobytes()
        np.testing.assert_array_equal(medfilt(data, 3), reference_filter(data.astype(float), 3))
        image = np.tile(data, (5, 1))
        self.assertTrue(medfilt2d(image, 3).dtype.isnative)
        np.testing.assert_array_equal(order_filter(data, np.ones(3), 1), medfilt(data, 3))
        self.assertEqual(data.tobytes(), before)
        x = np.linspace(0., 1., 7)
        self.assertEqual(simps(data, x), simpson(data, x=x))

    def test_integer_indices_and_float_physics(self):
        self.assertEqual(py2_round(2.5), 3.)
        self.assertEqual(py2_round(-2.5), -3.)
        self.assertEqual(py2_div(7, 2), 3)
        self.assertEqual(py2_div(-7, 2), -4)
        self.assertEqual(py2_div(7, 2.), 3.5)
        np.testing.assert_array_equal(py2_div(np.array([3, 5]), 2), [1, 2])
        np.testing.assert_array_equal(py2_div(np.array([3., 5.]), 2), [1.5, 2.5])

    def test_python2_cache(self):
        # Protocol-0 Python 2 str with a non-ASCII character.
        self.assertEqual(pickle.load(io.BytesIO(b"S'caf\\xe9'\np0\n.")), 'caf\xe9')
        stream = io.BytesIO()
        pickle.dump({'coeffs': np.arange(6.)}, stream)
        self.assertEqual(stream.getvalue()[:2], b'\x80\x02')
        stream.seek(0)
        np.testing.assert_array_equal(pickle.load(stream)['coeffs'], np.arange(6.))

    def test_fits_roundtrip_and_mid_exposure(self):
        hdu = fits.PrimaryHDU(np.arange(60.).reshape(3, 4, 5))
        hdu.header['DATE-OBS'] = '2017-09-04T12:00:00.000'
        hdu.header['EXPTIME'] = 120.
        g.update_header(hdu, 'OBJECT', 'synthetic')
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'spectrum.fits'
            hdu.writeto(path, overwrite=True)
            with fits.open(path) as hdul:
                np.testing.assert_array_equal(hdul[0].data, hdu.data)
                mjd, offset = ferosutils.mjd_fromheader(hdul)
                self.assertAlmostEqual(mjd, Time(hdu.header['DATE-OBS'], scale='utc').mjd + 60./86400., places=9)
                self.assertEqual(offset, 2400000.5)

    def test_reference_masks_ignore_blank_lines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'reffile.txt'
            path.write_text('\n# target metadata\nHD123,01:00:00,+10:00:00,0,0,1,K5,3,2015\n'
                            'HD456,02:00:00,+10:00:00,0,0,1,G2,3,2015\n\n')
            self.assertEqual(g.get_mask_reffile('hd-123', reffile=str(path), base='masks/'),
                             ('K5', 'masks/K5.mas'))
            self.assertEqual(g.get_mask_reffile('HD456', reffile=str(path), base='masks/'),
                             ('G2', 'masks/G2.mas'))

    def test_mixed_solver_outputs_in_drift_interpolation(self):
        from scipy.interpolate import splrep, splev
        shifts = scalar_array([np.array([1.]), 3., np.array([5.]), np.float64(7.)])
        curve = splrep([0., 1., 2., 3.], shifts, k=1)
        np.testing.assert_allclose(splev([.5, 1.5, 2.5], curve), [2., 4., 6.])
        self.assertEqual(scalar_array([]).shape, (0,))

    def test_chebyshev_scalar_order_broadcast(self):
        pixels = np.arange(64.)
        scalar = g.Calculate_chebs(pixels, 34, order0=26, ntotal=25, npix=64.,
                                  Inverse=True, nx=5, nm=7)
        vector = g.Calculate_chebs(pixels, np.full(64, 34), order0=26, ntotal=25,
                                  npix=64., Inverse=True, nx=5, nm=7)
        self.assertEqual(scalar.shape, (12, 64))
        np.testing.assert_array_equal(scalar, vector)
        parameters = np.arange(1., 34.)
        np.testing.assert_allclose(g.Joint_Polynomial_Cheby(parameters, scalar, 5, 7),
                                   g.Joint_Polynomial_Cheby(parameters, vector, 5, 7))

    def test_explicit_coordinate_epoch(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'reffile.txt'
            path.write_text('test,01:00:00,+10:00:00,1000,-2000,1,G2,3,2015\n')
            ra, dec = g.getcoords('test', 57204.5+365., filen=str(path), epoch_mjd=57204.5)
            self.assertAlmostEqual(ra, 15.+1./3600.)
            self.assertAlmostEqual(dec, 10.-2./3600.)
            ra, dec = g.getcoords('test', 57204.5+365., filen=str(path))
            self.assertAlmostEqual(ra, 15.+1./3600.)
            self.assertAlmostEqual(dec, 10.-2./3600.)
            path.write_text('test,01:00:00,+10:00:00,1000,-2000,1,G2,3\n')
            ra, dec = g.getcoords('test', 51544.5+365., filen=str(path))
            self.assertAlmostEqual(ra, 15.+1./3600.)
            self.assertAlmostEqual(dec, 10.-2./3600.)

    def test_iers_download_retains_pipeline_source(self):
        rows = []
        for day in range(100):
            line = list(' '*80)
            for first, last, value in ((7, 15, f'{58000+day:8.2f}'),
                                       (18, 27, f'{.12:9.6f}'),
                                       (37, 46, f'{.23:9.6f}'),
                                       (58, 68, f'{.34:10.7f}')):
                line[first:last] = value
            rows.append(''.join(line)+'\n')
        source = ''.join(rows)
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            with patch.object(update_ssephem, 'ROOT', directory), patch.object(
                    update_ssephem, 'fetch', return_value=source.encode('ascii')):
                update_ssephem.IersUpdate()
            self.assertEqual((directory/'finals2000A.data').read_text(), source)
            data = np.loadtxt(directory/'iers.tab')
            self.assertEqual(data.shape, (100, 4))
            np.testing.assert_array_equal(data[:, 0], np.arange(58000, 58100))

    def test_air_vacuum_roundtrip(self):
        wavelength = np.linspace(3800., 9000., 100)
        np.testing.assert_allclose(g.ToAir(g.ToVacuum(wavelength)), wavelength, rtol=2e-9)

    def test_simple_and_optimal_extraction(self):
        rows, cols = 40, 64
        image = 1000.*np.exp(-0.5*((np.arange(rows)[:, None]-20.)/2.)**2)*np.ones((1, cols))
        coefficients = np.array([[20.]])
        simple = g.simple_extraction(image, coefficients, 5., 0, 0, 1)
        self.assertEqual(simple.shape, (1, cols))
        # Pixel-integrated aperture: ten full pixels plus half-pixels at edges.
        expected = image[16:25].sum(axis=0) + 0.5*(image[15]+image[25])
        np.testing.assert_allclose(simple[0], expected, rtol=1e-12)
        profile = g.obtain_P(image, coefficients, 5., 3., 1., 5., .4, 3, 0, 0, 0, 1)
        np.testing.assert_allclose(profile.sum(axis=0), 1., atol=1e-12)
        optimal = g.optimal_extraction(image, profile, coefficients, 5., 3., 1., .4, 5., 0, 0, 1)
        self.assertEqual(optimal.shape, (1, 3, cols))
        np.testing.assert_allclose(optimal[0, 0], np.arange(cols))
        self.assertTrue(np.isfinite(optimal).all())
        self.assertTrue((optimal[0, 2] > 0).all())
        np.testing.assert_allclose(optimal[0, 1], simple[0], rtol=.01)
        # Multiple workers must see the inherited detector image under Python 3.
        np.testing.assert_array_equal(g.simple_extraction(image, coefficients, 5., 0, 0, 2), simple)

    def test_continuum_native_interpolation(self):
        flux = np.array([1., 2., -1., -1., 5., 6.])
        result = FunNorm.Rell(np.arange(6, dtype=float), flux, 6)
        np.testing.assert_allclose(result, np.arange(1., 7.))

    def test_ccf_integral_and_radial_velocity(self):
        wavelength = np.linspace(5000., 5010., 1001)
        constant = np.ones_like(wavelength)
        value, weight = CCF.ccf(np.array([5004.]), np.array([5006.]), wavelength,
                                constant, np.ones(1), constant, 0.)
        self.assertAlmostEqual(value, 200., places=8)
        self.assertAlmostEqual(weight, 200., places=8)
        wavelength = np.linspace(5000., 5010., 10001)
        constant = np.ones_like(wavelength)
        velocity = 12.
        factor = np.sqrt((1.+velocity/299792.458)/(1.-velocity/299792.458))
        flux = 1.-.5*np.exp(-.5*((wavelength-5005.*factor)/.06)**2)
        velocities = np.arange(8., 16.01, .1)
        ccf = [CCF.ccf(np.array([5004.98]), np.array([5005.02]), wavelength,
                       flux, np.ones(1), constant, v)[0] for v in velocities]
        self.assertAlmostEqual(velocities[np.argmin(ccf)], velocity, delta=.11)

    @unittest.skipUnless(all((ROOT/'utils/SSEphem'/n).is_file() for n in
                             ('DEc403', 'leapsec.tab', 'iers.tab')), 'SSEphem runtime data missing')
    def test_barycentric_time_and_velocity(self):
        from astropy.coordinates import SkyCoord, get_body_barycentric_posvel
        import astropy.units as u
        jplephem.set_ephemeris_dir(str(ROOT/'utils/SSEphem'), 'DEc403')
        jplephem.set_observer_coordinates(0., 0., 0.)
        result = jplephem.utc_to_tdb(60967, .5)
        time = Time(60967.5, format='mjd', scale='utc')
        self.assertLess(abs(result['tdb_mjd']+result['tdb']-time.tdb.mjd)*86400., 1e-5)
        result = jplephem.doppler_fraction(12., -30., 60967, .5, 1, 0.)
        self.assertEqual(result['status'], 1)
        _, velocity = get_body_barycentric_posvel('earth', time)
        direction = SkyCoord(180*u.deg, -30*u.deg).cartesian.xyz.value
        expected = np.dot(velocity.xyz.to_value(u.km/u.s), direction)
        # Independent ERFA ephemeris versus original DE403, tolerance 1 m/s.
        self.assertAlmostEqual(result['frac'][0]*299792.458, expected, delta=.001)
        # pulse_delay must include Earth's light-travel time even when the
        # first frame is the barycentric origin (which needs no file lookup).
        from astropy.constants import c
        position, _ = get_body_barycentric_posvel('earth', time)
        expected_delay = np.dot(position.xyz.to_value(u.km), direction) / c.to_value(u.km/u.s)
        delay = jplephem.pulse_delay(12., -30., 60967, .5, 1, 0.)
        self.assertEqual(delay['status'], 1)
        self.assertAlmostEqual(delay['delay'][0], expected_delay, delta=.001)


class PipelineStartupTests(unittest.TestCase):
    def test_all_instrument_commands(self):
        for path in sorted(ROOT.glob('*/*pipe*.py')):
            with self.subTest(pipeline=path.relative_to(ROOT)):
                result = subprocess.run([sys.executable, path.name, '--help'], cwd=path.parent,
                                        capture_output=True, text=True, timeout=60,
                                        env={**os.environ, 'PYTHONPATH': str(ROOT/'python_packages')
                                             if (ROOT/'python_packages').is_dir() else ''})
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn('usage:', result.stdout)


if __name__ == '__main__':
    unittest.main()
