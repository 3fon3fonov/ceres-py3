#!/usr/bin/env python3
"""Extract standalone numerical libraries from NumPy's final Python 2 wheel.

The wheel is never installed or imported. Only OpenBLAS and its Fortran
runtime are used by the Python 3 polynomial compatibility solver.
"""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def install(source, target):
    libraries = sorted((source / '.libs').glob('*.so*'))
    blas = [p for p in libraries if p.name.startswith('libopenblas')]
    if len(blas) != 1 or not (source / 'LICENSE.txt').is_file():
        raise ValueError('expected NumPy 1.16.6 wheel contents, including .libs and LICENSE.txt')
    target.mkdir(parents=True, exist_ok=True)
    for path in libraries + [source / 'LICENSE.txt']:
        shutil.copy2(path, target / path.name)
    manifest = {'numpy_wheel_version': '1.16.6', 'platform': 'manylinux1_x86_64',
                'library': blas[0].name,
                'sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                           for p in libraries}}
    (target / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print('Installed standalone legacy numerics at %s' % target)
    print('Pipeline option: -legacy_lapack %s' % (target / blas[0].name))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--from-numpy', type=Path,
                        help='offline source: unpacked NumPy 1.16.6 package directory')
    parser.add_argument('--destination', type=Path, default=ROOT / 'utils/legacy_numerics')
    args = parser.parse_args()
    if sys.platform != 'linux' or platform.machine() != 'x86_64':
        parser.error('this recovered numerical backend supports Linux x86_64 only')
    if args.from_numpy:
        install(args.from_numpy.resolve(), args.destination.resolve())
        return
    with tempfile.TemporaryDirectory(prefix='ceres-numerics-') as temporary:
        work = Path(temporary)
        subprocess.run([sys.executable, '-m', 'pip', 'download', '--no-deps',
                        '--only-binary=:all:', '--platform', 'manylinux1_x86_64',
                        '--implementation', 'cp', '--python-version', '27', '--abi', 'cp27mu',
                        '--dest', str(work), 'numpy==1.16.6'], check=True)
        wheel, = work.glob('numpy-1.16.6-*.whl')
        with zipfile.ZipFile(wheel) as archive:
            # Extract only required libraries and their accompanying license.
            for name in archive.namelist():
                if name.startswith('numpy/.libs/') or name == 'numpy/LICENSE.txt':
                    archive.extract(name, work)
        install(work / 'numpy', args.destination.resolve())


if __name__ == '__main__':
    main()
