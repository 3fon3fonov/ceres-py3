#!/usr/bin/env python3
"""Run the home Python 3.14 CERES installation on nights in this directory.

Usage: python3.14 reduce_data_py3.py --npools 8
CERES_HOME can override the default installation at ~/ceres_py314.
"""
import os
from pathlib import Path
import runpy
import sys

installation = Path(os.environ.get('CERES_HOME', str(Path.home() / 'ceres_py314'))).expanduser()
launcher = installation / 'reduce_data_py3.py'
if not launcher.is_file():
    sys.exit('Install the updated CERES pipeline at %s first.' % installation)
# Use a separate suffix from the earlier Python 3 reductions. Explicit user
# arguments follow these defaults and can override them.
sys.argv = [str(launcher), '--suffix', '_red_py314', *sys.argv[1:]]
runpy.run_path(str(launcher), run_name='__main__')
