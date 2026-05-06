<!--
SPDX-FileCopyrightText: 2024 - 2026 University of Manchester

SPDX-License-Identifier: apache-2.0
-->

# Input and output of the algorithm

## Input types

The original sensitive dataset is summarised in some way and those summaries are what we take as the inputs to this algorithm.

Necessary inputs are:

- The shape of the original dataset (number of rows and columns)
- The names of the columns and their data types
- The possible values of each column
- Some summary statistics of the original dataset - at least one is required.

TODO: the mandatory inputs should be checked and the user prompted if they are not present

Possible summary statistics are:

- List of column values and their frequencies
- Logistic regression with a certain target variable

TODO: Add any other possible summary statistics. The common ones should be easy to read in, custom ones may be supported with a custom function.

## Output results

The final output of this algorithm is a single dataset of the same shape as the original synthetic dataset that gives the closest match achieved to the summary statistics provided as input.
This is saved to ...

Other outputs available are:

- All the datasets in the initial, final or intermediate populations
- The diversity of the datasets in the initial, final or intermediate generations
- A log file showing the mean and minumum fitness of the population at each generation.

TODO: The optional outputs should be turned on and off by some setup parameter.