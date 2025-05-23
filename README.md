<!--
SPDX-FileCopyrightText: 2024 - 2025 University of Manchester

SPDX-License-Identifier: apache-2.0
-->

# GUI for Enhancing Data Accessibility and Security through Innovative Data Synthesis (EDASIDA) project

## Requirements

```
Python 3.7-3.11
Git
A Command Line Interface (CLI)
```

On windows, download and install Git from https://git-scm.com/downloads/win.

## GUI Development Setup

### 1. Clone the repo

To clone the [repository](https://github.com/UoMResearchIT/UMFRAD-GUI), click `<> Code` above the list of files on the GitHub page of this repo, and copy the URL under your choice of clone method (HTTPS / SSH Key / GitHub CLI). 

In the CLI (Git Bash / Terminal): \
`git clone --recursive <URL>`

Change into the repo directory for the following steps. \
`cd UMFRAD-GUI`

If the repository was not cloned recursively (i.e. the `UMFRAD` folder is empty), use the following command to fetch the submodule. \
`git submodule update --init --recursive`

### 2. Set up the development environment

#### Install the correct version of Python

The initial development was done using Python 3.11.10. If the version of Python 3 on your device is not between 3.7 and 3.11, a compatible version of Python must be installed and any commands starting with `python3` in the following steps must be replaced with the exact python version (e.g. `python3.11` instead of `python3`).  

##### Linux / WSL

`sudo add-apt-repository ppa:deadsnakes/ppa` \
`sudo apt update` \
`sudo apt install python3.11` \
`sudo apt install python3.11-venv`

##### Windows

Download from python.org or the Microsoft Store.

##### macOS

Install the XCode Command Line Tools: `xcode-select --install`
This currently installs Python 3.9.6, which is sufficient for this GUI.

#### Install packages

The packages will be installed in a virtual environment.

##### Linux / WSL

`python3 -m venv <virtual_environment_name>` \
`source <virtual_environment_name>/bin/activate` \
`python -m pip install -r requirements.core.txt` \
`python -m pip install -r requirements.dev.txt`

Some additional packages may be required for Linux distributions to run the gui. To install the packages, run the following commands: 

`sudo apt install libxkbcommon-x11-0 ffmpeg libsm6 libxext6` \
`sudo apt install pyqt6-dev-tools`

##### Windows

`python3 -m venv <virtual_environment_name>` \
`<virtual_environment_name>\Scripts\activate` \
`python -m pip install -r requirements.core.txt` \
`python -m pip install -r requirements.dev.txt`

##### macOS

`python3 -m venv <virtual_environment_name>` \
`source <virtual_environment_name>/bin/activate` \
`python -m pip install -r requirements.core.txt` \
`python -m pip install -r requirements.dev.txt`

### 3. Run the GUI

`python main.py`

### 4. Run the tests

Four different commands can use used to run the tests, with different level of detail in the outputs. The `unittest`'s output is more concise, whereas the `pytest`'s output contain more details and has better syntax. The commands starting with `coverage` will measure the coverage of the tests and generate a `.coverage` file.

- Using unittest (Python's built-in unit testing framework)
    `python -m unittest discover -s gui.use_case_1.tests -t . -v`
- Using unittest with coverage report:
    `coverage run -m unittest discover -s gui.use_case_1.tests -t . -v`
- Using pytest: 
    `pytest --pyargs gui -v`
- Using pytest with coverage report: 
    `coverage run -m pytest --pyargs gui -v`

To check the generated coverage report: \
`coverage report`

## During Development

### Pulling upstream changes from the project remote

Incorporate changes from a remote repository into the current branch:

`git pull`

The command above recursively fetches submodule changes, but does not update the submodules. If there are submodule changes, run the following command:

`git submodule update`

### Changing the commit that the submodule points to

To pull changes from a branch (e.g. `development`) in the submodule's remote repository, run the following commands:

`cd UMFRAD` \
`git pull origin <branch>`

OR

`git submodule foreach git pull origin <branch>`

## Application Packaging Instructions

### 1. Create a Personal Access Token (PAT)

On GitHub, navigate to Settings → Developer settings → Personal access tokens → Tokens (classic). Click the "Generate new token" dropdown and select "Generate new token (classic)". 

Enter a descriptive name in the "Note" field (e.g. UMFRAD), set a short expiration date and select "repo" scope. Click the "Generate token" button and copy the new token to your clipboard.

GitHub Docs: [Creating a personal access token (classic)](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens#creating-a-personal-access-token-classic)

### 2. Add PAT to action secrets

From the GitHub [repository](https://github.com/UoMResearchIT/UMFRAD-GUI), navigate to Settings → Security → Secrets and variables → Actions. Note that you have to be a repository admin to do this.

Click the "New repository secret" button to add a new secret. Enter `PAT` in the "Name" field and paste your PAT in the "Secret" field.

### 3. Run the `build-executable` action

From the GitHub repository, navigate to Actions → build-executable. Click the "Run workflow" dropdown, select a branch to use the workflow from, and click the "Run workflow" button to start the workflow run.

### 4. Cleanup

Remove your PAT from action secrets and delete the PAT.

# Enhancing Data Accessibility and Security through Innovative Data Synthesis (EDASIDA)

## Project background and aims

The project aims to develop a machine learning model that can generate synthetic data sets from summary statistics of restricted access data sets. The synthetic data will be used for teaching and testing and can be safely shared with students and researchers.

## Usage

The code takes an input of the descriptors of the restricted data set - these may be regression coefficients, probabilities of values, or other summary statistics. The code then generates synthetic data sets and scores them based on how well they match the descriptors original data set, giving each a mean square error (MSE). The best data sets are used as the parents, which are then mutated and crossed over to produce the next generation. This process is repeated until the required number of generations.

### How to install

To install the project, you need to clone the repository and install the dependencies. If you are running multiple Python projects it is good to keep your envirnments separate by creating a virtual environment:

```bash
python3 -m venv venv # Create a virtual environment
source venv/bin/activate # Activate the virtual environment
```

The prompt will then show `(venv)` to confirm that the environment is active. To install the dependencies, run the following command:

```bash
pip install -r requirements.txt
```

The Jupyter notebooks can then be run using the kernel `venv (Python 3)` which is the virtual environment.

### How to run

The Jupyter notebooks contain examples of how to run the code with different use cases and descriptions of the outputs.

The inputs are the summary statistics of the restricted access data sets. This can be regression coefficiants, probabilities of values, or other summary statistics.

The results of the code are the synthetic data sets, and the scores of the best data sets. The scores are based on how well the synthetic data sets match the summary statistics of the original data set.

Full details of the inputs and outputs can be found in [the documentation](docs/input-and-output.md).
