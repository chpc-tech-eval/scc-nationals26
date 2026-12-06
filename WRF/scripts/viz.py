import sys
import numpy as np
from netCDF4 import Dataset
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# Usage: python viz.py <wrfout file>
fname = sys.argv[1]
nc = Dataset(fname)
t = -1                                          # last time in the file

lon, lat = nc["XLON"][t], nc["XLAT"][t]
rain = nc["RAINNC"][t] + nc["RAINC"][t]         # accumulated rainfall (mm)
wind = np.hypot(nc["U10"][t], nc["V10"][t])     # 10 m wind speed (m/s)
when = b"".join(nc["Times"][t]).decode()

fig, axes = plt.subplots(1, 2, figsize=(14, 5))
panels = [(rain, "Accumulated rainfall (mm)", "Blues"),
          (wind, "10 m wind speed (m/s)", "viridis")]
for ax, (field, label, cmap) in zip(axes, panels):
    m = ax.pcolormesh(lon, lat, field, cmap=cmap, shading="auto")
    fig.colorbar(m, ax=ax, label=label)
    ax.set_title(label)
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
fig.suptitle("WRF CONUS 12 km, " + when)
fig.savefig("conus12km.png", dpi=150, bbox_inches="tight")
print("wrote conus12km.png for", when)