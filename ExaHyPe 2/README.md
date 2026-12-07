# ExaHyPE 2

ExaHyPE 2 is an open-source simulation engine for hyperbolic systems of
partial differential equations, built on the Peano framework. It targets
large-scale HPC systems and scales through a combination of MPI across
nodes and shared-memory multithreading within each node. The acoustic
point-explosion benchmark simulates a pressure wave propagating through a
uniform medium and evaluates the performance of ExaHyPE's finite-volume
and ADER-DG solvers while gauging computational resource utilization.

## Installation

The steps below cover the basics. For more detail, it is recommended to also read the [general installation instructions](https://hpcsoftware.pages.gitlab.lrz.de/Peano/de/dd9/page_installation_home.html).

## System Requirements

ExaHyPE 2 requires a functioning C++20 compiler, CMake, and OpenMPI for
multi-node runs. Below is a table of recommended minimum software
versions:

|Program|Version|Description|
|-|-|-|
|gcc|14|Higher version recommended (C++20 required)|
|cmake|3.20|Required for building the Peano core libraries|
|MPI|3.0|Required for multi-node computations (Benchmark 2)|
|Python|3.9|Required: generates the simulation, drives the build, converts output|
|vtk (pip)|9.x|Required for output conversion to VTK|


## Downloading the Source Code

ExaHyPE 2 ships as part of the Peano repository. Clone it with git and
check out the challenge pin:

```bash
git clone https://gitlab.lrz.de/hpcsoftware/Peano.git
cd Peano
git checkout 60103030c864c95eff55a3f8363b45bdef5bfeb9
pip3 install --user -r requirements.txt
```

Export the path and continue on!

```bash
export PYTHONPATH=$HOME/Peano/python:$PYTHONPATH
```

## Building and Deploying ExaHyPE 2

After downloading, build the Peano core libraries from the source directory. You may use either the autotools or the CMake build system.

### Option A: Autotools

```bash
libtoolize; aclocal; autoconf; autoheader; cp src/config.h.in .
automake --add-missing
./configure --enable-exahype --enable-blockstructured --enable-loadbalancing \
            --with-multithreading=omp
make -j <N>
```

### Option B: CMake

```bash
mkdir build
cd build
cmake .. -DENABLE_EXAHYPE=ON -DENABLE_BLOCKSTRUCTURED=ON \
         -DENABLE_LOADBALANCING=ON -DWITH_MULTITHREADING=omp \
         -DCMAKE_BUILD_TYPE=Release
make -j <N>
```

Before proceeding, verify that the libraries build cleanly and that your
benchmark executable links and runs correctly in the Verification step
below. Documenting your working toolchain is part of the submission.

## Verification

Run a test case to verify the installation. The acoustic point-explosion
application generates its own C++ glue code and Makefile when executed.
Build the generated application with `make`, then run it:

```bash
cd ../applications/exahype2/acoustic/point-explosion
python3 point-explosion.py
make -j <N>
OMP_NUM_THREADS=<num_threads> OMP_PLACES=cores ./Acoustic.Release
```

A successful run writes patch files into a `solution/` subdirectory and
terminates cleanly at the configured end time.

## Measuring RAM Usage and Run Time

Both benchmark tables ask for RAM usage per node and run time. Measure them as follows:

* **Run time:** use the wall-clock time of the run (the `Elapsed` field from `sacct`, or the time reported in the log).
* **RAM usage per node:** the peak resident memory summed over all ranks on that node. When running through SLURM, use:

```bash
sacct -j <jobid> --format=JobID,NTasks,MaxRSS,Elapsed
```

  `MaxRSS` is the peak per task (rank), so multiply it by the ranks per node (or sum the per-rank values). If `MaxRSS` is empty because job accounting is disabled on your cluster, wrap the executable in `/usr/bin/time -v` and read `Maximum resident set size` for each rank, or watch `RES` in `top` during time stepping.

State which method you used in your submission.

## Benchmark 1: Acoustic Point Explosion (single node)

The benchmark input is the `point-explosion.py` script in
`applications/exahype2/acoustic/point-explosion`. Configure the
simulation as follows and build the generated application:

```bash
python3 point-explosion.py --solver RusanovGlobalFixedFV \
        --dimensions 2 --end-time 3.0 \
        --min-depth 4 --amr-levels 0 --patch-size 16 \
        --number-of-snapshots 20
make -j <N>
```

Set the number of OMP threads:

```bash
export OMP_NUM_THREADS=<num_threads>
```

Run the benchmark in threaded mode:

```bash
OMP_NUM_THREADS=<CORES> OMP_PROC_BIND=close OMP_PLACES=cores \
  ./Acoustic.Release
```

Repeat the benchmark with different numbers of threads to study
performance scaling. Collect run times and analyze results across
different core counts; you should have no less than 5 sets of results.

Submit the log for your best result as well as the below:

|MPI Ranks|Ranks Per Node|Threads/Rank|RAM Usage Per Node|Run Time|
|-|-|-|-|-|
|1|1|4|???|???|
|1|1|8|???|???|
|etc...|...|...|...|...|

## Benchmark 2: ExaGRyPE: CCZ4 Gauge Wave on Two Nodes (MPI × OpenMP Hybrid)

For the second benchmark we slightly switch applications: **ExaGRyPE**, the
relativistic-astrophysics code shipped with ExaHyPE 2. It solves the
Einstein field equations in the CCZ4 formulation using a fourth-order
finite-difference (FD4) scheme with Runge–Kutta time stepping. The test
problem is the standard **gauge wave**, an analytical solution of the
Einstein equations in which a sinusoidal perturbation of the metric
propagates through a periodic three-dimensional domain. With 59 unknowns
per volume it is a far heavier workload per degree of freedom than the
acoustic benchmark, and it stresses the solver very differently with
respect to MPI rank placement and OpenMP threading.

The challenge runs on **two compute nodes with `<cores per node>` cores each**.
Your task is to find the hybrid MPI×OpenMP decomposition
that makes best use of both nodes. ExaHyPE 2 uses *enclave tasking*: fine
grid patches are updated inside OpenMP tasks, while the mesh traversal
and inter-patch (Riemann) work is driven per MPI rank. How well a given
rank/thread mix keeps all cores of a node busy and how fast the
simulation reaches the end time is for you to measure and analyse.

### Fresh download and build

Work from a clean checkout in a separate directory, so it does not collide with the
Benchmark 1 checkout. The benchmark is pinned to the same commit as Benchmark 1:

```bash
git clone https://gitlab.lrz.de/hpcsoftware/Peano.git Peano-Multinode
cd Peano-Multinode
git checkout 60103030c864c95eff55a3f8363b45bdef5bfeb9
pip3 install --user -r requirements.txt
```

### Build fixes

At this commit the ExaGRyPE CCZ4 solver does not compile out of the box in `fd4-rk1-dsl` or `fd4-rk1-dsl-enclave` mode on CPU-only builds. The cause is a handful of upstream bugs in the code generators and templates. Affected files include (but are not limited to):

* `ccz4.py`
* `rkfd/fd4/kernels.py`
* `SeparateSweeps.py`

Symptoms include generator errors, wrongly referenced or missing symbols and parameters, duplicated declarations, and GPU-only code compiled into CPU builds. Diagnose these from the generator and compiler output and fix them yourselves.

Teams that are still stuck can use `exagrype-build-fixes.zip`, a password-protected archive containing `exagrype-build-fixes.patch`. The password will be released on the **last day** of the competition. Once unlocked, apply the patch with:

```bash
unzip exagrype-build-fixes.zip
git apply exagrype-build-fixes.patch
```

Your submission must state whether you fixed the build yourselves or used the patch.

### Building the core libraries

Build the Peano core libraries with MPI, OpenMP and dynamic load
balancing enabled:

```bash
cmake -S . -B build -DENABLE_EXAHYPE=ON -DENABLE_BLOCKSTRUCTURED=ON \
      -DENABLE_LOADBALANCING=ON -DWITH_MULTITHREADING=omp -DWITH_MPI=ON \
      -DCMAKE_BUILD_TYPE=Release
cmake --build build -j <N>
```

### Generating the gauge-wave benchmark

The ExaGRyPE application generates its own C++ code and Makefile, then
compiles it. Point the generator at your core build and run:

```bash
cd applications/exahype2/ccz4
export PEANO_CMAKE_BUILD_DIR=$HOME/Peano-Multinode/build
export PYTHONPATH=$HOME/Peano-Multinode/python:$HOME/Peano-Multinode/src:$PYTHONPATH

python3 ccz4.py -s gauge -impl fd4-rk1-dsl-enclave \
        -maxh 0.05 -plt 0.1 \
        -exn benchmark2 -m release
```

This produces the executable `./peano4_benchmark2`. The simulation runs
to `t = 1.0` by default, which takes on the order of ten minutes and up.
The visualisation requires a longer run: add `-et 3.0` to the generation
command above (regeneration and recompilation are required, so plan ahead).

### Running on two nodes

Submit through SLURM. A template:

```bash
#!/bin/bash
#SBATCH --job-name=exagrype
#SBATCH --partition=<partition>
#SBATCH --nodes=2
#SBATCH --ntasks=<ranks>
#SBATCH --ntasks-per-node=<ranks_per_node>
#SBATCH --cpus-per-task=<threads_per_rank>
#SBATCH --output=exagrype-%j.log

module load gcc openmpi          # or your preferred equivalent
export OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK

mpirun -np $SLURM_NTASKS ./peano4_benchmark2
```

Everything else is up to you. Keep the total core budget fixed at 2 × `<cores per node>`
and experiment with the rank/thread decomposition: one fat rank per node
with many threads, several smaller ranks per node with few threads each,
or anything in between (including pure MPI). Monitor not only time to
solution but also how many cores of each node are actually busy during
time stepping (`ssh` onto a compute node and use `top`, or your site's
monitoring). Make sure the log ends with `terminated successfully`.

Repeat the benchmark with different rank/thread configurations to study
performance scaling. Collect run times and analyze results across
different configurations; you should have no less than 5 sets of results.
Below, C = `<cores per node>`:

|MPI Ranks|Ranks Per Node|Threads/Rank|RAM Usage Per Node|Run Time|
|-|-|-|-|-|
|2|1|C|???|???|
|4|2|C/2|???|???|
|8|4|C/4|???|???|
|etc...|...|...|...|...|

## Visualization

ExaHyPE 2 writes its output as Peano patch files. Convert them to VTK
format (`.vtu` files plus a `.pvd` collection) with the bundled Python
converter (Benchmark 1: `solution.peano-patch-file`; Benchmark 2:
`solution-CCZ4.peano-patch-file`):

```bash
python3 -m tarch.plotter.api.render solution.peano-patch-file \
        --filter-fine-grid --split-unknowns -j $(nproc)

python3 $HOME/Peano-Multinode/src/peano4/api/visualisation/render.py \
        solution-CCZ4.peano-patch-file -j $(nproc)
```

ParaView will be used for visualizing the wave propagation from the
`.pvd` collection. To produce a video of the simulation, use ParaView's
animation export (File → Save Animation) and save it as an MP4 video. You can either build a headless ParaView on your cluster and then start a pvserver or make use of ParaView on your local laptop.


## Submission

Submit the following:

* Your output log for your best result for both Benchmark 1 and Benchmark 2.
* The tables with the results from the performance scaling (no less than
5 configurations each).
* From the visualisation, an MP4 file for both
Benchmark 1 and Benchmark 2.
* Documentation of your slurm script or mpirun command, the toolchain you used, including all the
versions as well(compiler, build system, MPI, Python and any relevant
packages) and the flags required to make the build work.
* Bonus points will be awarded for a scaling plot for Benchmarks 1 and 2, produced with the shipped postprocessing tools (`python/exahype2/postprocessing/plot-scaling.py`).

Points will be deducted for any missing submission details.
