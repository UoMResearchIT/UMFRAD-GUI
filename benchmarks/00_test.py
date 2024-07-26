#!/usr/bin/env python

# SPDX-FileCopyrightText: 2024 University of Manchester
#
# SPDX-License-Identifier: apache-2.0

# coding: utf-8

# Benchmark copied from the 00_test.ipynb notebook
# This runs a small test case to analyse bottelnecks in the code


## packages needed for the code
import pandas as pd
import numpy as np
from datetime import datetime
from sklearn import preprocessing
from sklearn.preprocessing import StandardScaler
import sys
import os

# Add the code directory to the Python path
sys.path.append(os.path.abspath(os.path.join('..', 'code')))

# the similarity, utility, risk functions
import EA_functions as ea
import EA_utility_risk_functions as urfuncs


var_dns = [[[51, 49, 50, 48],                       # AREAP  - values for each variable
            [56,61,65,52,53,71,64,62,50,70,55,51,54,60,66,67,68,69,59,57,58,63,72,73,74,76,75,79,77,78,80,81,
             82,83,87,84,85,86,88,91,89,93,90,95],  # AGE
            [2, 1],                                 # SEX
            [1, 2],                                 # ETHGROUP
            [2, 1],                                 # LTILL
            [1, 7, 2, 4, 6, 5, 3],                  # TENURE
            [1, 0]],                                # CARS
           ## Probability of each value for each variable 
           [[0.42364042711696054,0.22100819468587038,0.18375962254780234,0.17159175564936677],
            [0.03898683883784455,0.03700024832381425,0.03675192450956047,0.03575862925254532,0.03575862925254532,
             0.035510305438291534,0.03501365780978396,0.034765333995530175,0.034517010181276384,0.0342686863670226,
             0.03402036255276881,0.03327539111000745,0.033027067295753665,0.032778743481499874,0.03253041966724609,
             0.03178544822448473,0.03079215296746958,0.03079215296746958,0.03004718152470822,0.02905388626769307,
             0.028805562453439286,0.0285572386391855,0.025577352868140054,0.024832381425378695,0.022845790911348397,
             0.02259746709709461,0.022100819468587038,0.021355848025825675,0.020610876583064316,0.016886019369257512,
             0.014899428855227216,0.013906133598212068,0.011422895455674199,0.009932952570151478,0.006953066799106034,
             0.006704742984852247,0.006704742984852247,0.006208095356344674,0.003476533399553017,0.0022349143282840824,
             0.0019865905140302956,0.0017382666997765085,0.0017382666997765085,0.0014899428855227217],
            [0.5473056866153464, 0.4526943133846536],
            [0.9878321331015645, 0.01216786689843556],
            [0.6299975167618574, 0.37000248323814255],
            [0.3650360069530668,0.34864663521231687,0.2130618326297492,0.03575862925254532,0.020362552768810528,
             0.011671219269927986,0.005463123913583313],
            [0.5274397814750434, 0.47256021852495655]],
           ## Probability of each value for each variable using uniform distribution
           [[0.25, 0.25, 0.25, 0.25],
            [0.022727272727272728,0.022727272727272728,0.022727272727272728,0.022727272727272728,0.022727272727272728,
             0.022727272727272728,0.022727272727272728,0.022727272727272728,0.022727272727272728,0.022727272727272728,
             0.022727272727272728,0.022727272727272728,0.022727272727272728,0.022727272727272728,0.022727272727272728,
             0.022727272727272728,0.022727272727272728,0.022727272727272728,0.022727272727272728,0.022727272727272728,
             0.022727272727272728,0.022727272727272728,0.022727272727272728,0.022727272727272728,0.022727272727272728,
             0.022727272727272728,0.022727272727272728,0.022727272727272728,0.022727272727272728,0.022727272727272728,
             0.022727272727272728,0.022727272727272728,0.022727272727272728,0.022727272727272728,0.022727272727272728,
             0.022727272727272728,0.022727272727272728,0.022727272727272728,0.022727272727272728,0.022727272727272728,
             0.022727272727272728,0.022727272727272728,0.022727272727272728,0.022727272727272728],
            [0.5, 0.5],
            [0.5, 0.5],
            [0.5, 0.5],
            [0.14285714285714285,0.14285714285714285,0.14285714285714285,0.14285714285714285,0.14285714285714285,
             0.14285714285714285,0.14285714285714285],
            [0.5, 0.5]],
           ## Variable names
           ['AREAP', 'AGE', 'SEX', 'ETHGROUP', 'LTILL', 'TENURE', 'CARS'],
           ## Size of dataset
           4027]

outp1 = pd.read_csv('../data/output1_logreg.csv',index_col=0)
outp1.index.name = 'features'

# initial parameters and variables
population_size = 48                                                   # number of datasets
generations = 500                                                       # number of generations
job_num_cores = 1                                # number of cores to use in parallel processing (-2 is all but one)
job_max_nbytes = '10M'                            # By default this is '1M', but if it throws error change to larger
catcols = ['AREAP', 'SEX', 'ETHGROUP', 'LTILL', 'TENURE']              # categorical columns for preprocessing
numcols = []
ref_levels = ['AREAP_51','SEX_1','ETHGROUP_1','LTILL_2','TENURE_1']    # reference levels for regression
le = preprocessing.LabelEncoder()                                      # initialize
scaler = StandardScaler()                                              # initialize


##### No crossover, best as next gen
results_folder = '../results/'
os.makedirs(results_folder, exist_ok=True)

results_filename = results_folder+'test_mse.csv'
results_filename_ch = results_folder+'test_mse_ch.csv'
results_filename_diversity = results_folder+'test_mse_diversity.csv'
results_filename_diversity_coeffs = results_folder+'test_mse_diversity_coeffs.csv'
random_sd = 123  # random seed

# initialise population, store the scores in initial file
pop,scores = ea.setup_initial_pop(var_dns,population_size, initial_pop_dn='uniform',rand_seed=random_sd,
                                  filename=results_filename,output1=outp1,catvars=catcols, numvars=numcols,
                                  target="CARS", reflevels=ref_levels, le=le, scaler=scaler, errortype='mse',
                                  diversity_meas=False,joblib_num_cores=job_num_cores,
                                  joblib_max_nbytes=job_max_nbytes, verbose=False)


# initialise variables to store the 'best' dataframe across all generations
best_score = 100            # best score - choose very high to initialise
best_df = pop[0]            # dataset with best score
best_gen = 0                # generation with best score
m_rate=0.01   # constant mutation rate
for i in range(generations):
    pop, scores = ea.GA_parallel(pop=pop, scores_pop=scores, pop_size=population_size, source_distribution=var_dns,
                                 filename=results_filename, filename_ch=results_filename_ch,output1=outp1,
                                 catvars=catcols, numvars=numcols,target="CARS", reflevels=ref_levels, le=le, scaler=scaler, 
                                 errortype='mse',joblib_num_cores=-2, joblib_max_nbytes='10M', 
                                 cross_rate=0, cross_prob=None, mut_rate=m_rate, mut_dist='univariate',
                                 next_gen='best',verbose=True)  
        
    # store the "best" dataframe, from whichever generation. 
    if min(scores) < best_score:
        best_score = min(scores)
        best_df = pop[scores.index(best_score)]
        best_gen = i
    if min(scores) == 0:
        print('Dataset with minimum score found')

df = urfuncs.preprocess_cols(pop[0], catcols, numcols, le, scaler, drop_orig_col=True)
df = df.drop(ref_levels, axis=1)
df_coeffs = urfuncs.run_logreg(df, "CARS")
pd.concat([outp1, df_coeffs], axis=0)
