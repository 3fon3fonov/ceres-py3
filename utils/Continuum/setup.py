from setuptools import setup, Extension
import numpy
import os

#module = Extension('Marsh', sources = ['Marsh.c'],libraries=['gsl','gslcblas','m'], library_dirs=['/home/rabrahm/gsl/lib'], include_dirs=[numpy.get_include(),'/home/rabrahm/gsl/include'])

if os.access('../../gsl.temp',os.F_OK):
    path=open('../../gsl.temp','r').readlines()[0]
else:
    path = '/usr/local'

legacy_arithmetic = ['-O2', '-fno-fast-math', '-fno-builtin-pow',
                     '-fno-strict-aliasing', '-ffp-contract=off']
module =Extension('FunNorm', sources = ['FunNorm.c'],libraries=['gsl','gslcblas','m'],library_dirs=[path + '/lib'],include_dirs=[numpy.get_include(),path + '/include'], extra_compile_args=legacy_arithmetic)
setup(name = 'ceres-funnorm', version = '1.0', ext_modules = [module])
