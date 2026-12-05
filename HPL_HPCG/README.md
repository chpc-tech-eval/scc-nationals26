Synthetic benchmarks: HPL and HPCG
===================
This part of the competition has two benchmarks:

| Benchmark | Weight |
|-----------|--------|
| HPL (High Performance Linpack) | 7% |
| HPCG (High Performance Conjugate Gradients) | 7% |

HPL tests how fast your cluster can do dense floating point maths. HPCG tests memory and network behaviour, which is closer to what real applications do. HPL usually gives a big number and HPCG gives a small one. That's normal, so don't compare them with each other.

You must build and run each benchmark **twice**:

1. **Open-source build:** GCC, an open-source MPI (OpenMPI or MPICH) and an open-source maths library (OpenBLAS, BLIS, FFTW and so on).
2. **Vendor build:** Intel oneAPI HPC Toolkit (compilers, Intel MPI, MKL) on Intel systems, or the AMD equivalent (AOCC, AOCL) on AMD systems.

## Rules

Read these before you start. If something is not covered here, ask us before you run it, not after.

### Valid versions

- **HPL:** version 2.3 or newer, double precision (FP64) only.
- **HPCG:** version 3.1 or newer.
- **Not allowed:** mixed-precision or AI versions of either benchmark. That includes HPL-MxP / HPL-AI and any HPCG variant that drops below FP64. Only the standard double precision versions count.

### Builds and binaries

- You can build from source, or use a prebuilt or vendor-optimised binary (for example the Intel MKL Linpack binary, or an optimised HPCG from a vendor or from the HPCG website). This applies to both HPL and HPCG.
- If you use a binary you didn't build yourself, the README must say where it came from, the version, and how you got it (download link or package name).
- The binary must still be standard double precision and must still print its own validation result.
- Every result must be run by your team, on the competition hardware, during the competition. Numbers from other machines or from earlier runs don't count.

### Valid results

- **HPL:** the run only counts if the residual check says `PASSED`. A fast run that fails the check scores zero.
- **HPCG:** the run only counts if the output says the result is `VALID`. Minimum run time: 1800 s.
- You can do as many runs as you want. Submit your **best valid run** for each build. Tell us which run it is.
- Any run that crashes, hangs or fails validation is not a result. 

### Scoring

- Each benchmark is worth 7%.
- Your HPL result is Rmax in GFLOPS from the output file.
- Your HPCG result is the GFLOP/s rating from the final summary.

## HPL

### Getting the source

```bash
wget https://www.netlib.org/benchmark/hpl/hpl-2.3.tar.gz
tar xzf hpl-2.3.tar.gz
cd hpl-2.3
```

### Checking the result

Look at the end of the output. You need to see `PASSED` next to the residual checks. The GFLOPS number is on the line with your N, NB, P and Q.


## HPCG

### Getting the source

```bash
wget https://hpcg-benchmark.org/downloads/hpcg-3.1.tar.gz
tar xzf hpcg-3.1.tar.gz
```

Or from GitHub:

```bash
git clone https://github.com/hpcg-benchmark/hpcg/
```

Prebuilt and vendor-optimised versions are allowed. See the rules above.

## Submission

Submit one folder per benchmark. Each folder must have:

1. `README.md` listing the compiler, MPI, maths library and benchmark versions you used, plus the exact commands you ran. For any binary you didn't build, say where it came from.
2. The `Makefile` or setup file you used (or your build script, if you built another way).
3. The input file: `HPL.dat` or `hpcg.dat`.
4. The output file from your best valid run.
5. The executable binary you used for that run.