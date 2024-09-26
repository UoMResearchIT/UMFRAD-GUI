<!--
SPDX-FileCopyrightText: 2024 University of Manchester

SPDX-License-Identifier: apache-2.0
-->

# Using Machine Learning to Produce Safe Teaching Datasets from Restricted Access Data (UMFRAD)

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

### Linux (Ubuntu)

Some additional packages may be required for Linux distributions to run the gui. To install the packages, run the following commands: 

```bash
sudo apt install libxkbcommon-x11-0 ffmpeg libsm6 libxext6
sudo apt install pyqt6-dev-tools
```
