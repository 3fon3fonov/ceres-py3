"""Optional legacy LAPACK for reproducible polynomial fits, without Python 2.

Only NumPy's polynomial least-squares solver is replaced. NumPy itself and
SciPy continue to run under the current Python interpreter.
"""
import ctypes
import importlib
import os
from pathlib import Path
import numpy as np


def installed_library():
    libraries = list((Path(__file__).resolve().parent / 'utils/legacy_numerics').glob('libopenblas*.so*'))
    return str(libraries[0]) if len(libraries) == 1 else None


class LegacyLstsq:
    def __init__(self, library):
        self.path = Path(library).expanduser().resolve(strict=True)
        # NumPy's manylinux wheel keeps the matching Fortran runtime beside BLAS.
        self.dependencies = [ctypes.CDLL(str(p)) for p in sorted(
            self.path.parent.glob('libgfortran*.so*'))]
        # Fix the kernel too: automatic CPU dispatch changes rounding across
        # servers, even with the same OpenBLAS version.
        previous = os.environ.get('OPENBLAS_CORETYPE')
        os.environ['OPENBLAS_CORETYPE'] = 'Prescott'
        try:
            self.library = ctypes.CDLL(str(self.path))
        finally:
            if previous is None:
                os.environ.pop('OPENBLAS_CORETYPE', None)
            else:
                os.environ['OPENBLAS_CORETYPE'] = previous
        config = self.library.openblas_get_config
        config.restype = ctypes.c_char_p
        self.config = config().decode('ascii')
        if 'Prescott' not in self.config:
            raise ValueError('Legacy OpenBLAS was already initialized with a different CPU kernel')
        if 'USE64BITINT' in self.config:
            raise ValueError('Legacy polynomial solver requires LP64 OpenBLAS')
        self.library.openblas_set_num_threads(ctypes.c_int(1))
        self.solve = self.library.dgelsd_
        self.solve.argtypes = [ctypes.c_void_p] * 14
        self.solve.restype = None

    def __call__(self, a, b, rcond=None):
        a = np.array(a, dtype=np.float64, order='F', copy=True)
        b = np.asarray(b, dtype=np.float64)
        if a.ndim != 2 or b.ndim not in (1, 2) or a.shape[0] != b.shape[0]:
            raise ValueError('incompatible least-squares input shapes')
        m, n = a.shape
        if min(m, n) == 0:
            raise ValueError('empty least-squares input')
        nrhs = 1 if b.ndim == 1 else b.shape[1]
        rhs = np.zeros((max(m, n), nrhs), dtype=np.float64, order='F')
        rhs[:m] = b.reshape(m, nrhs)
        singular = np.empty(min(m, n), dtype=np.float64)
        # More than LAPACK's documented DGELSD integer workspace requirement.
        iwork = np.empty(10000 + 100 * min(m, n), dtype=np.int32)
        integer = ctypes.c_int
        mi, ni, ri = integer(m), integer(n), integer(nrhs)
        lda, ldb = integer(max(1, m)), integer(max(m, n))
        rank, info = integer(), integer()
        cutoff = ctypes.c_double(-1. if rcond is None else rcond)
        byref = ctypes.byref

        def call(work, length):
            length = integer(length)
            self.solve(byref(mi), byref(ni), byref(ri), a.ctypes.data,
                       byref(lda), rhs.ctypes.data, byref(ldb), singular.ctypes.data,
                       byref(cutoff), byref(rank), work.ctypes.data, byref(length),
                       iwork.ctypes.data, byref(info))
            if info.value:
                raise np.linalg.LinAlgError('DGELSD failed: %s' % info.value)

        work = np.empty(1)
        call(work, -1)
        work = np.empty(int(work[0]))
        call(work, len(work))
        result = rhs[:n].copy()
        residuals = (np.sum(rhs[n:] ** 2, axis=0) if m > n and rank.value == n
                     else np.empty(0))
        return (result[:, 0] if b.ndim == 1 else result,
                residuals, rank.value, singular)


def activate(library):
    """Select the recovered polynomial solver for this pipeline process."""
    solver = LegacyLstsq(library)
    try:
        module = importlib.import_module('numpy.lib._polynomial_impl')
    except ImportError:
        module = importlib.import_module('numpy.lib.polynomial')
    module.lstsq = solver
    print('Polynomial LAPACK: %s (%s)' % (solver.path, solver.config), flush=True)
    return solver
