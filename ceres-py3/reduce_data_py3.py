#!/usr/bin/env python3
"""Reduce FEROS observing nights using a home-directory CERES installation."""
import argparse
import os
from pathlib import Path
import shutil
import shlex
import subprocess
import sys
import hashlib
import json


def calibration_inputs(source, reference):
    """Select calibration products only; never reuse target extraction or CCFs."""
    names = ['Flat.fits', 'MasterBias.fits', 'trace.pkl', 'P.fits', 'P_ob.fits',
             'P_co.fits', 'S_flat_ob.fits', 'S_flat_co.fits']
    stem = Path(reference).stem
    names += [stem + suffix for suffix in (
        '.spec.simple.ob.fits.S', '.spec.simple.co.fits.S',
        '.spec.ob.fits.S', '.spec.co.fits.S', '.wavsolpars.pkl',
        '_sp_ob.fits', '_sp_co.fits')]
    paths = [source / name for name in names]
    missing = [str(p) for p in paths if not p.is_file()]
    if missing:
        raise ValueError('missing calibration inputs: ' + ', '.join(missing))
    return paths


def stage_calibrations(paths, output):
    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    manifest = {'source': str(paths[0].parent), 'sha256': hashes,
                'target_science_products_reused': False}
    provenance = output / 'calibration_inputs.json'
    if output.exists() and any(output.iterdir()):
        if not provenance.is_file() or json.loads(provenance.read_text()) != manifest:
            raise ValueError('calibration snapshot requires a new output directory or matching provenance')
        for p in paths:
            cached = output / p.name
            if not cached.is_file() or hashlib.sha256(cached.read_bytes()).hexdigest() != hashes[p.name]:
                raise ValueError('calibration snapshot changed: ' + str(cached))
        return
    output.mkdir(parents=True, exist_ok=True)
    for p in paths:
        shutil.copy2(p, output / p.name)
    provenance.write_text(json.dumps(manifest, indent=2) + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', nargs='?', type=Path, default=Path.cwd(),
                        help='observations directory (default: current directory)')
    location = Path(__file__).resolve().parent
    default_ceres = location if (location / 'feros').is_dir() else Path.home() / 'ceres_py3'
    parser.add_argument('--ceres', type=Path, default=default_ceres)
    parser.add_argument('--npools', type=int, default=8)
    parser.add_argument('--night', action='append', help='reduce only this directory; repeatable')
    parser.add_argument('--target', default='all', help='reduce only this target (default: all)')
    parser.add_argument('--legacy-lapack', type=Path,
                        help='LP64 OpenBLAS library for legacy polynomial fits')
    parser.add_argument('--reference-exposure',
                        help='fix the raw ThAr reference filename (requires one selected night)')
    parser.add_argument('--calibration-source', type=Path,
                        help='reuse this reduction\'s calibrations; requires --reference-exposure')
    parser.add_argument('--suffix', default='_red_py3', help='output directory suffix')
    parser.add_argument('--resume', action='store_true', help='allow existing output directories')
    parser.add_argument('--dry-run', action='store_true', help='print commands without changing files')
    args = parser.parse_args()
    root = args.root.expanduser().resolve()
    ceres = args.ceres.expanduser().resolve()
    runtime_file = ceres / 'runtime.json'
    runtime = json.loads(runtime_file.read_text()) if runtime_file.is_file() else {}
    python = Path(runtime['python']) if runtime else ceres / '.venv/bin/python'
    pipeline = ceres / 'feros/ferospipe_fp_m6.py'
    if not root.is_dir() or not python.is_file() or not pipeline.is_file():
        parser.error('check the observations directory and CERES installation (--ceres)')
    if args.npools < 1 or not args.suffix or '/' in args.suffix:
        parser.error('npools must be positive; suffix must be nonempty and contain no slash')
    if args.night:
        if any(Path(name).name != name for name in args.night):
            parser.error('--night must be a directory name inside root')
        nights = [root / name for name in sorted(set(args.night))]
        if any(not night.is_dir() for night in nights):
            parser.error('a requested night directory does not exist')
    else:
        nights = sorted(p for p in root.glob('20*') if p.is_dir()
                        and 'fies' not in p.name.lower()
                        and '_red' not in p.name and not p.name.endswith(args.suffix)
                        and any(p.glob('*.fits')))
    env = os.environ.copy()
    if args.reference_exposure and len(nights) != 1:
        parser.error('--reference-exposure requires exactly one observing night')
    calibrations = None
    if args.calibration_source:
        if not args.reference_exposure:
            parser.error('--calibration-source requires --reference-exposure')
        try:
            calibrations = calibration_inputs(args.calibration_source.expanduser().resolve(),
                                              args.reference_exposure)
        except ValueError as exc:
            parser.error(str(exc))
    env['OPENBLAS_NUM_THREADS'] = '1'
    if args.legacy_lapack or list((ceres / 'utils/legacy_numerics').glob('libopenblas*.so*')):
        env.setdefault('NPY_DISABLE_CPU_FEATURES', 'AVX2,FMA3')
    env.pop('PYTHONPATH', None)
    if runtime:
        env['PYTHONPATH'] = runtime['packages']
        env['PATH'] = str(Path(runtime['packages']) / 'bin') + os.pathsep + env['PATH']
    for night in nights:
        output = root / (night.name + args.suffix)
        if output.exists() and not args.resume:
            print(f'Skipping existing output: {output}', flush=True)
            continue
        reffile = night / 'reffile.txt'
        fallback = root / 'reffile.txt'
        if not reffile.exists() and fallback.is_file():
            print(f'Copy reference file: {fallback} -> {reffile}', flush=True)
            if not args.dry_run:
                shutil.copy2(fallback, reffile)
        command = [str(python), '-u', str(pipeline), str(night),
                   '-dirout', str(output) + '/', '-npools', str(args.npools)]
        if args.target != 'all':
            command += ['-o2do', args.target]
        if args.reference_exposure:
            command += ['-ref_thar_exposure', args.reference_exposure]
        if args.legacy_lapack:
            command += ['-legacy_lapack', str(args.legacy_lapack.expanduser().resolve())]
        if calibrations:
            print('Calibration snapshot: ' + str(calibrations[0].parent), flush=True)
            if not args.dry_run:
                stage_calibrations(calibrations, output)
        print('Running: ' + shlex.join(command), flush=True)
        if not args.dry_run:
            subprocess.run(command, cwd=pipeline.parent, env=env, check=True)
    if not nights:
        print('No raw observing-night directories found.')


if __name__ == '__main__':
    try:
        main()
    except subprocess.CalledProcessError as exc:
        sys.exit(exc.returncode)
