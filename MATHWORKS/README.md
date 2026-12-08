MATLAB
======

[MATLAB](https://www.mathworks.com/products/matlab.html) _(**MAT**rix **LAB**oratory)_ is a proprietary multi-paradigm programming language and numeric computing environment developed by [MathWorks](https://www.mathworks.com/). MATLAB allows matrix manipulations, plotting of functions and data, implementation of algorithms, creation of user interfaces, and interfacing with programs written in other languages.

This project forms part of the CHPC Student Cluster Competition, where participants will apply parallel computing techniques in the MATLAB environment to speed up their code execution.

# Installation Instructions

Team Captains have been provided with the URL, Activation Key and Licensing information required to download, install and activate their MATLAB deployments.

1. Use the link provided to navigate to the MATLAB CHPC Workshop Workspace, and log in or create a MathWorks account to link your account with the provided license. You do **not** need to download the installer from this page; you will use MATLAB Package Manager (`mpm`) on your head node.

1. Install all of the [dependencies](https://github.com/mathworks-ref-arch/container-images/tree/main/matlab-deps) required to run MATLAB for your operating system.

1. Configure X11 forwarding on your head node (`X11Forwarding yes` in `/etc/ssh/sshd_config`, install `xauth`, reload `sshd`) and connect with `ssh -X` if you want to use the MATLAB GUI.

## Install MATLAB and Associated Toolboxes

1. On your **head node**, download `mpm` and make it executable:
   ```
   wget https://www.mathworks.com/mpm/glnxa64/mpm
   chmod +x mpm
   ```
1. From the [mpm-input-files](https://github.com/mathworks-ref-arch/matlab-dockerfile/tree/main/mpm-input-files) folder, download the input file for the MATLAB release you have been licensed for.
1. In the downloaded file, uncomment the lines for the following products:
   * MATLAB
   * **Aerospace Toolbox** (required for this challenge)
   * **Statistics and Machine Learning Toolbox** (required: `generateSatellites` uses it)
   * Parallel Computing Toolbox
   * MATLAB Parallel Server (for the bonus challenge)
1. Install the products using the input file:
   ```
   ./mpm install --inputfile=/path/to/file/mpm_input_<release>.txt
   ```

> [!WARNING]
> You are **STRONGLY** advised to install MATLAB to a local, non-shared location. This ensures the license is correctly installed and configured on each node in your cluster.

> [!IMPORTANT]
> Without **Aerospace Toolbox**, `skyPosition` will fail with an "Undefined function" error for `propagateOrbit`.

## Activate your license

1. The activation client is typically located here:
   ```
   /usr/local/MATLAB/R20XXy/bin/glnxa64/MathWorksProductAuthorizer.sh
   ```
1. Log into your MathWorks account, select the license provided to you, confirm the activation information and click "Finish".

   > [!WARNING]
   > For the license to appear in your MATLAB account, you may need to link it to your account first at https://www.mathworks.com/licensecenter

# Running MATLAB

### Running the Benchmark via GUI
```bash
<PATH_TO_MATLAB>/bin/matlab
```
Once the GUI opens:
```MATLAB
cd <PATH_TO_MATLAB_SCRIPTS>
runBenchmark(1e4)
```

### Running the Benchmark via Command Line
```bash
<MATLAB_BINARY_PATH> -nodisplay -nosplash -batch "cd('<PATH_TO_SCRIPTS>'); runBenchmark(<SIZE>);"
```
Obtain a baseline run for reference on your cluster using a problem size of 1e4.

# Background

The number of satellites in orbit has been growing rapidly with a recent FCC approval for 1 million new SpaceX satellites. Satellites bring great benefits, but the sunlight they reflect is a growing problem for astronomy. A bright satellite crossing a telescope's field of view leaves a streak across the image that can ruin an observation or damage sensitive sensors.

The South African Astronomical Observatory's station at Sutherland, in the Northern Cape Karoo, hosts the Southern African Large Telescope (SALT). Astronomers there study everything from binary stars to the evolution of galaxies. Sutherland was chosen for its dark skies, which is exactly why bright satellites are such a problem.

<p align="center">
  <img src="images/salt_milky_way.png" alt="The Southern African Large Telescope (SALT) at Sutherland under the Milky Way" width="450"><br>
  <sub>Image: South African Astronomical Observatory (SAAO), via <a href="https://spaceinafrica.com/2026/02/26/south-africas-salt-to-collaborate-with-rubin-observatory-to-advance-time-domain-astronomy/">Space in Africa</a></sub>
</p>

# Challenge

For every satellite, we care about two things:

1. Whether the satellite appears in the part of the sky above Sutherland that the telescope is looking at
2. How bright its streak would be, as a score from 0 to 1

Given a large batch of satellites, screen each one to decide whether it would contaminate tonight's observation. You must optimise and parallelise the baseline MATLAB implementation to maximise throughput (**satellites screened per second**), **without changing any of the results**.

You do **not** need to understand orbital mechanics. MATLAB's Aerospace Toolbox does the orbit and sky-position calculations for you, inside a helper function you are provided with. Your job is to edit the code that calls it, and checks the results, as fast as possible.

Optimise and parallelise the following function to maximise throughput:
```
checkSkyContamination_serial()
```

To run a parallel version, save a copy of your optimised code as `checkSkyContamination_parallel.m` (the function name inside the file must match: `checkSkyContamination_parallel`). Then, in `runBenchmark.m`, comment out the SERIAL block and uncomment the PARALLEL block, which starts the parallel pool and calls your parallel function.

Run a benchmark test for your optimised function by running:
```
runBenchmark(1e4)
```
1e4 is the number of satellites to be screened. This is a baseline amount - you can set it higher for further testing. Your final submission must use a problem size of at least 1e5 (see **Deliverables**). The random seed is fixed in `runBenchmark.m`, so the same problem size always generates the same satellites and gives identical results across repeated runs. A different problem size gives a different set of satellites.

## Files

| File | Are you allowed to edit it | What it does |
| :--- | :--- | :--- |
| `checkSkyContamination_serial.m` | **Yes. This is what you optimise.** | Applies the screening rules to every satellite |
| `checkSkyContamination_parallel.m` | **Yes. You create it** (a copy of your optimised code) | Your parallel version, called by the PARALLEL block in `runBenchmark.m` |
| `runBenchmark.m` | Only to switch from the SERIAL block to the PARALLEL block and set up your parallel pool there (see Rules) | Generates satellites, times the screening and prints the results |
| `generateSatellites.m` | No | Creates a table of N random satellites |
| `skyPosition.m` | No (you must call it) | Works out where satellites appear in Sutherland's sky |
| `streakScore.m` | No (you must call it) | Scores how bright a satellite's streak would be |

You may read `skyPosition.m` and `streakScore.m` to see what they do, but you must not edit them.

## The satellite data

`generateSatellites(N)` returns a table with one row per satellite:

| Column | Units | Meaning |
| :--- | :--- | :--- |
| `ID` | - | Satellite number |
| `AltitudeKm` | km | Height of the orbit above the Earth |
| `Inclination` | degrees | Tilt of the orbit relative to the equator |
| `RAAN` | degrees | Which way the tilted orbit faces around the Earth |
| `TrueAnomaly` | degrees | Where along its orbit the satellite is at midnight |
| `SizeM` | m | Physical size of the satellite |

## The helper functions

```matlab
[az, el, rangeKm] = skyPosition(altitudeKm, inclination, raan, trueAnomaly)
```
Returns where satellites appear in the sky above Sutherland at the observation time (22:00 SAST, 1 December 2026).
* Inputs: scalars, or column vectors of equal length (one row per satellite)
* Outputs: `az` azimuth (compass direction, degrees), `el` elevation (degrees above the horizon), `rangeKm` distance to the satellite (km). Same size as the inputs.

```matlab
score = streakScore(sizeM, rangeKm, el)
```
Returns how bright a satellite's streak would be, from 0 (invisible) to 1 (very bright).
* Inputs: scalars, or column vectors of equal length (one row per satellite)
* Output: `score`, same size as the inputs

## Screening rules

The screening rules are already included in the code and the overarching logic must not be modified.

Rules are checked in the order listed; a satellite gets the reason code of the first rule it fails.

The engine will discard a satellite if:
- Altitude < 200 km: the orbit is decaying and the satellite is re-entering (reason code: `DECAYED`)
- Inclination < 20°: the orbit never gets far enough south to be seen from Sutherland (`NO_COVERAGE`)
- Altitude < 500 km: at this time of night the satellite is in Earth's shadow and reflects no sunlight (`IN_SHADOW`)
- Elevation < 15°: too low in the sky for the telescope (`BELOW_HORIZON`)
- Azimuth more than 15° from 240°, or elevation more than 15° from 50°: outside the camera's field of view (`OUTSIDE_FIELD`)
- If score > 0.5, the satellite ruins the observation (reason code: `RUINS_OBSERVATION`)
- Otherwise, the streak is too faint to matter (`TOO_FAINT`)

## Rules

* You must call `skyPosition` and `streakScore` to get satellite positions and streak scores. Do not reimplement or approximate them.
* Do not modify `generateSatellites`, the helper functions, the screening parameters or the random seed.
* In `runBenchmark.m` you may only:
  * comment out the SERIAL block and uncomment the PARALLEL block, and
  * set up your parallel pool inside the PARALLEL block (for example, choose the number of workers). The pool must start there, before the timer (`tic`) starts.

  Do not change anything else in `runBenchmark.m`, including the timing, the seed and the printed output.
* Do not store, cache or precompute results between runs. Every timed run must screen the satellites from scratch.
* Your results must be identical to the baseline (see **Correctness** below).

# Correctness

Speed only counts if the answers are right. The benchmark prints how many satellites received each reason code. For a given problem size, your counts must **exactly match** the counts produced by the unmodified baseline code. Submissions that do not match score zero for throughput.

# Deliverables

Teams are required to submit their optimised source code and a log of their highest performing run. **The submitted run must use a problem size of at least 1e5** (100,000 satellites); runs below this will not be scored. The 1e4 run is only for your baseline reference. You are encouraged to experiment with different problem sizes to saturate your cluster's resources and achieve the highest possible throughput.

| Item | Description | Scoring Criteria |
| :--- | :--- | :--- |
| **Source Code** | All modified `.m` files required to run your solution. | Code must execute without errors and follow the Rules. |
| **Run Log** | The console output from your best run demonstrating the achieved throughput. | Problem size must be at least 1e5. Reason-code counts must match the reference. Runs must be repeatable; you may be asked to repeat them as proof. |
| **Visualisation** (bonus) | An image (`.png`) or video (for example `.mp4`) of your visualisation. | Optional. Extra points for teams who submit one (see **Bonus: Visualisation**). |

### Required Output Format
All submissions (Run Logs) must strictly follow the format below. The `Throughput` value will be used for grading, and the `Reason codes` line will be used to check correctness. Submit this either as a screenshot or a txt file.

```text
Generating [PROBLEM SIZE] satellite records...
Running screening engine...
Elapsed: [TIME] s, Throughput: [THROUGHPUT] satellites/s, Ruining: [COUNT] ([PERCENT]%)
Reason codes: DECAYED=[n] NO_COVERAGE=[n] IN_SHADOW=[n] BELOW_HORIZON=[n] OUTSIDE_FIELD=[n] TOO_FAINT=[n] RUINS_OBSERVATION=[n]
```

When running in parallel, MATLAB also prints its own messages while starting the pool (for example `Starting parallel pool (parpool) ...` and `Connected to parallel pool with N workers.`). These extra lines are allowed. The four lines above must still appear exactly as printed by `runBenchmark.m`.

# Bonus Challenges

## Bonus: Distributed Computing

The default challenge is optimising the code. Extra points will be allocated to teams who run the challenge across all of their nodes, by configuring their cluster so that MATLAB can offload computations from the Head Node to the Compute Nodes using **MATLAB Parallel Server**.

## Bonus: Visualisation

A good visual is a great way to show what your code is doing. A few extra points will be given to teams who produce a visualisation of the satellites they have screened, for example with:
* `skyplot` or `polarscatter`: the sky above Sutherland, with satellites coloured by reason code and the camera's field of view marked.
* `satelliteScenario` and `satelliteScenarioViewer`: an animated 3D globe of the satellites' orbits and the telescope.
* `geoscatter` or `geoglobe`: where the satellites are over the Earth.

You can also build your own. Submit it as an image (`.png`) or a video (for example `.mp4`). Keep visualisation code out of the timed benchmark.

# Understanding the Underlying Theory and Assumptions

None of this is needed for the competition. It is here if you are curious.

Every satellite moves in a circular orbit. Its altitude sets how high it is and how fast it moves. Its inclination sets how far north and south it travels: a satellite with a 5° inclination stays near the equator and never gets as far south as Sutherland (32°S). RAAN and true anomaly together say where on its orbit the satellite is.

**`skyPosition`** makes two Aerospace Toolbox calls:
1. `propagateOrbit` moves each satellite along its orbit from midnight UTC to the observation time, 20:00 UTC (22:00 SAST), using simple two-body physics.
2. `eci2aer` converts that position in space into what an observer at Sutherland would see: azimuth (compass direction), elevation (degrees above the horizon) and range (distance). It accounts for the Earth having rotated since midnight.

**`streakScore`** works like a weighted checklist. Bigger satellites, closer satellites and satellites higher in the sky all look brighter. Each factor is scaled to between 0 and 1, and the score is a weighted sum (50% size, 30% closeness, 20% elevation).

**Simplifications made:** Three things are deliberately made simpler here. Whether a satellite is in Earth's shadow really depends on where it is relative to the Sun, not just its altitude. A real camera's field of view is not a simple box in azimuth and elevation. Real satellite brightness also depends on the satellite's shape, surface and angle to the Sun. These simplifications keep the challenge focused on computing performance and optimisation.
