# WRF

WRF (the Weather Research and Forecasting model) is an open-source weather simulation code. It is used to forecast things like storms, rainfall, wind and temperature, and it is run by universities, national weather services and researchers all over the world. It is written mostly in Fortran, with some C for I/O and build tooling, and has been developed for decades, led by NCAR in the United States.

The simulation splits the atmosphere into a 3D grid of boxes and steps forward in time, updating the wind, temperature, pressure and moisture in every box. It does this again, thousands of times. That is a lot of data moving through the CPU. Performance depends on how well your system uses memory bandwidth, how the grid is split across cores and nodes, and how well the nodes talk to each other. WRF runs on multi-core processors and clusters using MPI, OpenMP, or both at once (WRF calls these `dmpar`, `smpar` and `dm+sm`).

### What is a "domain decomposition"?

A weather grid is too big for one core, so WRF cuts it into rectangular *patches* and gives one patch to each MPI rank. Each rank updates its own patch, then swaps a thin strip of boundary cells (the halo) with its neighbours before the next step. More patches means more ranks share the work but more halo traffic. Fewer, larger patches means less halo traffic but each rank has more to do. The *shape* of the patches matters too: a long thin patch has more boundary per unit of interior than a square one. Finding the sweet spot for your hardware is a big part of tuning WRF.

Inside each patch there is a second level of splitting. WRF cuts a patch into *tiles*, which is how it hands work to OpenMP threads and keeps the working set small enough to sit in cache. Decomposition is about patches across ranks; tiling is about tiles within a patch. Both are set in the namelist. You will want to understand both.

Note: WRF has two things people mix up. The *model* (`wrf.exe`) is what we benchmark. The *WRF Preprocessing System* (WPS) is a separate toolchain for preparing real-world input data, and you will not need it in this challenge. The inputs will be provided already prepared.

Links:

- Website: https://www2.mmm.ucar.edu/wrf/users/
- Official GitHub repository: https://github.com/wrf-model/WRF
- Read up on the project: the README in the GitHub repo, the User's Guide linked from the website, and NCAR's own benchmark pages (search "WRF benchmark cases"). The benchmark pages are worth a careful read: they describe how NCAR times and validates WRF, and that is close to how we will do it.

# WRF Challenge

### Getting started:

You'll need a Linux environment, Fortran and C compilers, an MPI library, and NetCDF installed. Basic familiarity with editing a namelist file helps, but you don't need to know any meteorology so do not worry!

### The challenge in short
You will build WRF, prove the build works with a small test, and then make two real weather simulations run as fast as you can without changing the answer.
 
- **Benchmark 1** is a 12-hour simulation over the continental United States on a 12 km grid. It is big enough to be interesting and small enough to rerun often, so it is the one to learn on.
- **Benchmark 2** is an idealized thunderstorm (a supercell) on a very large grid that you set up yourself. It needs no input data, but it is big enough to keep a small cluster busy for an hour or more. This is the heavyweight.
 
For both, you must show that your output is still correct, and produce a picture of it.

---

### Marking
 
The WRF challenge is worth **10%** of the overall mark, split as follows:
 
| Component | Weight |
|---|---|
| Benchmark 1 | 3% |
| Benchmark 2 | 3% |
| Visualisation for Benchmark 1 | 1% |
| Visualisation for Benchmark 2 | 1% |
| Technical documentation | 2% |
| **Total** | **10%** |
 
What is assessed in each part:
 
- **Benchmarks (3% each).** A complete run whose output passes the correctness check, and how fast it ran. A run that fails the correctness check earns no marks for that benchmark, however fast it is. Marks for speed are awarded **[to be decided: relative to other teams, or against a baseline time]**.
- **Visualisations (1% each).** A clear, labelled figure made from the output of your best run, and the script that produced it.
- **Technical documentation (2%).** Build instructions that someone else could follow to reproduce your result, including the versions you used, a record of what you changed to improve performance and why, and what you tried that did not work.
 
---
 

## 1. Tested configuration

WRF has been built and tested with the versions below. You may use others like different compilers and modules, mix and match to squeeze that optimal perfomance. This is just a base line so that if something breaks, this is the combination known to work so you are welcome lol.

| Component      | Version                                         |
| -------------- | ----------------------------------------------- |
| WRF            | v4.7.1 (use this tag, not `master` or v4.8.0) |
| GCC / gfortran | 15.2                                            |
| Open MPI       | 4.1.8                                           |
| HDF5           | 1.14.6 (serial)                                 |
| NetCDF-C       | 4.9.3                                           |
| NetCDF-Fortran | 4.6.2                                           |

Also needed: `make`, `m4`, `csh` (from `tcsh`), `perl`, and the zlib development headers.

## 2. Build the toolchain and WRF
 
> **A word of warning before you start.** What follows are the instructions we used to build WRF, but one or two things in them have been deliberately broken. Finding out which, and fixing them, is part of the challenge. Welcome to the Hunger Games of debugging, and may the odds be ever in your favour!
 
**Libraries.** Build these in this order, all with the same compiler, into one install prefix:
 
1. zlib (only if your system does not already provide it)
2. HDF5 (serial)
3. NetCDF-Fortran
4. NetCDF-C
 
WRF needs NetCDF with NetCDF-4 (HDF5) support, and its `configure` script finds NetCDF through the `NETCDF` environment variable, so both NetCDF libraries must be reachable from that one location..

---

## 3. Actually Building WRF

**WRF.** Download the v4.7.1 source and run `configure`:
 
```bash
wget https://github.com/wrf-model/WRF/archive/refs/tags/v4.7.1.tar.gz
tar xzf v4.7.1.tar.gz
cd WRF-4.7.1
./configure
```

At the `configure` menu choose **GNU (gfortran/gcc) with `(dmpar)`** (option 34 in the v4.7.1 menu), then nesting option **1** (basic). Then compile the real-data case:

```bash
./compile -j <num_of_procs> em_real > compile.log 2>&1
ls -l main/*.exe
```

The build takes roughly 25 minutes. A good build produces `wrf.exe`, `real.exe`, `ndown.exe` and `tc.exe` in `main/`. If any are missing, find the first real error in `compile.log` (not the last lines).

---

## 4. Check your build

Before touching the benchmarks, prove the build works with a small idealised storm that needs no input data. WRF builds only one case per source tree (compiling a second case replaces the first one's executables), so do this in a separate copy:

```bash
cd ..
cp -r WRF WRF-ideal
cd WRF-ideal
./clean -a
./configure                      # same options as before
./compile em_quarter_ss > compile.log 2>&1
 
cd test/em_quarter_ss
<launch ideal.exe, then launch wrf.exe with MPI>
tail -3 rsl.error.0000
```

You pass when the last lines of `rsl.error.0000` contain:

```
wrf: SUCCESS COMPLETE WRF
```

and a `wrfout_d01_*` file exists. Keep the `rsl.error.0000` output: you will submit it.

If something fails, the `rsl.error.*` files (one per rank) are where WRF explains itself.

---

## 5. Benchmark 1: CONUS 12 km

**What it is.** A 12-hour simulation (2019-11-26 12:00 to 2019-11-27 00:00 UTC) over the continental United States, on a 425 x 300 grid with 72-second time steps, which is 600 steps. The input data has already been prepared for you.
 
**Get the input.** The case comes from NCAR's benchmark page (https://www2.mmm.ucar.edu/wrf/site/benchmark_cases.html) and is about 3 GB. Make sure you have several GB of free disk space, because the run writes output and a restart file next to it.
 
```bash
wget https://www2.mmm.ucar.edu/wrf/users/benchmark/v44/v4.4_bench_conus12km.tar.gz
tar xzf v4.4_bench_conus12km.tar.gz
cd v4.4_bench_conus12km
cat README
```
 
The tarball contains the input (`wrfinput_d01`, `wrfbdy_d01`), two namelists, reference output files made by NCAR with GNU and Intel builds (the files ending in `.gnu` and `.ifort`), a comparison script (`diffwrf.py`) and sample plots. Read the README.
 
**This benchmark uses the full 12-hour run.** The file `namelist.input` is set up for it. Ignore `namelist.input.restart`, which is for a separate 1-hour restart run.

Just a note: 
The 12 hours is simulated weather time, not the time the run takes. The model steps through 12 hours of weather in 72-second steps, which is 600 steps. How long that takes on the computer depends on the hardware and how well it's tuned. So do not be alarmed. 

**Run it.** Add WRF's run-time files from your build to this directory without overwriting the case's own files, then launch:
 
```bash
cp -rLn <path-to-your-WRF>/run/* .
<launch wrf.exe with MPI>
```
 
To use more than one node, MPI has to be told which nodes to use, and every node must be able to see this directory.
 
When the run finishes, `rsl.error.0000` should end with `SUCCESS COMPLETE WRF`, and there will be new `wrfout_d01_*` files.
 
**Measure it.** Your result is the total wall-clock time of the run, and the mean time per step:
 
```bash
time mpirun -np <ranks> ./wrf.exe
grep 'Timing for main' rsl.out.0000 | tail -n +2 | awk '{s+=$9;n++} END {print s/n, "s/step over", n, "steps"}'
```
 
Lower is better. NCAR's own run is a baseline: the same `grep` on `rsl.out.0000.gnu` gives its time per step (it used 144 processes on 4 nodes).
 
**Check it is still correct.** A fast run that gives the wrong answer scores nothing. Compare your final output with NCAR's GNU reference:
 
```bash
python diffwrf.py wrfout_d01_2019-11-27_00:00:00.gnu wrfout_d01_2019-11-27_00:00:00
```
 
`diffwrf.py` needs Python with `netCDF4`, `numpy`, `scipy` and `matplotlib`. It also saves one PNG per variable in the current directory, which overwrites the sample images shipped with the case, so copy those somewhere first. The README shows a sample of what the output looks like: the averages should be about zero, and the standard deviations should be no larger than the ones in the README's table.
 
**Visualise it.** The script `viz.py` is provided with the challenge files in the /scripts folder. It reads a `wrfout` file and plots accumulated rainfall next to 10 m wind speed for the last time in the file:
 
```bash
python viz.py wrfout_d01_2019-11-27_00:00:00
```
 
It writes `conus12km.png`. Compare it with the sample `RAINNC.png` and `W.png` in the case directory. You may use any other plotting tool or variables if you prefer.
 
**Things you can tune** (and should read about): the number of MPI ranks, the shape of the decomposition, tiling, `dmpar` against `dm+sm` builds, compiler optimisation flags, I/O settings, and how ranks are pinned to cores.
 
**Rules.**
- You may change: compiler flags, MPI and OpenMP settings, decomposition, tiling, process pinning, I/O settings, and the build configuration.
- You may not change: the grid, the time step, the simulated period, or the physics options. Your output must stay consistent with the reference output.
 
---
 
## 6. Benchmark 2: Scaled supercell
 
**What it is.** The same kind of idealized thunderstorm you ran in Section 4 (just a supercell, the `em_quarter_ss` case), on a much bigger grid. There is no input data to download: you make the case bigger by editing the namelist. At the size set below it has 657 x 657 columns and 41 levels at 125 m spacing, about 18 million grid cells, and it simulates two hours with 0.75-second steps, which is 9,600 steps. It is sized to fit in the memory of a small cluster, and to take about an hour or more to run. How long it takes on your hardware depends on how well you have tuned it.
 
**Set it up.** Reuse the `WRF-ideal` build from Section 4 and make a fresh run directory from its test case:
 
```bash
cp -rL WRF-ideal/test/em_quarter_ss supercell
cd supercell
rm -f rsl.* wrfout_* wrfinput_d01
```
 
Then edit `namelist.input`. For the lists that have several values (one per domain), change only the first value:
 
| Setting | Section | Value |
|---|---|---|
| `run_minutes` | `&time_control` | 120 |
| `e_we` and `e_sn` | `&domains` | 657 |
| `dx` and `dy` | `&domains` | 125 |
| `time_step` | `&domains` | 0 |
| `time_step_fract_num` | `&domains` | 3 |
| `time_step_fract_den` | `&domains` | 4 |
 
Leave everything else as it is. Check your edits before you run anything, because a setting that does not take is easy to miss.
 
**Run it.** `ideal.exe` runs on a single process and builds the whole grid in one go, so run it on a node with plenty of free memory. Then launch WRF across as many nodes as you need; every node must be able to see this directory.
 
```bash
./ideal.exe
<launch wrf.exe with MPI>
```
 
The run writes a history frame every 30 minutes, and each frame is large at this size, so check your free disk space first.
 
**Measure it.** Exactly as in Benchmark 1: total wall-clock time, and mean time per step (there will be 9,600 steps).
 
**Check it is still correct.** The script `compare.py` is provided with the challenge files. It prints how much your output differs from the reference for the main fields:
 
```bash
python compare.py <reference-file> wrfout_d01_0001-01-01_00:00:00
```
 
The averages should be about zero, and the standard deviations must stay within a reasonable range, so do not worry about perfectly matching the output but the closer the better
 
**Visualise it.** The script `vizqss.py` is provided with the challenge files:
 
```bash
python vizqss.py wrfout_d01_0001-01-01_00:00:00
```
 
It writes `supercell.png`: a map of the strongest updraft and a map of peak rain at the end of the run.
 
**Rules.** The same as Benchmark 1. In particular, do not change the grid, the time step or the simulated time, since those define the benchmark.
 
---
 
## 7. Submission 
Your submission is one archive per team containing:
 
1. **Build record**
   - `configure.wrf` and `compile.log` from your `em_real` build
   - the compiler, MPI and library versions you used
 
2. **Build check**
   - the last 20 lines of `rsl.error.0000` from the `em_quarter_ss` test, showing `SUCCESS COMPLETE WRF`
 
3. **For each benchmark**
   - the `namelist.input` and the exact `mpirun` command for your best run
   - `rsl.out.0000` from that run, and the total wall-clock time
   - the correctness output (`diffwrf.py` for Benchmark 1, `compare.py` for Benchmark 2)
   - the image from `viz.py` (Benchmark 1) or `vizqss.py` (Benchmark 2), and your working copy of the script
 
4. **Technical documentation**
   - a short write-up covering how to reproduce your build, what you changed to improve performance and why, and what you tried that did not work (including what was broken in the instructions and how you fixed it)
 
Your results must be reproducible from what you submit. If we cannot rerun your best configuration from your archive, it will not be counted.
GOOD LUCK!!!
