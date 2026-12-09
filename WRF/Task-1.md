# WRF Task 1: CONUS 12 km

Read [WRF.md](WRF.md) first. It covers building WRF, the build check, how the challenge is marked and what goes in your submission archive. This file covers Task 1 only.

Task 1 is worth **3%**, plus **1%** for its visualisation. 

## What it is

A 12-hour simulation (2019-11-26 12:00 to 2019-11-27 00:00 UTC) over the continental United States, on a 425 x 300 grid with 72-second time steps, which is 600 steps. The input data has already been prepared for you.

## Get the input

The case comes from NCAR's benchmark page (https://www2.mmm.ucar.edu/wrf/site/benchmark_cases.html) and is about 3 GB. Make sure you have several GB of free disk space, because the run writes output and a restart file next to it.

```bash
wget https://www2.mmm.ucar.edu/wrf/users/benchmark/v44/v4.4_bench_conus12km.tar.gz
tar xzf v4.4_bench_conus12km.tar.gz
cd v4.4_bench_conus12km
cat README
```

The tarball contains the input (`wrfinput_d01`, `wrfbdy_d01`), two namelists, reference output files made by NCAR with GNU and Intel builds (the files ending in `.gnu` and `.ifort`), a comparison script (`diffwrf.py`) and sample plots. Read the README.

**This task uses the full 12-hour run.** The file `namelist.input` is set up for it. Ignore `namelist.input.restart`, which is for a separate 1-hour restart run.

Just a note:
The 12 hours is simulated weather time, not the time the run takes. The model steps through 12 hours of weather in 72-second steps, which is 600 steps. How long that takes on the computer depends on the hardware and how well it's tuned. So do not be alarmed.

## Run it

Add WRF's run-time files from your build to this directory without overwriting the case's own files, then launch:

```bash
cp -rLn <path-to-your-WRF>/run/* .
<launch wrf.exe with MPI>
```

To use more than one node, MPI has to be told which nodes to use, and every node must be able to see this directory.

When the run finishes, `rsl.error.0000` should end with `SUCCESS COMPLETE WRF`, and there will be new `wrfout_d01_*` files.

## Measure it

Your result is the total wall-clock time of the run, and the mean time per step:

```bash
time mpirun -np <ranks> ./wrf.exe
grep 'Timing for main' rsl.out.0000 | tail -n +2 | awk '{s+=$9;n++} END {print s/n, "s/step over", n, "steps"}'
```

Lower is better. NCAR's own run is a baseline: the same `grep` on `rsl.out.0000.gnu` gives its time per step (it used 144 processes on 4 nodes).


**Scaling study.** Benchmark 1 is also a scaling test. You must run it on a single node and across more than one node, and show how the time changes as you add nodes.
 
1. **Single-node run.** Use all the cores of one node and tune it as hard as you like. This is your baseline.
2. **Multi-node runs.** Repeat on every node count you can get ( i.e. 2 nodes and up to all of your nodes). You may re-tune for each node count: the best settings on one node are rarely the best on three.
3. **Repeat every configuration at least twice** and report the best, so one noisy run does not mislead you.
 
Each run overwrites the logs and output of the one before it. After every run, copy `rsl.out.0000` and `namelist.input` into a labelled folder (for example `run_2nodes_a`), and run the correctness check straight away on any run you plan to submit.
 
For each node count N, work out from your timings:
 
- **speedup** = (wall-clock time on 1 node) / (wall-clock time on N nodes)
- **efficiency** = speedup / N
 
Put your results in a table like this:
 
| Nodes | Ranks | Decomposition (`nproc_x` x `nproc_y`) | Wall-clock (s) | Mean s/step | Speedup | Efficiency |
|---|---|---|---|---|---|---|
| 1 | | | | | 1.0 | 100% |
| 2 | | | | | | |
 
Then plot speedup against the number of nodes, with the ideal straight line (speedup equal to N) for comparison. In your write-up, explain why your scaling is not perfect (halo exchange over the network, decomposition shape, I/O, memory bandwidth, or anything else you found) and what you did about it.
 
If you cannot get more than one node, scale across cores instead (for example 2, 4, 8 and 16 ranks) and say so in your write-up.

Include these findings in the technical documentation for the benchmark because you will be submitting one .md file. 


## Check it is still correct

A fast run that gives the wrong answer scores nothing. Compare your final output with NCAR's GNU reference:

```bash
python diffwrf.py wrfout_d01_2019-11-27_00:00:00.gnu wrfout_d01_2019-11-27_00:00:00
```

`diffwrf.py` needs Python with `netCDF4`, `numpy`, `scipy` and `matplotlib`. It also saves one PNG per variable in the current directory, which overwrites the sample images shipped with the case, so copy those somewhere first. The README shows a sample of what the output looks like: the averages should be about zero, and the standard deviations should be no larger than the ones in the README's table.

## Visualise it
Use **ParaView** to make a **moving visualisation** of your simulation: an animation of the weather changing over the 12 hours, not a single still picture.
 
- Show at least two fields, for example accumulated rainfall and 10 m wind speed, or others of your choice.
- Make it clear and labelled: what is shown, the units, the colour scale and the model time.
- An animation needs more than one output time. Make a separate run for it, with `history_interval` in `namelist.input` (in minutes) set so that a frame is written at least every hour. Every 30 minutes gives a smoother result. The frames are large, so check your free disk space.
- Do not use that run for your timings. Writing extra output slows the run down, so your timed runs should use your normal settings. The final output of the animation run should still pass the correctness check.
 

## Things you can tune

The number of MPI ranks, the shape of the decomposition, tiling, `dmpar` against `dm+sm` builds, compiler optimisation flags, I/O settings, and how ranks are pinned to cores. Read about them.

## Rules

- You may change: compiler flags, MPI and OpenMP settings, decomposition, tiling, process pinning, I/O settings, and the build configuration.
- You may not change: the grid, the time step, the simulated period, or the physics options. Your output must stay consistent with the reference output.

## Submission for Task 1

Put these in your team's submission archive (see [WRF.md](WRF.md), section 5):

- the `namelist.input` and the exact `mpirun` command for your best run (copy the contents of `namelist.input` and paste into a .txt file including your `mpirun` command)
- `rsl.out.0000` from that run, and the total wall-clock time (copy the contents of the file and paste into a .txt file)
- the correctness output from `diffwrf.py` (copy the contents of the file and paste into a .txt file)
- your Paraview visualisation.
- your scaling study results in the format above, including the speedup against N nodes plot (this should be in a .md file)
  
