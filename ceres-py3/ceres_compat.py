"""Compatibility for the original CERES numerical and cache conventions."""
import io
import pickle as _pickle
import sys
from pathlib import Path

# Direct-interpreter installations keep dependencies private to CERES.
_packages = Path(__file__).resolve().parent / 'python_packages'
if _packages.is_dir():
    sys.path.insert(0, str(_packages))
import numpy as np


def py2_div(a, b):
    """Python 2 classic division: integral operands floor, floats divide."""
    if np.asarray(a).dtype.kind in 'biu' and np.asarray(b).dtype.kind in 'biu':
        return a // b
    return a / b


class _LegacyPickle:
    @staticmethod
    def load(file, **kwargs):
        kwargs.setdefault('encoding', 'latin1')
        return _pickle.load(file, **kwargs)

    @staticmethod
    def dump(obj, file, protocol=2, **kwargs):
        return _pickle.dump(obj, file, protocol=protocol, **kwargs)

    def __getattr__(self, name):
        return getattr(_pickle, name)


pickle = _LegacyPickle()


class CurlBuffer(io.BytesIO):
    def getvalue(self):
        return super().getvalue().decode('utf-8')


def py2_round(value, ndigits=0):
    """Round ties away from zero, as Python 2 did for pixel indices."""
    from decimal import Decimal, ROUND_HALF_UP, localcontext
    import math
    value = float(value)
    if not math.isfinite(value) or ndigits > 323:
        return value
    if ndigits < -308:
        return math.copysign(0., value)
    with localcontext() as context:
        context.prec = 1100
        return float(Decimal.from_float(value).quantize(
            Decimal(1).scaleb(-ndigits), rounding=ROUND_HALF_UP))


def scalar_array(values):
    """Collect scalar solver outputs, including one-element arrays, as floats."""
    return np.asarray([np.asarray(value).item() for value in values], dtype=float)


def native_array(values):
    """Present FITS big-endian arrays in the native byte order required by SciPy."""
    values = np.asarray(values)
    return np.asarray(values, dtype=values.dtype.newbyteorder('='))


def medfilt(values, kernel_size=None):
    from scipy.signal import medfilt as scipy_medfilt
    return scipy_medfilt(native_array(values), kernel_size=kernel_size)


def medfilt2d(values, kernel_size=3):
    from scipy.signal import medfilt2d as scipy_medfilt2d
    return scipy_medfilt2d(native_array(values), kernel_size=kernel_size)


def order_filter(values, domain, rank):
    from scipy.signal import order_filter as scipy_order_filter
    return scipy_order_filter(native_array(values), domain, rank)


def simps(values, x=None, dx=1.0, axis=-1):
    """SciPy's former simps spelling, retaining positional wavelength support."""
    from scipy.integrate import simpson
    return simpson(values, x=x, dx=dx, axis=axis)
