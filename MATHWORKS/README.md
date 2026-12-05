# MathWorks Challenge

[MATLAB](https://www.mathworks.com/products/matlab.html) (short for **MAT**rix **LAB**oratory) is a proprietary, multi-paradigm programming language and numerical computing environment created by [MathWorks](https://www.mathworks.com/). It supports matrix operations, plotting of functions and data, algorithm development, user interface creation, and integration with programs written in other languages.

This challenge was created for the CHPC Student Cluster Competition. It tests your ability to use MATLAB's parallel computing tools to get the fastest possible execution time on your cluster hardware. The following instruction set has been adapted from CHPC's SCC 2025 Competition.

## The Challenge

Challenge details will be released soon.

## Getting MATLAB Access

> An activation key has been provided to all team captains. If you already have a university account with the required toolbox access, you are welcome to use your own.

### 1. Create a MathWorks account

1. Go to [mathworks.com](https://www.mathworks.com/) and click **Sign In**, then **Create a MathWorks Account**.
2. Enter your email address. Use your university email if you have one.
3. Fill in your details. When asked how you'll use MATLAB, choose **Academic** and **Student**.
4. Check your inbox for the verification email and click the link to confirm your account.

### 2. Link the competition license

1. While signed in, go to [mathworks.com/licensecenter/licenses/add](https://www.mathworks.com/licensecenter/licenses/add).
2. In the **License Number or Activation Key** box, enter the activation key the organisers gave you.
3. Click **Link License**.
4. Check that the license now appears in your [License Center](https://www.mathworks.com/licensecenter/licenses).

## Installing MATLAB

### 1. Install the dependencies

Install the packages that the MATLAB installer needs on **every node**. MathWorks publishes the official package list for each distribution in [matlab-deps/r2026a](https://github.com/mathworks-ref-arch/container-images/tree/main/matlab-deps/r2026a). Use the command for your package manager.

<details>
<summary><b>DNF</b> (RHEL, Rocky, Alma, CentOS Stream)</summary>

```bash
DEPS=ubi9   # use ubi8 on version 8
curl -fsSL https://raw.githubusercontent.com/mathworks-ref-arch/container-images/main/matlab-deps/r2026a/$DEPS/base-dependencies.txt \
  | xargs sudo dnf install -y
```

> **Note:** There is no list for version 10 yet, so use `ubi9`. If `dnf` says it can't find a package, run the command again with `--skip-broken` added after `-y` and check which packages it skipped.

</details>

<details>
<summary><b>APT</b> (Debian, Ubuntu)</summary>

```bash
DEPS=ubuntu24.04   # or ubuntu22.04, debian12, debian13
sudo apt-get update
curl -fsSL https://raw.githubusercontent.com/mathworks-ref-arch/container-images/main/matlab-deps/r2026a/$DEPS/base-dependencies.txt \
  | xargs sudo apt-get install -y --no-install-recommends
```

</details>

<details>
<summary><b>Pacman</b> (Arch)</summary>

MathWorks doesn't publish a list for Arch. These packages are the Arch equivalents of the official RHEL list:

```bash
sudo pacman -S --needed alsa-lib at-spi2-core cairo cups fontconfig fribidi \
  gcc-libs gdk-pixbuf2 glib2 glibc glibc-locales gst-plugins-base-libs gstreamer \
  gtk3 libcap libdrm libglvnd libice libsndfile libtirpc libtool libxcomposite \
  libxcrypt-compat libxcursor libxdamage libxfixes libxft libxinerama libxrandr \
  libxt libxtst libxxf86vm make mesa net-tools nspr nss numactl pam pango pixman \
  procps-ng rdma-core sudo systemd-libs unzip wget which zlib
```

</details>

### 2. Enable X11 forwarding on the head node

X11 forwarding lets you see the MATLAB graphical interface (GUI) from your workstation over the SSH connection. Complete these steps on your **head node**.

**a. Turn on `X11Forwarding`.** Edit `/etc/ssh/sshd_config` and set:

```ini
X11Forwarding yes
```

**b. Install `xauth`.**

|Package manager|Commands|
|:--|:--|
|DNF / YUM (RHEL, Rocky, Alma, CentOS Stream)|`sudo dnf update -y`  <br>`sudo dnf install xauth`|
|APT (Debian, Ubuntu)|`sudo apt update`  <br>`sudo apt install xauth`|
|Pacman (Arch)|`sudo pacman -Syu`  <br>`sudo pacman -S xorg-xauth`|

**c. Reload the SSH server configuration.**

```bash
sudo systemctl reload sshd
```

> **Note:** On Debian and Ubuntu the service may be named `ssh`. If the command above fails, use `sudo systemctl reload ssh`.

### 3. Connect with X11 forwarding

On your local workstation, open a new terminal and connect to the head node using the `-X` option to enable X11 forwarding:

```bash
ssh -X -i <PATH_TO_KEY> <USER>@<HEADNODE_IP>
```

> [!TIP]
> If the MATLAB GUI doesn't render properly or you see a lot of errors, connect with `-Y` instead. This enables trusted X11 forwarding (`ForwardX11Trusted`), which turns off the [X11 Security Extension](https://www.x.org/wiki/Development/Documentation/Security/) restrictions for your connection.

### 4. Install MATLAB and toolboxes

> [!WARNING]
> You are **strongly advised** to install MATLAB in a **local, non-shared location** on each node. This makes sure the license is installed and configured correctly on every node in your cluster.

Repeat these steps on **each node**.

1. Download the latest version of the MATLAB Package Manager (`mpm`) and make it executable:
    
    ```bash
    wget https://www.mathworks.com/mpm/glnxa64/mpm
    chmod +x mpm
    ```
    
2. Install the required products using **one** of the following options.
    

> [!NOTE]
> You don't have to use R2026a, but it's recommended because the challenge has been tested on this version.

#### Option A: Use an input file

1. Download the R2026a input file from the [mpm-input-files](https://github.com/mathworks-ref-arch/matlab-dockerfile/tree/main/mpm-input-files/R2026a) folder:
    
    ```bash
    wget https://raw.githubusercontent.com/mathworks-ref-arch/matlab-dockerfile/main/mpm-input-files/R2026a/mpm-input-r2026a.txt
    ```
    
2. Edit the file. Uncomment the following lines (remove the leading `#`), and fill in the install folder after `destinationFolder=`, which is blank in the downloaded file:
    
    ```text
    destinationFolder=/usr/local/MATLAB/R2026a
    product.MATLAB
    product.MATLAB_Coder
    product.MATLAB_Compiler
    product.MATLAB_Compiler_SDK
    product.Optimization_Toolbox
    product.Parallel_Computing_Toolbox
    product.Statistics_and_Machine_Learning_Toolbox
    product.Aerospace_Toolbox
    ```
    
3. Run the installation, giving the **full path** to the input file:
    
    ```bash
    sudo ./mpm install --inputfile=/full/path/to/mpm-input-r2026a.txt
    ```
    

#### Option B: Use a single command

Install the same products without an input file:

```bash
sudo ./mpm install \
  --release=R2026a \
  --destination=/usr/local/MATLAB/R2026a \
  --products MATLAB MATLAB_Coder MATLAB_Compiler MATLAB_Compiler_SDK \
             Optimization_Toolbox Parallel_Computing_Toolbox \
             Statistics_and_Machine_Learning_Toolbox Aerospace_Toolbox
```

### 5. Activate your license

1. Launch the MathWorks activation client:
    
    ```bash
    /usr/local/MATLAB/R2026a/bin/glnxa64/MathWorksProductAuthorizer.sh
    ```
    
2. In the activation client:
    
    1. Sign in to your MathWorks account.
    2. Select the license provided to you.
    3. Confirm the activation details.
    4. Click **Finish** to complete activation.

## Running MATLAB

You can run MATLAB in two ways. If the GUI works smoothly over SSH, you can use it. If the graphics are slow or don't work, run your code from the command line instead.

### Using the GUI

Connect with X11 forwarding (see [step 3](#3-connect-with-x11-forwarding)), then run:

```shell
<PATH_TO_MATLAB>/bin/matlab
```

For example, `/usr/local/MATLAB/R2026a/bin/matlab`.

### From the command line

To run a MATLAB script or function on a Linux machine without opening the desktop, use this command:

```shell
<MATLAB_BINARY_PATH> -nodisplay -batch "cd('<PATH_TO_SCRIPTS>'); <FUNCTION_NAME>(<ARGUMENTS>);"
```

Replace the placeholders:

| Placeholder            | Replace with                                              | Example                               |
| ---------------------- | --------------------------------------------------------- | ------------------------------------- |
| `<MATLAB_BINARY_PATH>` | Path to the MATLAB executable                             | `/usr/local/MATLAB/R2026a/bin/matlab` |
| `<PATH_TO_SCRIPTS>`    | Folder that contains your `.m` file                       | `/home/user/projects/analysis`        |
| `<FUNCTION_NAME>`      | Name of the script or function, without `.m`              | `myScript`                            |
| `<ARGUMENTS>`          | Inputs to the function, if any (leave empty for a script) | `1000, 'fast'`                        |

> [!TIP]
> `-batch` runs the command and then quits MATLAB. If the code throws an error, MATLAB exits with a non-zero status, so this works well in shell scripts and job schedulers.
