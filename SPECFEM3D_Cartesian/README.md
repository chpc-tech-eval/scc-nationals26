SPECFEM3D_Cartesian
===================

SPECFEM3D_Cartesian is an open-source spectral-element seismic wave propagation solver developed by the Computational Infrastructure for Geodynamics (CIG) and Princeton University. It uses the continuous Galerkin spectral-element method (SEM) to simulate 3D acoustic, elastic, anelastic, and poroelastic seismic wave propagation at local and regional scales. 
More recent documentation and source code updates can be found in the official [SPECFEM3D repository](https://github.com/SPECFEM/specfem3d).

# Installation Instructions

The solver is written primarily in Fortran 2003/2008 with C utilities, and its distributed-memory parallelisation is implemented via MPI. Additionally, parallel I/O for large wavefield movies, shakemaps, and seismograms relies on parallel HDF5.

## Obtaining the source code

A copy of the `v4.1.1` release source code can be obtained from GitHub:
```bash
cd <PATH-TO-BUILD>
git clone --depth 1 --branch v4.1.1 --recurse-submodules --shallow-submodules \
  https://github.com/SPECFEM/specfem3d.git

```

## Dependencies

Install or build your choice of `Fortran` (`gfortran` / `ifx`) and `C` (`gcc` / `icx`) compilers, an `MPI` implementation (`OpenMPI` / `MPICH` / `Intel MPI`), and `HDF5` compiled with parallel MPI-I/O support (`--enable-parallel`).

> [!TIP]
> Ensure that your HDF5 library was compiled using the exact same MPI compiler wrappers (`mpicc` / `mpif90`) that you intend to use for SPECFEM3D, and that `MPI_INC`, `HDF5_INC`, and `HDF5_LIBS` are exported or available in your environment.

## Building SPECFEM3D_Cartesian

Descend into the `specfem3d` folder from the GitHub repository you cloned earlier:

```bash
cd <PATH-TO-BUILD>/specfem3d

```

Configure the build with MPI and parallel HDF5 enabled, targeting your compute node CPU architecture, and compile the three core pipeline binaries (`xmeshfem3D`, `xgenerate_databases`, and `xspecfem3D`):

```bash
./configure FC=${FC:-gfortran} CC=${CC:-gcc} MPIFC=${MPIFC:-mpif90} \
  --with-mpi \
  MPI_INC=<MPI_INCLUDE_DIR> \
  --with-hdf5 \
  HDF5_INC=<HDF5_INCLUDE_DIR> \
  HDF5_LIBS="-L<HDF5_LIB_DIR> -Wl,-rpath,<HDF5_LIB_DIR>" \
  FCFLAGS="-O3 -march=<CPU_ARCH>"

make -j$(nproc) xmeshfem3D && \
make -j$(nproc) xgenerate_databases && \
make -j$(nproc) xspecfem3D

```

> [!TIP]
> Should your CPU architecture support it, set `<CPU_ARCH>` to `native` (when compiling directly on the compute nodes) or your specific microarchitecture (e.g., `cascadelake`, `znver4`, `sapphirerapids`) to enable AVX2 / AVX-512 vectorization.

Should your application successfully compile, link, and build, you will have the `xmeshfem3D`, `xgenerate_databases`, and `xspecfem3D` binary executables inside the `bin/` directory.

# Benchmark: 2014 Orkney Earthquake

Navigate to your provided `orkney/` benchmark workspace:

```bash
cd <PATH-TO-ORKNEY-BENCHMARK>

```

The provided bundle contains:

```text
orkney/
  DATA/                     Par_file, CMTSOLUTION, STATIONS
  DATA/meshfem3D_files/     Mesh_Par_file, interfaces.dat, flat1-5.dat
  orkney_map_clean.png      Base map for the visualisation

```

> [!NOTE]
> Map credit: Basemap: © Esri, TomTom, Garmin, USGS, © OpenStreetMap contributors. Map extent (EPSG:32735, UTM 35S, metres): `W 429731`, `E 528929`, `S 6982352`, `N 7082200`.

> [!NOTE]
> **Source of the earthquake solution:** the moment tensor, location and depth in `DATA/CMTSOLUTION` come from the Global CMT (GCMT) catalogue entry for the 5 August 2014 Orkney event. A GCMT solution describes the *centroid* of the rupture, not the located hypocentre, so the source position and depth will not exactly match other catalogues or the town of Orkney itself. This is expected. Do **not** edit `CMTSOLUTION`; the benchmark is scored against this exact source.
>
> You can look up the original catalogue entry yourself here: [Global CMT search result for 5 August 2014](https://www.globalcmt.org/cgi-bin/globalcmt-cgi-bin/CMT5/form?itype=ymd&yr=2014&mo=8&day=5&otype=ymd&oyr=2014&omo=8&oday=5&jyr=1976&jday=1&ojyr=1976&ojday=1&nday=1&lmw=0&umw=10&lms=0&ums=10&lmb=0&umb=10&llat=-30&ulat=-24&llon=24&ulon=30&lhd=0&uhd=1000&lts=-9999&uts=9999&lpe1=0&upe1=90&lpe2=0&upe2=90&list=4)

## Examining the input configuration files

Before running, make a clean backup copy of the baseline `DATA/` folder so you can restore it cleanly for Stage 3:

```bash
cp -r DATA DATA_baseline

```

Inspect the primary simulation and mesh parameter files:

```bash
# Your choice of text editor: nano / vim
vim DATA/Par_file
vim DATA/meshfem3D_files/Mesh_Par_file

```

> [!CAUTION]
> Do not modify the physics inputs (`CMTSOLUTION`, `STATIONS`, `interfaces.dat`, or `flat1-5.dat`), nor any simulation parameters other than MPI decomposition (`NPROC`, `NPROC_XI`, `NPROC_ETA`) during the baseline run!

These files control the main simulation components:

### Simulation and mesh parameters

* **MPI Domain Decomposition:** `NPROC_XI` and `NPROC_ETA` in `DATA/meshfem3D_files/Mesh_Par_file`, and `NPROC` in `DATA/Par_file` (must satisfy `NPROC_XI * NPROC_ETA = NPROC`).
* **Grid Resolution:** `NEX_XI` and `NEX_ETA` in `DATA/meshfem3D_files/Mesh_Par_file` (and corresponding element ranges under `NREGIONS`).
* **Time Stepping:** Time step size `DT` and total number of time steps `NSTEP` in `DATA/Par_file` (**NB: These and the mesh resolution are the parameters you will scale up in Stage 3 after completing your visualisation**).
* **Source & Receivers:** Earthquake moment tensor and centroid location (from the GCMT catalogue) in `DATA/CMTSOLUTION`, and seismic recording stations in `DATA/STATIONS`.

### Simulation outputs

When `MOVIE_SURFACE = .true.` and `CREATE_SHAKEMAP = .true.` are enabled in `DATA/Par_file`, the solver writes parallel HDF5 datasets and XDMF metadata descriptors into `OUTPUT_FILES/`:

* `seismograms.h5`: Synthetic three-component velocity/displacement waveforms at each station.
* `movie_surface.h5` & `movie_surface.xmf`: Time-evolving surface wavefield snapshots for 2D/3D visualisation.
* `shakemap.h5` & `shakemap.xmf`: Peak ground motion distribution across the domain surface.
* `output_mesher.txt`, `output_generate_databases.txt`, `output_solver.txt`: Execution logs and stability diagnostics.

## Running the Baseline Benchmark

Create the required output and MPI database directories, link or copy your compiled `bin/` executables into the run directory, and execute the three-stage workflow using `mpirun` (matching `-np <N>` to your configured `NPROC`):

```bash
mkdir -p OUTPUT_FILES DATABASES_MPI
time ( mpirun -np <N> ./bin/xmeshfem3D && \
       mpirun -np <N> ./bin/xgenerate_databases && \
       mpirun -np <N> ./bin/xspecfem3D )

```

You are required to complete all `7700` time steps of the baseline simulation unmodified (aside from `NPROC` settings) and retain `seismograms.h5` and `output_*.txt` from `OUTPUT_FILES/` for submission.

# Benchmark Visualisation

You will now visually inspect the propagation of the seismic surface wave across the Orkney region using [ParaView](https://www.paraview.org/).

> [!IMPORTANT]
> Decide whether you will run ParaView locally on your laptop (after transferring `OUTPUT_FILES/movie_surface.*` and `orkney_map_clean.png`) or directly on a compute/login node over SSH X11 forwarding or Client-Server mode.

## Install ParaView

Follow the instructions [here](https://gitlab.kitware.com/paraview/paraview) to build from source (or install a precompiled binary release for your workstation), paying close attention to dependencies:

```bash
git clone --recursive https://gitlab.kitware.com/paraview/paraview.git
mkdir paraview_build
cd paraview_build
cmake -GNinja -DPARAVIEW_USE_PYTHON=ON -DPARAVIEW_USE_MPI=ON -DVTK_SMP_IMPLEMENTATION_TYPE=TBB -DCMAKE_BUILD_TYPE=Release ../paraview
ninja

```

### Configure SSH X11 Forwarding (if running remotely)

* Install `xorg-server` and `xorg-xauth`, and
* Ensure your SSH server is configured for `X11Forwarding`.

Start ParaView by executing its binary:

```bash
bin/paraview

```

## Visualising Results

Generate an animation of the surface wave propagating over the georeferenced Orkney base map. Remember to click `Apply` after configuring each step in ParaView:

1. **Load the surface wavefield:** Ensure `movie_surface.xmf` and `movie_surface.h5` are in the same directory, then open the XDMF metadata file using the **XDMF Reader** (not `Xdmf3Reader`):
`File` → `Open` → `movie_surface.xmf` → select **XDMF Reader** → `Apply`
2. **Configure flat map colouring:** Because the model surface is flat, display wave amplitude as colour across the plane rather than warping terrain elevation. Select the wavefield component in the colouring drop-down menu and adjust the colour map / opacity so the underlying map remains visible.
3. **Georeference and place the base map:** Import `orkney_map_clean.png` and map/transform its bounds to match the EPSG:32735 (UTM 35S, metres) coordinates of the simulation domain (`W 429731`, `E 528929`, `S 6982352`, `N 7082200`).
4. **Plot the stations and epicentre:** Extract the station coordinates from `DATA/STATIONS` and the epicentre coordinates from `DATA/CMTSOLUTION` (the GCMT centroid location, converted to UTM 35S), and mark them on the map:

    | Name | X (UTM 35S Easting) | Y (UTM 35S Northing) |
    | --- | --- | --- |
    | ORKN | `<x>` | `<y>` |
    | KLER | `<x>` | `<y>` |
    | STIL | `<x>` | `<y>` |
    | POTC | `<x>` | `<y>` |
    | VILJ | `<x>` | `<y>` |
    | EPICENTRE (GCMT centroid) | `<x>` | `<y>` |

5. **Record and present the animation:** Export the time-evolution animation as an `.mp4` file (`File` → `Save Animation`) and call one of the ISC members to view the live playback of your visualisation.

    Look at this LA example of how your surface visualisation should look (from the [SPECFEM3D Graphics Documentation](https://specfem3d.readthedocs.io/en/latest/11_graphics/#movie-surface-and-shakemaps)):

    <p align="center"><img alt="Los Angeles SPECFEM3D Surface Wave Visualisation Example" src="./images/movie_surf_3.jpg" width="600" /></p>

# Benchmark Optimisation — Heavy Run 

Scale up the mesh resolution and tune the execution performance of your benchmark to minimise total solver runtime.

Restore a clean copy of the baseline `DATA` directory before applying the heavy configuration edits:

```bash
rm -rf DATA
cp -r DATA_baseline DATA

```

Edit `DATA/Par_file` and `DATA/meshfem3D_files/Mesh_Par_file` using the exact values below (retaining your optimal `NPROC`, `NPROC_XI`, and `NPROC_ETA` decomposition):

| File | Key | Baseline | Heavy |
| --- | --- | --- | --- |
| `DATA/Par_file` | `NSTEP` | `7700` | `6000` |
| `DATA/Par_file` | `DT` | `0.0055` | `0.00275` |
| `DATA/Par_file` | `MOVIE_SURFACE` | `.true.` | `.false.` |
| `DATA/Par_file` | `CREATE_SHAKEMAP` | `.true.` | `.false.` |
| `DATA/meshfem3D_files/Mesh_Par_file` | `NEX_XI` | `144` | `288` |
| `DATA/meshfem3D_files/Mesh_Par_file` | `NEX_ETA` | `96` | `192` |

In `DATA/meshfem3D_files/Mesh_Par_file`, also update the five region definitions under `NREGIONS` to match the doubled horizontal element counts while preserving the vertical layer bounds (last three numbers on each line):

```text
1  288  1  192   1   5  5
1  288  1  192   6  11  4
1  288  1  192  12  19  3
1  288  1  192  20  33  2
1  288  1  192  34  38  1

```

> [!CAUTION]
> Do not try to visualise the heavy run output (`MOVIE_SURFACE` and `CREATE_SHAKEMAP` must remain `.false.`), and do not alter `interfaces.dat`, `flat1-5.dat`, `CMTSOLUTION`, or `STATIONS`.

Because the spectral-element mesh dimensions have changed, clean the previous outputs and regenerate the mesh and MPI databases before timing the solver:

```bash
rm -rf OUTPUT_FILES DATABASES_MPI
mkdir -p OUTPUT_FILES DATABASES_MPI
mpirun -np <N> ./bin/xmeshfem3D
mpirun -np <N> ./bin/xgenerate_databases

```

> [!IMPORTANT]
> Before launching `xspecfem3D`, inspect `OUTPUT_FILES/output_generate_databases.txt` and verify that the **Maximum suggested time step** is approximately `3.6e-3` s so that `DT = 0.00275` remains strictly below the CFL stability limit.

Run and time the heavy solver execution:

```bash
time mpirun -np <N> ./bin/xspecfem3D

```

Retain `seismograms.h5` and `output_*.txt` from `OUTPUT_FILES/` for your final submission.

# Required Submission

You are required to submit:

1. A `README.md` file documenting your compilers, MPI implementation, HDF5 version, build process, compiler flags, `Par_file` / `Mesh_Par_file` decomposition parameters, and exact `mpirun` commands.
2. Your build and compilation scripts, along with your compiled binaries (`xmeshfem3D`, `xgenerate_databases`, `xspecfem3D`).
3. Baseline run outputs: `seismograms.h5` and `output_*.txt`.
4. An `.mp4` animation recording of your Stage 2 ParaView surface visualisation.
5. Heavy run outputs: `seismograms.h5` and `output_*.txt`.

This benchmark will be scored and evaluated according to:

1. Baseline run (7700 steps) [2%]
2. Visualisation [4%]
3. Heavy run (6000 steps, refined mesh) [4%]