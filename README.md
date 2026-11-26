# ceres-py3
A set of pipelines and routines for echelle spectrographs.

Authors: Rafael Brahm, Andrés Jordán, Néstor Espinoza. If you make use of this code, please cite [Brahm et al 2017](https://ui.adsabs.harvard.edu/#abs/2017PASP..129c4002B/abstract).

# About the code
The principal goal of CERES is the developement of fully automated pipelines for the reduction, extraction and analysis of echelle spectrograph data. CERES currently counts with dedicated pipelines for 13 different instruments, which are included in the repository: APO3.5m/ARCES, CAHA2.2m/CAFE, CFHT3.6m/ESPaDONs, Euler1.2m/Coralie, DuPont2.5m/Echelle, MPG2.2m/FEROS, ESO1.0m/FIDEOS, ESO3.6m/HARPS, KECK10m/HIRES, MAGELLAN6.5m/MIKE, MALLEGAN6.5m/PFS, NOT2.5m/FIES, PUC0.5m/PUCHEROS. These processing recipes can be used as a reference for developing pipelines for new instruments. A detailed decription of the structure and performance of these pipelines can be found in [Brahm et al 2017](https://ui.adsabs.harvard.edu/#abs/2017PASP..129c4002B/abstract). The standard output of the pipelines is a fits cube with the optimally extracted, wavelength calibrated and instrumetal drift corrected spectrum for each of the science images. Additionally, CERES includes routines for the computation of precise radial velocities and bisector spans via the cross-correlation method, and an automated algorithm to obtain an estimate of the atmospheric parameters of the observed star.

# Repository layout

The CERES package lives in [`ceres-py3/`](ceres-py3/). It contains the
instrument pipelines, shared utilities, data, installation scripts, and tests.
Run the commands below from that directory unless another directory is specified:

```bash
cd ceres-py3
```

# Usage
In order to run one of the pipelines, you have to be in the CERES directory where the pipeline for the instrument of interest lies and run the corresponding:


```
python3 INSTRUMENTpipe.py
```

code followed by the path to the raw data. For example, in the case of the FEROS pipeline you have to enter:

```
cd feros
python3 ferospipe.py /path/to/the/raw/data/to/be/processed
```

Additionally you can specify some options in order to modify some of the processing steps. The available options are:

    -avoid_plot     if activated, the code will not generate a pdf file with the plot of the computed CCF.
    -dirout         path to the directory where the pipeline products will be placed. The default path will be a
                    new directory with the same name that the input directory but followed by a '_red' suffix.
    -do_class       this option will enable the estimation of atmospheric parameters.
    -just_extract   if activated, the code will not compute the CCF and atmospheric parameters.
    -npools         number of CPU cores to be used by the code.
    -o2do           if you want to process just one particular science object you have to enter this option
                    followed by the name of the object.
    -reffile        name of the auxiliary file that is described below. The default is './reffile.txt', a file
                    located in the directory where the raw data is.
    -ofind          only valid for slit spectrographs. Name of the image that will be used to identify
                    and trace the echelle orders.

For example, if you want your output directory to bee foo/, you don't want to generate the CCF plots, you want to perform the spectral classification, you want to use 10 CPU cores, and you want to process only the data of the target called HATS-17, then you would do:

```
python3 ferospipe.py /path/to/the/raw/data/to/be/processed -dirout foo/ -avoid_plot -do_class -npools 10 -o2do HATS-17
```

The auxiliary file mentioned above (reffile) corresponds to a plain text file that can be used to give data for particular targets in order to improve the precision in the radial velocity estimation. The file should contain 8 comma-sparated colummns containing the following information:

    1-  name of the target as specified in the image header.
    2-  right ascension of the target (J2000) with format hh:mm:ss.
    3-  declination of the target (J2000) with format dd:mm:ss.
    4-  proper motion in RA [mas/yr].
    5-  proper motion in DEC [mas/yr].
    6-  integer (0 or 1). If 0, the code uses the cordinates given in the image header.
        If 1, the code uses the coordinates given in this file.
    7-  mask that will be used to compute the CCF. Allowed entries are G2, K5 and M2.
    8-  velocity width in km/s that is used to broaden the lines of the binary mask.
        It should be similar to the standard deviation of the Gaussian that is fitted to the CCF.

Here is an example of a reffile:

    HD157347,17:22:51.28809,-02:23:17.4297,49.39,-107.16,1,G2,4.0
    HD32147,05:00:48.99977,-05:45:13.2303,550.12,-1109.23,1,G2,4.0
    HD72673,08:32:51.49609,-31:30:03.0717,-1113.37,761.57,1,K5,4.0

If the pipeline doesn't find any reffile, it uses the coordinates found in the image header to compute the barycentric correction and uses the G2 mask to compute the CCF.

Additionally, there are other two auxiliary files that can be placed in the same directory of the raw images for improving the reductions. A file called 'bad_files.txt' can be used to list all the images of the raw directory that should be ignored by the pipeline. Each line of the bad_files file must have the name of the image without the complete path. Another file named 'moon_corr.txt' can be used to specify the images for which the CCF computation will include a double gaussian fit in order to correct the radial velocity for the effects of scattered moonlight contamination.

# Output
While the directory specified in the dirout directory will contain several intermediate reduction files, the final results will be placed in the directory 'proc/'. This directory can contain up to three types of files:

   1. .fits files with the extracted and wavelength calibrated spectra.
   1. .pdf files that show the CCF plots.
   1. a text file (results.txt) that contains a summary of the results of the reduction including the radial velocity measurements and the atmospheric parameters.

The .fits files are data cubes with dimensions (11,nords,npix), where nords are the total number of processed echelle orders, and npix in the number of pixels in the dispersion direction. The eleven entries in the first dimension correspond to:

    0-  Wavelength
    1-  Extracted Flux
    2-  Inverse variance of the extracted flux [1./Var]
    3-  Blaze corrected Flux
    4-  Inverse variance of the blaze corrected flux
    5-  Continuum normalized flux
    6-  Inverse variance of the continuum normalized flux
    7-  Estimated continuum
    8-  Signal-to-noise ratio
    9-  Continumm normalized flux multiplied by the derivative of the wavelength with respect to the pixels
    10- Corresponding inverse variance of entry 9

The colummns in the results.txt file are the following:

    0-  Object name
    1-  BJD
    2-  RV
    3-  error in RV
    4-  Bisector span
    5-  error in bisector span
    6-  instrument
    7-  pipeline
    8-  resolving power
    9-  Efective Temperture
    10- log(g)
    11- [Fe/H]
    12- v*sin(i)
    13- value of the continuum normalized CCF at it lowest point
    14- standard deviation of the gaussian fitted to the CCF
    15- Exposure time
    16- Signal to noise ratio at ~5150 \AA
    17- path to the CCF plot file

# Python 3 installation

To install this checkout into a separate home-directory installation (Python 3.11
and the system prerequisites below must already be available):

```bash
python3.11 scripts/install_home.py
```

For Python 3.14, run the installer with that interpreter instead:

```bash
python3.14 scripts/install_home.py --prefix ~/ceres_py314
cd ~/ceres_py314
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python reduce_data_py3.py /path/to/observations --ceres ~/ceres_py314 --npools 8
```

To use Python 3.14 directly, without creating a virtual environment:

```bash
python3.14 scripts/install_home.py --no-venv --prefix ~/ceres_py314
```

This builds against that interpreter and installs dependencies privately in
`~/ceres_py314/python_packages`, without changing the system's Python packages.
Use a permanent interpreter location: installations record its executable path.
The interpreter must include its matching Python headers, and the native build
still requires the compilers and GSL described below.

Copy `scripts/reduce_data_local.py` into the observations directory as
`reduce_data_py3.py`. After installing CERES at `~/ceres_py314`, the everyday
command from that directory is simply:

```bash
python3.14 reduce_data_py3.py --npools 8
```

The pool count defaults to 8. The local launcher scans raw `20*` night
directories and uses automatic reference selection. It writes `_red_py314`
outputs, skipping existing outputs unless `--resume` is explicitly supplied.
No reference-exposure argument is required. `CERES_HOME` can select a different
installation directory. This also works with a virtual-environment installation:
the installed launcher selects that installation's interpreter automatically.

On Ubuntu/Debian, building against a system Python 3.14 requires
`python3.14-dev python3.14-venv build-essential gfortran libgsl-dev pkg-config`.
The installer automatically chooses `requirements-tested-py314.txt` for Python
3.13/3.14, and `requirements-tested.txt` for older interpreters. The original
Python 3.11 dependency pins must not be installed into a Python 3.14 environment.
For a manual in-place Python 3.14 installation, create a fresh environment:

```bash
python3.14 -m venv .venv314
source .venv314/bin/activate
python -m pip install -r requirements-tested-py314.txt
python install.py --skip-data
python -m unittest discover -s tests -v
```

`requirements-py314.txt` records compatible ranges for the modern stack.
Native extensions must be rebuilt for each interpreter; a Python 3.11 `.venv`
or compiled extension cannot be reused with Python 3.14.

The Python 3.14 build passes all 17 regression tests. A FEROS observing-night
check recomputed all 19 wavelength solutions and all four final spectra/RVs,
using existing extraction caches and a fixed reference exposure. RV differences
from Python 3.11 are within quoted uncertainties, but numerical identity and
bisector agreement are not guaranteed. See `validation/PYTHON314.md`.

This creates `~/ceres_py3`, installs pinned dependencies in its own `.venv`,
and rebuilds the native extensions while retaining this checkout's ephemeris
and time tables. Choose another destination with `--prefix /path/to/ceres_py3`.
The destination must not already exist.

The installed FEROS batch launcher replaces `reduce_data_py2.py`:

```bash
~/ceres_py3/.venv/bin/python ~/ceres_py3/reduce_data_py3.py /path/to/observations --npools 8
```

The observations root defaults to the current directory. The launcher finds
raw `20*` directories containing FITS files and excludes reduction and FIES
directories. Each night's results go into `<night>_red_py3/proc/`. Existing
output directories are skipped; use `--resume` to explicitly reuse them.
Each night's own `reffile.txt` takes precedence; if missing, the launcher copies
the observations root's `reffile.txt` into that night. Runs stop on failure.
Use `--dry-run` to preview without changes, `--night 20251018` to select one
night, or `--suffix _red` to use the old naming convention. Existing `_red`
directories are skipped unless `--resume` is explicitly requested. No shell
activation is required when using the installed interpreter as shown above.

This checkout has been ported to Python 3. The original validated environment is Python
3.11 on Linux with NumPy 1.26. Python 3.14 uses a separate NumPy 2.3 / SciPy 1.16
stack and freshly compiled native extensions. Keep the same raw images, reference
files, masks, ephemeris, and time tables when comparing with a previous reduction.

System prerequisites are `gcc`, `g++`, `gfortran`, `make`, Python development
headers, and GSL development headers/libraries. SWIG, Meson, and Ninja are included
in the Python requirements. On Debian/Ubuntu, the system packages are
`build-essential gfortran libgsl-dev python3-dev python3-venv`.

From the repository root:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-tested.txt
python install.py
python -m unittest discover -s tests -v
```

`requirements-tested.txt` records the exact dependency versions used for
validation; `requirements.txt` provides compatible version ranges. The installer
uses the active interpreter for C extensions, f2py, and SSEphem headers. Build
failures stop installation with a nonzero exit status. Rebuild after changing
Python or NumPy versions. The compiled files are local build products and are
excluded from Git.

For an offline build, or to preserve the time tables from an existing reduction:

```bash
python install.py --skip-data
```

The default installer retains an existing `utils/SSEphem/DEc403` and downloads
missing DE403 ephemerides and the current leap-second and Earth-orientation
tables over HTTPS. The files `DEc403`, `leapsec.tab`, `iers.tab`, and `finals2000A.data` are
required for full pipeline reductions; the last file supplies date windows for
the Earth-orientation table. Updating time tables can change results;
archive the tables with your reference reduction. To update the tables explicitly:

```bash
python utils/SSEphem/update_ssephem.py
```

Run each instrument from its own directory, using the activated environment:

```bash
cd feros
python3 ferospipe.py /path/to/raw/data -just_extract
```

The command-line arguments and output layout are unchanged. The port preserves
Python 2 integer division and pixel-index rounding, uses Astropy FITS, writes
binary protocol-2 pickle caches, and reads Python 2 caches with Latin-1 decoding.
Extraction workers explicitly use Unix `fork` so they inherit detector arrays.
Linux and macOS are the intended platforms; Windows multiprocessing is not
supported.

The FEROS utilities include Rafael's supplied updates from `Global/`, including
his tracing parameters, target-name lookup, frame classification, and reference
coordinate epochs. The general coordinate utility supports J2000 and a ninth
column selecting 2000 or 2015. The m6 recipe defaults to MJD 57204.5 for every
reference row, matching the recovered `ceres_opt` installation; use
`-coord_epoch_mjd` to override that recipe setting. The customized launcher used for the
provided observing night is also available:

```bash
cd feros
python ferospipe_fp_m6.py /path/to/20251018 -dirout /path/to/20251018_red_py3/ -npools 8
```

For historical numerical compatibility on Linux x86_64, first run:

```bash
.venv/bin/python scripts/install_legacy_numerics.py
```

This downloads NumPy 1.16.6's official wheel and extracts only its standalone
OpenBLAS and Fortran libraries, with their license. It does not install NumPy
1.16 or require Python 2. The m6 recipe automatically uses this backend for
polynomial fits when present, fixing the BLAS CPU kernel to Prescott. The native
extraction build also preserves the original libm arithmetic. Home installations
copy the extracted libraries along with the source. For an offline installation,
use `--from-numpy /path/to/unpacked/numpy-1.16.6/numpy`.

To re-extract HD50571 using the original reduction's calibration snapshot:

```bash
.venv/bin/python scripts/reduce_data_py3.py ../observations_p116_opt \
  --ceres . --night 20251018 --target HD50571 \
  --reference-exposure FEROS.2025-10-18T17:28:21.274.fits \
  --calibration-source ../observations_p116_opt/old_20251018_red \
  --suffix _red_match_py3
```

This copies only calibration products into a separate output directory and
records their checksums. The target extraction, final spectrum and CCF are
recomputed. Omitting `--calibration-source` rebuilds calibrations from raw frames;
these are distinct validation cases. See
`validation/hd50571_reproduction/REPORT.md` for the measured differences.

Use a separate output directory to preserve existing reductions. The original
m6 wavelength-fit thresholds are retained; `ferospipe_fp.py` includes the newer
thresholds in Rafael's replacement recipe. Developer-only debugging statements
and writes to private absolute paths in the supplied files have been removed.

The automated checks cover all 17 pipeline command entry points, synthetic
simple/optimal extraction (including multiple workers), continuum interpolation,
CCF integration and recovery of an injected velocity, wavelength conversion,
FITS I/O, exposure timing, Python 2 caches, and barycentric time/velocity against
Astropy. The bundled SOFA reference tests run during compilation. These checks
do not establish equivalence of complete observing-night reductions: see `validation/` for the supplied 20251018 observing-night comparison. Spectral classification
also needs the external model grid described below; historical exploratory
scripts in `utils/Correlation` may need private input files/modules.

# Spectral Classification Module

In order to use the automated spectral classification routines (-do_class option), a set of synthetic spectra is required. In particular, CERES uses a modified version of the [Coelho et al 2005 models](http://adsabs.harvard.edu/abs/2005A%26A...443..735C), where the models have been reduced in wavelength coverage, degraded in resolution and v*sin(i), and reduced in sampling. This grid of models can be downloaded from this [link](https://alumnosuaicl-my.sharepoint.com/:u:/g/personal/rafael_brahm_uai_cl/EXPAbTi90qhOslwJeLQdbUQBykVnr7PEYKixtlKl8Tetjg?e=QjTF2e) (2.7 GB) and they should be placed in data/COELHO_MODELS:

    mkdir ceres/data/COELHO_MODELS
    cd ceres/data/COELHO_MODELS
    wget -c "https://alumnosuaicl-my.sharepoint.com/:u:/g/personal/rafael_brahm_uai_cl/EXPAbTi90qhOslwJeLQdbUQBykVnr7PEYKixtlKl8Tetjg?e=QjTF2e&download=1" -O R_40000b.zip
    tar -xf coelho_05_red4_R40.tar.gz
