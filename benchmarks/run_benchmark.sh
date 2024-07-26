#!/bin/bash

# This is a Bash script to run the cProfile tool
# The profile results are saved to a file with a timestamp
# and the run time is extracted and saved to a benchmarking log

# Usage: In a Bash or GitBash shell, run:
# ./run_benchmark.sh "comment on run"

# The benchmark is run with 48 datasets for 500 generations
# and only one core to hopefully reduce variance across machines

# The log file contains the timestamp and total runtime as well 
# as the machine name, the git commit hash and any note/comment 
# passed as an argument to the script

# The profile results are not saved to GitHub but can be used locally to
# investigate the performance of the code nad suggest where to focus improvements.

git_commit_hash=$(git rev-parse --short HEAD)

for i in {1..5}
do
    echo ${i}
    current_time=$(date +"%Y-%m-%d_%H-%M-%S")

    # Run the benchmark
    python3 -m cProfile -s cumtime benchmark.py > profile_${current_time}.txt

    # Exrtact the run time from the first line of the profile results
    first_line=$(head -n 1 profile_${current_time}.txt)
    run_time=$(echo "$first_line" | grep -Eo "[0-9]+\.[0-9]+")

    # Save to benchmarking log
    # Timestamp, run time, machine name, comment passed from command line
    echo "$current_time, $run_time, $(hostname), $git_commit_hash, ${1}" >> benchmarking_log.csv

done