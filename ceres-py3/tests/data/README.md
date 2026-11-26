`marsh_ceres_opt_profile.npz` contains a synthetic detector image, trace,
extraction parameters and expected profile generated with the recovered
`../ceres_opt/utils/OptExtract/Marsh.so` under Python 2.7/NumPy 1.16.6.
Its original GCC 7.5 binary was built without optimization. The diagnostic
environment supplied GSL 2.4 to satisfy that binary's libgsl.so.23 dependency.

The input is a rounded synthetic Gaussian order on a 64-by-2048 detector, with
a curved trace, a varying amplitude and seeded noise (RandomState 41). It
contains no observational data or fitted RVs. The Python 3 extension built
with the legacy arithmetic settings reproduces the expected array exactly on
the validation machine, including with the system GSL 2.7 library.

The regression uses a small absolute tolerance to allow harmless platform
roundoff while detecting changes from compiler optimization of the spatial
profile calculation. Do not regenerate expected values using the Python 3
implementation being tested.

On the validation machine the former optimized build differs by 8.76e-6;
both an unoptimized build and the strict optimized build (libm pow preserved)
reproduce this fixture exactly.

`polyfit_numpy116.npz` contains synthetic rounded detector-overscan samples
and fourth-degree coefficients calculated by Python 2 / NumPy 1.16.6. It
verifies that the standalone legacy LAPACK backend preserves those coefficients
without importing or executing Python 2. It contains no observing data.
