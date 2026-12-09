# WRF Task 2: KwaZulu-Natal floods, April 2022

Read [WRF.md](WRF.md) first. It covers building WRF, the build check, how the challenge is marked and what goes in your submission archive. This file covers Task 2 only.

Task 2 is worth **3%**, plus **1%** for its visualisation. It has two runs: a short **warm-up** for you to tune with, and a **full run**. Only the full run is scored.

## What the dataset is

I'm sure you all remember the 2022 KZN floods. On 11 and 12 April, a storm stalled over KwaZulu-Natal, causing more than 300 mm of rain in some areas in a single day. Durban flooded, and more than 400 people died. In this task, you will replay that storm using WRF, starting from the real state of the atmosphere on the morning of 11 April 2022. Once you have your results, you will visualise the storm using ParaView.

<p align="center">
  <img src="images/kzn-floods-2022.jpg" alt="Cars and trucks submerged in brown floodwater on a highway in KwaZulu-Natal, with traffic queued on the dry carriageway alongside" width="720">
  <br>
  <em>Flooding in KwaZulu-Natal, April 2022. Image: <a href="https://www.dailymaverick.co.za/article/2022-06-20-human-factors-not-just-the-climate-crisis-aggravated-kzn-floods-top-hydrology-researcher/">Daily Maverick</a>.</em>
</p>

You do not need to know any meteorology. The input data has already been prepared for you.

<p align="center">
  <img src="images/kzn-domain.png" alt="Map of the simulated area: eastern South Africa, Lesotho, Eswatini and southern Mozambique, with terrain height" width="620">
  <br>
  <em>The area you will simulate, with the height of the ground.</em>
</p>

| | |
|---|---|
| Model | WRF 4.7.1, `em_real`: the same build as Task 1 |
| Area | Eastern South Africa, Lesotho, Eswatini and southern Mozambique |
| Grid | 600 x 540 columns at 3 km, 44 layers (14.3 million cells) |
| Time step | 15 s |
| Start | 11 April 2022, 06:00 UTC (08:00 in South Africa) |
| Warm-up run | the first simulated hour (240 steps). Not scored |
| Full run | 8 simulated hours (1 920 steps), ending 11 April 2022, 14:00 UTC (16:00 in South Africa). Scored |
| Output | one complete history file every simulated hour: about 0.4 GB each with netCDF-4 compression, 1.3 GB without |
| Disk | about 15 GB for the full run, 3 GB for a warm-up run |
| Memory | test this and find out ;) |

Just a note: as in Task 1, "8 hours" is simulated weather time. The full run takes about an hour or more of real time, depending on your cluster and how well you tune it, and the warm-up takes several minutes. 

## Get the input

Your team captain collects the pack from the organisers' booth on the competition USB drive: `scc-wrf-kzn2022.tar.gz` and its fingerprint file `scc-wrf-kzn2022.tar.gz.sha256`. Unpack it and make sure that each of your nodes can see it:

```bash
sha256sum -c scc-wrf-kzn2022.tar.gz.sha256
tar xzf scc-wrf-kzn2022.tar.gz
cd scc-wrf-kzn2022
sha256sum -c SHA256SUMS            # every line must say OK
cat README.md
```

The pack holds the two input files, ready-made rain-physics tables, a locked `namelist.input`, the run script `run_benchmark.sh`, the checker `check_result.py` and the organisers' reference answer. **Do not edit anything in the pack.** Everything you are allowed to tune is set from outside it.

The checker needs Python with `numpy` and `netCDF4`:

```bash
pip install numpy netCDF4
```

## Run it

Use your WRF 4.7.1 `em_real` build from [WRF.md](WRF.md). The pack's script sets up a clean run directory, starts WRF with your launch line, times it and checks the result.

**The warm-up.** Run this first, and as often as you like while you tune:

```bash
ulimit -s unlimited                # WRF needs a big stack. Set it on every node
WRF_DIR=/path/to/your/WRF LAUNCH="mpirun -np <ranks> --hostfile <hosts>" ./run_benchmark.sh warmup
```

The warm-up is exactly the first hour of the full run, with the same settings, so whatever makes the warm-up fastest is what you want for the full run. At the end, it prints your seconds per step and an estimate of how long the full run will take (for your convenience... you're welcome heehee).

**The full run.** When you are happy with your settings:

```bash
WRF_DIR=/path/to/your/WRF LAUNCH="mpirun -np <ranks> --hostfile <hosts>" ./run_benchmark.sh full
```

You steer the script with these settings, given on the command line as above or exported in your job script:

| Setting | What it is | If you leave it out |
|---|---|---|
| `WRF_DIR` | the folder of your WRF build | `$HOME/WRF` |
| `LAUNCH` | your whole MPI launch line, without `wrf.exe` | `mpirun -np 64` |
| `NAMELIST` | your own tuned copy of `namelist.input` | the pack's namelist |
| `RUN_DIR` | where the run happens. Every node must see it. It is wiped at the start of each run | `run_warmup` or `run_full` inside the pack |
| `PYTHON` | the Python that has `numpy` and `netCDF4` | `python3` |

To tune the namelist, copy `namelist.input` somewhere outside the pack, edit the lines marked `TEAM MAY CHANGE` in your copy, and point `NAMELIST` at it. If your launch line needs quotes inside it, put it in a small script and set `LAUNCH` to that script.

To follow a run while it is going: `tail -f <RUN_DIR>/rsl.out.0000`. Each `Timing for main` line is one 15-second step.

You will need to gain a good understanding of how this benchmark works and scales in order to tune your run as fast as possible. Task 1 should have helped you to do this.

### Struggling with the script? Run it like Task 1

You are welcome to skip `run_benchmark.sh` and run WRF yourself, the same way as in Task 1. Use a fresh folder for every run:

```bash
cd scc-wrf-kzn2022
mkdir my_run && cd my_run
cp -rL <path-to-your-WRF>/run/* .
cp ../namelist.input ../check_fields.txt ../inputs/wrfinput_d01 ../inputs/wrfbdy_d01 ../inputs/tables/* .
```

Run the two `cp` lines in that order: the second replaces WRF's example `namelist.input` with the pack's. Then, in this folder's `namelist.input`, set `run_hours = 1` for a warm-up or `run_hours = 8` for the full run, and make any `TEAM MAY CHANGE` edits. Launch it and time it:

```bash
ulimit -s unlimited                # on every node
time mpirun -np <ranks> ./wrf.exe
```

Then check the run yourself, from inside the folder, giving the checker the `real` seconds that `time` printed:

```bash
python3 ../check_result.py . --hours 1 --walltime <seconds>     # a warm-up
python3 ../check_result.py . --walltime <seconds>               # the full run
```

It prints `RESULT: PASS` or `RESULT: FAIL` and writes `benchmark_result.json`, exactly as it does at the end of the script. A full run that passes this way counts the same as one run with the script, and all the other rules still apply. If you forget `check_fields.txt`, WRF does not write `check_d01.nc` and the check fails. If you forget the tables, the run is valid but slower. In your submission, include the output of `time` in place of `walltime.txt`, `run_info.txt` and `wrf_launch.log`.

## Measure it

Your result is the wall-clock time of the full run, as measured by `run_benchmark.sh`: from the start of your launch line to its end, including start-up, reading the inputs and writing every history file. The script prints it and saves it in `walltime.txt` in the run directory. Lower is better (obviously, lol).

The script also prints your mean seconds per step and how much time was spent writing output. Use those to see where your time goes.

## Check it is still correct

A fast run that gives the wrong answer scores nothing. The checker runs automatically at the end of every warm-up and full run, and prints `RESULT: PASS` or `RESULT: FAIL`. It checks that:

1. WRF finished properly.
2. WRF's own log shows every 15-second step from the start to the end.
3. No locked setting changed. It reads `namelist.output`, which WRF writes itself, and the settings WRF stamps into its output files, not just your `namelist.input`.
4. There is one complete history file for every simulated hour.
5. Every hourly result is present and physically possible.
6. Temperature, humidity, pressure, wind and rain match the organisers' reference answer within tolerance.

Two correct builds never give identical numbers, and the tolerances allow for that. The checker prints how close you are to its limits (`closest to the limits: ... at N % of its limit`). Aggressive compiler flags push that number up; past 100 % the run fails. How far to push is your call, and you can measure it on warm-up runs.

To check a finished run again: `python3 check_result.py <run_dir> --hours 1` for a warm-up, or without `--hours` for a full run. The judges re-run the checker on your run directory from their own clean copy of the pack.

## Visualise it

Use [ParaView](https://www.paraview.org/), as in the SPECFEM3D task. WRF's history files do not tell ParaView where things are, so convert them first with [`wrf2vtk.py`](scripts/wrf2vtk.py), which is in this repository's `WRF/scripts` folder. It needs only `numpy` and `netCDF4`:

```bash
python3 wrf2vtk.py --out vtk <RUN_DIR>/wrfout_d01_*
```

It writes, into `vtk/`:

| File | What it is |
|---|---|
| `storm.pvd` | the 3D atmosphere, one frame per simulated hour: `qtotal_gkg` (all cloud and rain, g/kg), `qrain_gkg` (rain, g/kg) and `w` (vertical wind, m/s) |
| `surface.pvd` | the ground, one frame per hour: `terrain_m`, `rain_total_mm` (rain since the start of the run), `rain_1h_mm` (rain in the hour before), `landmask` and `wind10` (wind vectors 10 m above the ground) |
| `places.csv` | Durban and other towns as x, y, z points. Open it in ParaView and apply **Table To Points** |

Open the two `.pvd` files in ParaView to get a time slider. Coordinates are in km on the model's map, and heights are stretched 10 times so the storm is visible next to an 1 800 km wide map. Run `python3 wrf2vtk.py --help` for more fields and options.

Each hour makes a 3D file of about 340 MB. All 9 hourly files of the full run (06:00 to 14:00) come to about 3 GB. `--stride 2` keeps every second column and cuts that to under 1 GB, which is easier to move to a laptop. You can also run ParaView on your cluster, as in the SPECFEM3D task.

**What to hand in:**

- a 3D view of the storm over the terrain, for an hour you choose, with Durban marked. Say in a sentence why you chose that hour
- a map of the total rain over the full run
- on both: a title, colour bars with units, and the simulated date and time
- the ParaView state file (`.pvsm`) or Python trace that made them, and the exact `wrf2vtk.py` command you ran

An animation of the storm is welcome but not required.

## Things you can tune

The same build options as Task 1, plus:

- **Ranks and layout.** How many MPI ranks, how they are spread over your three nodes, and how they are pinned to cores.
- **The shape of the patches.** `nproc_x` and `nproc_y` decide how the map is cut up. WRF's inner loops run west to east.
- **Hybrid runs and tiles.** Fewer ranks with OpenMP threads each (a `dm+sm` build), and `numtiles` to cut each patch into pieces that fit in cache. With OpenMP, also set `OMP_STACKSIZE` (try `512M`).
- **Output.** A plain build stops every rank while one rank gathers and writes the whole history file, once every simulated hour. Parallel output libraries (`io_form_history` 11 for PnetCDF, 13 for parallel netCDF-4) and I/O quilting (`nio_tasks_per_group`, `nio_groups`) exist for this. So does a faster disk for `RUN_DIR`.
- **Memory.** WRF is held back by how fast memory feeds the cores more than by how many cores there are. Where each rank runs, and where its memory lives, matters.

Things that catch people out:

- WRF crashing in the first seconds: the stack limit was not raised on every node.
- `ThompMP: computing` in `rsl.out.0000`: your build could not read the pack's rain-physics tables and spends minutes working them out again. The result is still valid, just slower.
- `io_form_history` 11 and 13 need `nocolons = .true.`, because those libraries do not accept colons in file names.
- `PROBLEM: locked setting changed`: your namelist differs from the pack's on a line you may not change. Start again from a fresh copy.

## Rules

- You may change: compiler, compiler flags and libraries, MPI and OpenMP settings, process pinning, operating system, network and file system settings, where the run directory lives, and the namelist lines marked `TEAM MAY CHANGE`: `numtiles`, `nproc_x`, `nproc_y`, `io_form_history`, `io_form_input`, `io_form_boundary`, `nocolons`, `nio_tasks_per_group` and `nio_groups`. The other tile settings (`tile_sz_x`, `tile_sz_y`, `numtiles_x`, `numtiles_y`, `tile_strategy`, `numtiles_inc`) are also allowed, and so are `use_netcdf_classic`, `ncd_nofill`, `debug_level` and `io_form_restart`.
- You may not change: any other namelist setting, and you may not add settings. You may not change anything in the pack (the inputs, the tables, `check_fields.txt`, the run script, the checker or the reference), or the WRF version.
- **Output.** Every simulated hour WRF must write one complete history file, `wrfout_d01_<time>`, holding the whole grid, in netCDF (`io_form_history` 2, 11 or 13, with or without I/O quilting). Per-rank pieces (`io_form` 102) do not count.
- A run counts only if `run_benchmark.sh full` printed `RESULT: PASS`, and the judges' own check of your run directory agrees.

## Submission for Task 2

Put these in your team's submission archive (see [WRF.md](WRF.md), section 5):

- from the run directory of your full run: `benchmark_result.json`, `walltime.txt`, `run_info.txt`, `namelist.input`, `namelist.output`, `rsl.out.0000`, `rsl.error.0000`, `wrf_launch.log` and `check_d01.nc`
- your job script, the exact launch line, and any environment settings it relied on (for example `OMP_NUM_THREADS`)
- the WRF that made your full run:
  - a copy of its `wrf.exe`, the file itself and not a link (`run_benchmark.sh` puts only a link to your build in the run directory)
  - its fingerprint, taken straight after the full run: `sha256sum $(readlink -f <RUN_DIR>/wrf.exe)`
  - if it is a different build from the one in your build record ([WRF.md](WRF.md), section 5): its own `configure.wrf` and `compile.log`
- if you ran it through Slurm (or another scheduler): the job's output file (`slurm-<jobid>.out`) and the output of `sacct -j <jobid> -X -P -o JobID,JobName,Start,End,Elapsed,NNodes,NTasks,NodeList,State`
- the visualisation images, the ParaView state file or Python trace, and the `wrf2vtk.py` command you ran
- in your technical documentation: the warm-up times of the settings you tried, and what each one changed

Keep the whole run directory, history files included, exactly as it is until the judges have seen it: do not rename, copy over or touch its files. Build any later WRF in a new folder, not over the one that made your full run.

The judges may ask you to repeat your warm-up in front of them, with the `wrf.exe` and job script you submitted. Its time per step should match your full run's. And be prepared to answer some questions about your approach. 

Goodluck!
