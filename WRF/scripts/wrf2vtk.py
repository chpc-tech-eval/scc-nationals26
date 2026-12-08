#!/usr/bin/env python3
"""Convert WRF history files (wrfout_d01_*) into files ParaView opens directly.

WRF's own output files do not tell ParaView where things are: there are no map
coordinates, and the model's layers follow the ground, so their true height has
to be worked out. This script does that and writes, for every wrfout file given:

  OUT/storm_<time>.vts     3D fields on the model grid, at their true heights
  OUT/surface_<time>.vts   the ground: terrain, rain, 10 m wind, land and sea

plus, for the whole set:

  OUT/storm.pvd, OUT/surface.pvd   collections of all the hours. Open these in
                                   ParaView to get a time slider and animations
  OUT/places.csv                   towns and cities, as x, y, z points

Coordinates are in km: x runs west to east, y south to north (on the model's map
projection), z is height above sea level. z is multiplied by --vscale (default 10),
otherwise a 20 km deep atmosphere is too thin to see over a 1 800 km wide map.

Usage:
  python3 wrf2vtk.py [options] wrfout_d01_2022-04-11_06:00:00 [more wrfout files ...]

  --out DIR        where to write (default: vtk)
  --fields LIST    3D fields to write, comma separated (default: qtotal,qrain,w)
                     qtotal  all cloud and precipitation together (g/kg)
                     qcloud, qrain, qice, qsnow, qgraup   each one alone (g/kg)
                     w       vertical wind, up is positive (m/s)
                     wspd    horizontal wind speed (m/s)
                     theta   potential temperature (K)
  --stride N       keep every Nth column west-east and south-north (default 1).
                   2 makes the 3D files four times smaller
  --vscale F       vertical exaggeration (default 10)

Surface fields: terrain (m), rain_total (mm since the start of the run),
rain_1h (mm in the hour before; needs the previous hour's file in the same
command, otherwise it is left empty), landmask (1 land, 0 sea), wind10 (m/s vector).

Needs: python3, numpy, netCDF4      (pip install numpy netCDF4)
"""
import argparse, datetime, glob, os, re, sys

import numpy as np
from netCDF4 import Dataset

G = 9.81
FIELDS = ("qtotal", "qcloud", "qrain", "qice", "qsnow", "qgraup", "w", "wspd", "theta")
PLACES = [("Durban", -29.858, 31.029), ("Pietermaritzburg", -29.601, 30.379),
          ("Richards Bay", -28.783, 32.038), ("Port Shepstone", -30.741, 30.455),
          ("Maseru", -29.310, 27.478), ("Johannesburg", -26.204, 28.047),
          ("Maputo", -25.966, 32.573), ("East London", -33.015, 27.912),
          ("Gqeberha", -33.961, 25.602), ("Mbabane", -26.305, 31.136)]


def read(nc, name):
    return np.asarray(nc.variables[name][0], dtype=np.float64)


def when(nc):
    raw = np.asarray(nc.variables["Times"][0])
    return datetime.datetime.strptime(b"".join(raw.astype("S1").tolist()).decode(), "%Y-%m-%d_%H:%M:%S")


def run_start(nc):
    return datetime.datetime.strptime(nc.getncattr("SIMULATION_START_DATE"), "%Y-%m-%d_%H:%M:%S")


def label(t):
    return t.strftime("%Y-%m-%d_%H%M")        # no colons: safe on every operating system


def write_vts(path, shape, points, arrays, field_data):
    """Write a VTK XML structured grid with raw appended binary data.

    shape = (nk, nj, ni); points (nk, nj, ni, 3); arrays {name: (nk, nj, ni[, 3])}.
    """
    nk, nj, ni = shape
    blocks = [("Points", np.ascontiguousarray(points, dtype="<f4"))]
    blocks += [(n, np.ascontiguousarray(a, dtype="<f4")) for n, a in arrays.items()]
    offsets, off = {}, 0
    for n, a in blocks:
        offsets[n] = off
        off += 8 + a.nbytes
    ext = "0 %d 0 %d 0 %d" % (ni - 1, nj - 1, nk - 1)
    xml = ['<?xml version="1.0"?>',
           '<VTKFile type="StructuredGrid" version="1.0" byte_order="LittleEndian" header_type="UInt64">',
           ' <StructuredGrid WholeExtent="%s">' % ext, '  <FieldData>']
    for n, v in field_data.items():
        xml.append('   <DataArray type="Float64" Name="%s" NumberOfTuples="1" format="ascii">%r</DataArray>' % (n, float(v)))
    xml += ['  </FieldData>', '  <Piece Extent="%s">' % ext, '   <PointData>']
    for n, a in blocks[1:]:
        comps = 3 if a.ndim == 4 else 1
        xml.append('    <DataArray type="Float32" Name="%s" NumberOfComponents="%d" format="appended" offset="%d"/>'
                   % (n, comps, offsets[n]))
    xml += ['   </PointData>', '   <Points>',
            '    <DataArray type="Float32" NumberOfComponents="3" format="appended" offset="0"/>',
            '   </Points>', '  </Piece>', ' </StructuredGrid>', ' <AppendedData encoding="raw">']
    with open(path, "wb") as f:
        f.write(("\n".join(xml) + "\n_").encode())
        for _, a in blocks:
            f.write(np.uint64(a.nbytes).astype("<u8").tobytes())
            f.write(a.tobytes())
        f.write(b"\n </AppendedData>\n</VTKFile>\n")


def write_pvd(out, prefix, start):
    """A ParaView collection of every OUT/<prefix>_<time>.vts, timed in hours since the start."""
    rows = []
    for p in sorted(glob.glob(os.path.join(out, prefix + "_*.vts"))):
        m = re.search(r"_(\d{4}-\d\d-\d\d_\d{4})\.vts$", p)
        if m:
            t = datetime.datetime.strptime(m.group(1), "%Y-%m-%d_%H%M")
            rows.append('  <DataSet timestep="%g" file="%s"/>'
                        % ((t - start).total_seconds() / 3600.0, os.path.basename(p)))
    with open(os.path.join(out, prefix + ".pvd"), "w") as f:
        f.write('<?xml version="1.0"?>\n<VTKFile type="Collection" version="0.1">\n <Collection>\n')
        f.write("\n".join(rows) + "\n </Collection>\n</VTKFile>\n")
    return len(rows)


def convert(path, prev_path, a):
    nc = Dataset(path)
    nc.set_auto_mask(False)
    t, start = when(nc), run_start(nc)
    s = a.stride
    dx, dy = float(nc.getncattr("DX")) / 1000.0, float(nc.getncattr("DY")) / 1000.0

    # true height of every mass point: geopotential on the layer edges, averaged to the centres
    zw = (read(nc, "PH") + read(nc, "PHB")) / G                     # (nk+1, nj, ni), metres
    z = 0.5 * (zw[:-1] + zw[1:])
    nk, nj, ni = z.shape
    jj, ii = np.meshgrid(np.arange(nj) * dy, np.arange(ni) * dx, indexing="ij")
    hgt = read(nc, "HGT")

    def grid(zk):
        """(…, nj, ni) heights in m -> (…, nj', ni', 3) points in km, strided and exaggerated."""
        x = np.broadcast_to(ii, zk.shape)[..., ::s, ::s]
        y = np.broadcast_to(jj, zk.shape)[..., ::s, ::s]
        return np.stack([x, y, zk[..., ::s, ::s] / 1000.0 * a.vscale], axis=-1)

    # ---- 3D storm fields ----
    fields = {}
    for name in a.fields:
        if name == "qtotal":
            q = sum(read(nc, v) for v in ("QCLOUD", "QRAIN", "QICE", "QSNOW", "QGRAUP") if v in nc.variables)
            fields["qtotal_gkg"] = q * 1000.0
        elif name.startswith("q"):
            fields[name + "_gkg"] = read(nc, name.upper()) * 1000.0
        elif name == "w":
            w = read(nc, "W")
            fields["w"] = 0.5 * (w[:-1] + w[1:])
        elif name == "wspd":
            u, v = read(nc, "U"), read(nc, "V")
            fields["wspd"] = np.hypot(0.5 * (u[:, :, :-1] + u[:, :, 1:]), 0.5 * (v[:, :-1, :] + v[:, 1:, :]))
        elif name == "theta":
            fields["theta"] = read(nc, "T") + 300.0
    fields = dict((n, f[:, ::s, ::s]) for n, f in fields.items())
    hours = (t - start).total_seconds() / 3600.0
    info = {"hours_since_start": hours, "vertical_exaggeration": a.vscale}
    shape3d = fields[next(iter(fields))].shape
    write_vts(os.path.join(a.out, "storm_%s.vts" % label(t)), shape3d, grid(z), fields, info)

    # ---- the ground ----
    rain = read(nc, "RAINNC") + (read(nc, "RAINC") if "RAINC" in nc.variables else 0.0)
    rain_1h = np.full_like(rain, np.nan)
    if prev_path is not None:
        pv = Dataset(prev_path)
        pv.set_auto_mask(False)
        if (t - when(pv)) == datetime.timedelta(hours=1):
            prev = read(pv, "RAINNC") + (read(pv, "RAINC") if "RAINC" in pv.variables else 0.0)
            rain_1h = rain - prev
        pv.close()
    wind10 = np.stack([read(nc, "U10"), read(nc, "V10"), np.zeros_like(hgt)], axis=-1)
    sfc = {"terrain_m": hgt, "rain_total_mm": rain, "rain_1h_mm": rain_1h,
           "landmask": read(nc, "LANDMASK") if "LANDMASK" in nc.variables else (hgt > 0).astype(float),
           "wind10": wind10}
    sfc = dict((n, f[np.newaxis, ::s, ::s]) for n, f in sfc.items())
    write_vts(os.path.join(a.out, "surface_%s.vts" % label(t)), sfc["terrain_m"].shape,
              grid(hgt[np.newaxis]), sfc, info)

    # ---- places, once ----
    csv = os.path.join(a.out, "places.csv")
    if not os.path.exists(csv):
        lat, lon = read(nc, "XLAT"), read(nc, "XLONG")
        with open(csv, "w") as f:
            f.write("name,x,y,z,lat,lon\n")
            for name, plat, plon in PLACES:
                d = (lat - plat) ** 2 + ((lon - plon) * np.cos(np.radians(plat))) ** 2
                j, i = np.unravel_index(np.argmin(d), d.shape)
                if d[j, i] > 0.05 ** 2:              # more than about 5 km away: not in the area
                    continue
                f.write("%s,%.2f,%.2f,%.3f,%.3f,%.3f\n"
                        % (name, i * dx, j * dy, (hgt[j, i] + 500.0) / 1000.0 * a.vscale, plat, plon))
    nc.close()
    return t, start, shape3d


def main():
    ap = argparse.ArgumentParser(description="Convert WRF history files to VTK files for ParaView.")
    ap.add_argument("files", nargs="+", help="wrfout_d01_* files")
    ap.add_argument("--out", default="vtk")
    ap.add_argument("--fields", default="qtotal,qrain,w")
    ap.add_argument("--stride", type=int, default=1)
    ap.add_argument("--vscale", type=float, default=10.0)
    a = ap.parse_args()
    a.fields = [f.strip().lower() for f in a.fields.split(",") if f.strip()]
    bad = [f for f in a.fields if f not in FIELDS]
    if bad or not a.fields:
        ap.error("unknown field(s) %s; choose from %s" % (" ".join(bad), " ".join(FIELDS)))
    if a.stride < 1 or a.vscale <= 0:
        ap.error("--stride must be 1 or more, and --vscale more than 0")
    os.makedirs(a.out, exist_ok=True)

    def file_time(p):
        with Dataset(p) as nc:
            return when(nc)
    files = sorted(a.files, key=file_time)
    start = None
    for k, p in enumerate(files):
        t, start, shape = convert(p, files[k - 1] if k else None, a)
        print("%s  ->  storm_%s.vts, surface_%s.vts   (%d x %d x %d points)"
              % (os.path.basename(p), label(t), label(t), shape[2], shape[1], shape[0]))
    n = write_pvd(a.out, "storm", start)
    write_pvd(a.out, "surface", start)
    print("wrote %s/storm.pvd and %s/surface.pvd (%d hours so far) and %s/places.csv"
          % (a.out, a.out, n, a.out))
    print("heights are exaggerated %g times" % a.vscale)


if __name__ == "__main__":
    sys.exit(main())
