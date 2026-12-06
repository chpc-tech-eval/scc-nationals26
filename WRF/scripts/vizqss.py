import sys
import numpy as np
from netCDF4 import Dataset

# Usage: python compare.py <reference wrfout> <your wrfout>
a, b = Dataset(sys.argv[1]), Dataset(sys.argv[2])
names = ["U", "V", "W", "T", "PH", "QVAPOR", "QRAIN", "MU"]
print("%-8s %12s %12s %13s %12s" % ("Variable", "Minimum", "Maximum", "Average"))
for v in names:
    if v in a.variables and v in b.variables:
        d = a[v][-1].astype("f8") - b[v][-1].astype("f8")   # last time in each file
        print("%-8s %12.5g %12.5g %13.5g %12.5g" % (v, d.min(), d.max(), d.mean(), d.std()))