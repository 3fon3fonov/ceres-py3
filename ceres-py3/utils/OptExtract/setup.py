from setuptools import setup, Extension
import numpy
import os
"""
According to GSL documentation (http://www.gnu.org/software/gsl/manual/html_node/Shared-Libraries.html), in order to run the different operations one must include the GSL library, the GSLCBLAS library and the math library. To compile in C one must do:

gcc -Wall -c filename.c

And then:

gcc -static nombredelarchivo.o -lgsl -lgslcblas -lm

The first part is done by Python by this file. The second part (adding "-lgsl -lgslcblas -lm"), obviously isn't. To add any libraries that in C would be called by:

gcc -static nombredelarchivo.o -lname1 -lname2 -lname3...

Is as simple as putting libraries=['name1','name2',...] inside the Extension module. Here we do it with "gsl", "gslcblas" and "m".
"""
if os.access('../../gsl.temp',os.F_OK):
    path=open('../../gsl.temp','r').readlines()[0]
else:
    path = '/usr/local'
# ceres_opt's -O0 binary calls libm pow. Folding pow(x, 2) into x*x changes
# rounding in this ill-conditioned profile fit. Preserve those calls while
# retaining loop optimization; verified against the original Python 2 module.
legacy_arithmetic = ['-O2', '-fno-fast-math', '-fno-builtin-pow',
                     '-fno-strict-aliasing', '-ffp-contract=off']
module = Extension('Marsh', sources = ['Marsh.c'],libraries=['gsl','gslcblas','m'], library_dirs=[path+'/lib'], include_dirs=[numpy.get_include(),path+'/include'], extra_compile_args=legacy_arithmetic)
setup(name = 'ceres-marsh', version = '1.0', ext_modules = [module])
