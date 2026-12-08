# ECsim

ECsim-X is an open-source plasma physics code. It simulates how charged particles (electrons and ions) move under the electric and magnetic fields they create themselves, such as in magnetic reconnection, plasma turbulence, and space and fusion plasmas. It is a Particle-In-Cell (PIC) code: the plasma is represented by a very large number of simulated particles, and the electromagnetic fields are solved on a 3D grid. Each time step, particles pass their charge and current to the grid, the fields are solved, and the fields then push the particles. That repeats for thousands of steps.

The simulation box is cut into a 3D block of sub-boxes. The input file sets how many sub-boxes there are along each axis (XLEN, YLEN and ZLEN), and each MPI rank owns one sub-box with its grid cells and its particles. The number of ranks you launch must equal XLEN * YLEN * ZLEN. Ranks exchange boundary cells with their neighbours every step, and particles that cross into a neighbouring sub-box are handed over to it. How you shape and place this block of ranks on your hardware is a big part of tuning.

#### What is a "Particle-In-Cell" code?

Simulating every real particle in a plasma is impossible, so the code follows a smaller number of "macroparticles", each standing in for many real ones. The domain is split into a grid of cells. Particles move freely between grid points, but the forces on them are calculated on the grid, and their charge and current are collected back onto the grid. How many particles you put in each cell is a main knob: more particles give cleaner physics and much more work.

**Important Links:**

- Website: https://www.sciencedirect.com/science/article/abs/pii/S0021999117300128
- Official Github Repo: https://github.com/implicitPICcommunity/ECsim-X/tree/CPU
- Performance Analysis and Implementation: https://www.sciencedirect.com/science/article/abs/pii/S0010465518300924
- An interesting read but we will not be using GPU acceleration for this challenge (GPU Porting: https://www.sciencedirect.com/science/article/abs/pii/S0010465518300924)

### Getting Started

You'll need a Linux environment, C and C++ compilers, an MPI library, HDF5 and PETSc. This challenge is about how well you can build and tune a real scientific code on your own cluster, and not specifically about plasma physics. While having a strong understanding of how your application operates on a foundational level that is important, it is not the main focus here. A plasma simulation spends its time in several places: moving particles around, solving a big system of equations every step, passing messages between processes, and writing results to disk. Half the work is finding where your bottleneck is and the other is optimizing your cluster to its peak performance. Build your environment, measure initial outputs, start scaling, take notes of performance metrics and keep optimizing is the way to win.

## System Requirements

You can use an alternative but this combination is proven to work. Allow time for building the dependencies: they take far longer than ECsim-X itself. Get one working build first, then try optimising.

| Component      | Required by the repo                                  |
|----------------|-------------------------------------------------------|
| ECsim-X        | No specified version                                  |
| GCC compiler   | 15.2                                                  |
| MPI            | MPI >= 4.0 (Open MPI and MPICH tested by the authors) |
| HDF5           | >= 1.10.6                                             |
| H5hut          | >= 2.0.0                                              |
| PETSc          | >= 3.20.1                                             |
| CMake          | >= 2.8.5                                              |
| OpenBLAS       | Used when building PETSc                              |

**Recommended setup:** Use LMOD to manage dependency versions and packages then compiling from source, but if you are going to compile them, create a dependencies folder within ECsim-X and use that for reference of the location of all dependencies.

> [!NOTE]
> - H5hut handles the HDF5 output and PETSc provides the field solver. The repo marks both as optional but recommended, and the build command below turns both on. Build the same way unless told otherwise.
> - Build HDF5, H5hut and PETSc with the same MPI and compiler that you use for ECsim-X.
> - Check out the recommended configurations for dependencies on the official repo.

## Build ECsim-X

```bash
git clone --branch CPU https://github.com/implicitPICcommunity/ECsim-X.git
cd ECsim-X
mkdir build
cd build
cmake -DIPIC_PETSC_SOLVER=ON -DIPIC_H5HUT_OUTPUT=ON -DH5HUT_HOME=${H5HUT_HOME} .. # use these flags specifically if you are using H5hut and PETSc
make -j
```

## Run ECsim-X

ECsim-X reads one input file (inputfile.inp) that describes the simulation: the box, the grid, the time step, the particles, and how the MPI ranks are laid out.

1. Create the output folder with a data subfolder — output files are written to data/ relative to where you run
```bash
pwd
cd ECsim-X/inputfiles/
mkdir -p ~/ecsim_run/data
cp inputfile.inp ~/ecsim_run/
cd ~/ecsim_run
ls
```

2. Run the code:
```bash
# try this simple case
time mpirun -n 1 /home/user/ECsim-X/build/ECsim two_stream.inp 2>&1 | tee run_np1.log

# Then try 4 ranks and keep scaling
time mpirun -n 4 --map-by core --bind-to core --report-bindings \
  /path/to/ECsim-X/build/ECsim two_stream.inp 2>&1 | tee run_np4.log
```
> [!Note]
> Where np = XLEN * YLEN * ZLEN, using the values set in inputfile.inp. If you launch the wrong number of ranks, the run will fail.

> [!TIP]
> What to look for in the input file:
> - the rank layout: XLEN, YLEN, ZLEN (Change the rank layout and the grid together: the grid usually has to divide evenly across the ranks.)
> - Check the layout (should say e.g 1, 1, 1): ` grep -E "^(XLEN|YLEN|ZLEN)" two_stream.inp `
> - The size of the box and how many grid cells it has in each direction
> - The time step and the number of steps (cycles)
> - How often to write output

# ECsim Challenge:

Plasma simulations are a good stress test for a cluster: every time step mixes heavy particle computation, a large linear solve, constant message passing and periodic disk writes. In this challenge you will run ECsim-X test cases on your own cluster, find out where the time goes, and tune your setup to make them run faster without changing the physics. You are judged on how well you measure, optimise and problem-solve bottlenecks.

### The three test cases:
1. two_stream.inp 
2. DoubleGEM.inp
3. CFI.inp

## Rules
- Use the same input, grid, particle count and number of steps for every run of a case when you change rank counts. Only `XLEN`, `YLEN`, `ZLEN` and `mpirun -np` may change, and the grid must still divide evenly across the ranks.
- Results must match the reference output, so do not change the physics settings.
- Use the same timing method for every run and say which one you used.
- Keep all output files and logs. We will check them against reference results.
- Document everything you change, this is most useful to practice before the time (compiler flags, build options, binding, environment variables).

## What to investigate

1. **Where the time goes:** the split between particle work, the PETSc field solve, communication and writing output.
2. **Rank layout:** how long-and-thin versus cube-shaped layouts change speed at the same rank count.
3. **Binding and placement:** how ranks are spread across nodes and sockets, and what binding does to speed.
4. **PETSc build:** whether it was built with optimised flags, and with which BLAS.

### Results Table

Use this table example template log results for all input cases and and as the template for submitting your final results in a .md file.

| MPI Processes | Initialization (s) | Moments Gathering (s) | Field Calculation (s) | Particle Mover (s) | Writing (s) | Total Runtime (s) |
|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| E.g 8 core (2x2x2) | 0.193162 | ...| ... | ... | ... | 1292.54 |
| E.g 32 cores (2x4x4) |  |  |  |  |  |  |

## Submission requirements (**Documentation should be in ONE .md file**)

1. A .md file listing the versions of everything you used, for example:
   - extra points for mentioning what configuration flags you used for you dependencies
```bash
OpenMPI: 5.0
GCC: 15.2
CMake: 3.31.8
HDF5:
H5hut:
PETSc:
OpenBLAS:
```

2. The results tables for all cases.
2. **The output logs from your final runs of all 3 test cases in a readable file type (e.g txt)**

### Calculations:

- Speedup = runtime at 1 rank / runtime at N ranks
- Parallel efficiency (%) = speedup / N * 100


