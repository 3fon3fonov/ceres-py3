#!/usr/bin/env python3
"""Install this CERES checkout, its environment and launcher in ~/ceres_py3."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
import json
import os


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prefix', type=Path, default=Path.home() / 'ceres_py3')
    parser.add_argument('--no-venv', action='store_true',
                        help='use this interpreter directly; put dependencies in PREFIX/python_packages')
    args = parser.parse_args()
    if sys.version_info < (3, 10) or sys.version_info >= (3, 15):
        parser.error('use Python 3.10–3.14; Python 3.11 and 3.14 have dedicated dependency files')
    if args.no_venv and sys.prefix != sys.base_prefix:
        parser.error('--no-venv must be run with the base interpreter, outside a virtual environment')
    requirements = ('requirements-tested-py314.txt' if sys.version_info >= (3, 13)
                    else 'requirements-tested.txt')
    source = Path(__file__).resolve().parents[1]
    target = args.prefix.expanduser().resolve()
    if target.exists():
        parser.error(f'{target} already exists; choose another --prefix')
    if target == source or source in target.parents:
        parser.error('installation must be outside the source checkout')
    target.mkdir(parents=True)
    # Copy runtime data as well as sources, preserving the validated time tables.
    for name in ('arces', 'cafe', 'coralie', 'dupont', 'espadons', 'feros',
                 'fideos', 'fies', 'harps', 'hires', 'mike', 'pfs', 'pucheros',
                 'uves', 'vbt', 'utils', 'data', 'scripts', 'tests'):
        shutil.copytree(source / name, target / name,
                        ignore=shutil.ignore_patterns('__pycache__', 'build', '*.pyc',
                                                     '*.so', '*.o', '*.a'))
    numerics = source / 'utils/legacy_numerics'
    if numerics.is_dir():
        # These standalone libraries are intentional runtime dependencies,
        # unlike the Python extensions which must be rebuilt for this ABI.
        shutil.copytree(numerics, target / 'utils/legacy_numerics', dirs_exist_ok=True)
    for name in ('ceres_compat.py', 'ceres_legacy_numerics.py', 'install.py', 'requirements.txt',
                 'requirements-tested.txt', 'requirements-py314.txt',
                 'requirements-tested-py314.txt'):
        shutil.copy2(source / name, target / name)
    for name in ('README.md', 'License.md'):
        document = source / name
        if not document.is_file():
            document = source.parent / name
        shutil.copy2(document, target / name)
    shutil.copy2(source / 'scripts/reduce_data_py3.py', target / 'reduce_data_py3.py')
    env = os.environ.copy()
    if args.no_venv:
        python = Path(sys.executable).absolute()
        packages = target / 'python_packages'
        subprocess.run([str(python), '-m', 'pip', 'install', '--target', str(packages),
                        '-r', str(target / requirements)], check=True)
        env['PYTHONPATH'] = str(packages)
        env['PATH'] = str(packages / 'bin') + os.pathsep + env['PATH']
        (target / 'runtime.json').write_text(json.dumps(
            {'python': str(python), 'packages': str(packages)}, indent=2) + '\n')
    else:
        subprocess.run([sys.executable, '-m', 'venv', str(target / '.venv')], check=True)
        python = target / '.venv/bin/python'
        subprocess.run([str(python), '-m', 'pip', 'install', '-r',
                        str(target / requirements)], check=True)
    subprocess.run([str(python), 'install.py', '--skip-data'], cwd=target, env=env, check=True)
    print(f'Installed CERES at {target}')
    print(f'Run: {python} {target / "reduce_data_py3.py"} /path/to/observations')


if __name__ == '__main__':
    main()
