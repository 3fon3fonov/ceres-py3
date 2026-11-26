#!/usr/bin/env python3
"""Build CERES extensions with the running Python interpreter."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def run(args, directory, env):
    print('+', ' '.join(map(str, args)), flush=True)
    subprocess.run(list(map(str, args)), cwd=directory, env=env, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--skip-data', action='store_true',
                        help='build only; retain existing ephemeris and time tables')
    args = parser.parse_args()
    import numpy
    env = os.environ.copy()
    env['PATH'] = str(Path(sys.executable).parent) + os.pathsep + env['PATH']
    for tool in ('gcc', 'g++', 'gfortran', 'make', 'swig', 'meson', 'ninja'):
        if not shutil.which(tool, path=env['PATH']):
            parser.error(f'{tool} is required to build CERES')
    for directory in ('OptExtract', 'Continuum'):
        run([sys.executable, 'setup.py', 'build_ext', '--inplace', '--force'], ROOT/'utils'/directory, env)
    run([sys.executable, '-m', 'numpy.f2py', '-c', '--backend', 'meson',
         '--f77flags=-ffixed-line-length-none', 'CCF.pyf', 'CCF.f'], ROOT/'utils/CCF', env)
    ephem = ROOT/'utils/SSEphem'
    run(['make', '-j2', 'test'], ephem/'SOFA', env)
    run(['make', 'clean'], ephem, env)
    # Regenerate the SWIG wrapper for Python 3, even in an old Python 2 checkout.
    run(['swig', '-python', '-I.', '-I./SOFA', 'jplephem.i'], ephem, env)
    wrapper = ephem/'jplephem_wrap.c'
    wrapper.write_text('\n'.join(line.rstrip() for line in wrapper.read_text().splitlines()) + '\n')
    run(['make', '-j2', f'PYTHON={sys.executable}'], ephem, env)
    if not args.skip_data:
        run([sys.executable, 'update_ssephem.py'], ephem, env)
    missing = [name for name in ('DEc403', 'leapsec.tab', 'iers.tab') if not (ephem/name).is_file()]
    print('CERES native extensions built successfully.')
    if missing:
        print('Barycentric data still required: ' + ', '.join(missing))


if __name__ == '__main__':
    main()
