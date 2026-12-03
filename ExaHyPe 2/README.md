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

After downloading, build the Peano core libraries from the source
directory. You may use either the autotools or the CMake build system.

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

For Benchmark 2 you additionally need an MPI-enabled build. Repeat the
steps above in a second build directory (autotools: re-configure with
`--with-mpi=mpicxx` added; CMake: new directory e.g. `build-mpi/` with
`-DWITH_MPI=ON` added), or build the first time with these flags.

## Verification

Run a test case to verify the installation. The acoustic point-explosion
application generates its own C++ glue code and Makefile when executed:

```bash
cd ../applications/exahype2/acoustic/point-explosion
python3 point-explosion.py
OMP_NUM_THREADS=<num_threads> OMP_PROC_BIND=close OMP_PLACES=cores ./acoustic_release
```

A successful run writes patch files into a `solution/` subdirectory and
terminates cleanly at the configured end time.

## Benchmark 1: Acoustic Point Explosion (single node)

The benchmark input is the `point-explosion.py` script in
`applications/exahype2/acoustic/point-explosion`. Configure the
simulation as follows:

```bash
python3 point-explosion.py --solver RusanovGlobalFixedFV \
        --dimensions 2 --end-time 3.0 \
        --min-depth 4 --amr-levels 0 --patch-size 16 \
        --number-of-snapshots 20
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

## Benchmark 2: Larger System on Three Nodes (MPI)

Repeat the setup with a larger, three-dimensional problem to benchmark
ExaHyPE 2 in a higher-load scenario across three nodes. Configure the
input simulation as follows:

```bash
python3 point-explosion.py --solver RusanovGlobalAdaptiveFV \
        --dimensions 3 --end-time 5.0 \
        --min-depth 5 --amr-levels 2 --patch-size 16 \
        --number-of-snapshots 20
```

Create a hostfile listing your three nodes (one rank per node; each rank
threads internally via OpenMP):

```bash
cat > hostfile <<'EOF'
node1 slots=1
node2 slots=1
node3 slots=1
EOF
```

Run the benchmark with MPI (`-x` forwards the OpenMP settings to the
remote ranks):

```bash
mpirun --hostfile hostfile -np 3 \
        -x OMP_PLACES=cores -x OMP_NUM_THREADS=<num_threads> \
       ./Acoustic.Release 
```

Alternatively, if a SLURM scheduler is available, you may submit the
benchmark as a batch job instead of using a hostfile:

```bash
#!/bin/bash
#SBATCH --job-name=exahype2
#SBATCH --nodes=3
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=<num_threads>
#SBATCH --time=02:00:00
#SBATCH --output=mpi-output-%j.log

module load mpi/openmpi-x86_64
export OMP_NUM_THREADS=<num_threads>
export OMP_PLACES=cores

mpirun -np $SLURM_NTASKS ./Acoustic.Release
```
Add any other flags you think are necessary in your slurm script.
Submit with `sbatch run.sh` and monitor with `squeue`.

Repeat the benchmark with different rank/thread configurations to study
performance scaling. Collect run times and analyze results across
different configurations.

|MPI Ranks|Ranks Per Node|Threads/Rank|RAM Usage Per Node|Run Time|
|-|-|-|-|-|
|3|1|8|???|???|
|3|1|16|???|???|
|etc...|...|...|...|...|

## Visualization

ExaHyPE 2 writes its output as Peano patch files. Convert them to VTK
format (`.vtu` files plus a `.pvd` collection) with the bundled Python
converter:

```bash
python3 -m tarch.plotter.api.render solution.peano-patch-file \
        --filter-fine-grid --split-unknowns -j $(nproc)
```
ParaView will be used for visualizing the wave propagation from the
`.pvd` collection. To produce a video of the simulation, use ParaView's
animation export (File → Save Animation) and save it as an MP4 video. You can either build a headless ParaView on your cluster and then start a pyserver or make use of ParaView on your local laptop.


## Submission

Submit the following:

* Your output log for your best result for both Benchmark 1 and Benchmark 2.
* The tables with the results from the performance scaling (no less than
5 configurations each).
* From the visualisation, an MP4 video for both
Benchmark 1 and Benchmark 2.
* Documentation of your slurm script or mpirun command, the toolchain you used, including all the
versions as well(compiler, build system, MPI, Python and any relevant
packages) and the flags required to make the build work.
* Bonus points will be awarded for a scaling plot for benchmark 1 & 2 produced with the shipped postprocessing tools (`python/exahype2/postprocessing/plot-scaling.py`).

Points will be deducted for any missing submission details.
