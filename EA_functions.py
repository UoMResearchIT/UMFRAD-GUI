# SPDX-FileCopyrightText: 2024 University of Manchester
#
# SPDX-License-Identifier: apache-2.0

## May 2024
## Functions for the EA for the teaching dataset where we would only have the distribution of the
## data and some regression coefficients
## Author: Claire Little

## v2 adds functions to increase diversity

## packages needed for the code
import pandas as pd
import numpy as np
import random
from numpy.random import randint, rand
from random import sample
from datetime import datetime
import csv
from joblib import Parallel, delayed
import os
import itertools
from operator import add
from collections import Counter
import EA_utility_risk_functions_v2 as urfuncs



###############################################################################################################
## This will replace missing NA values (dependent on data type) in a pandas dataframe. 
## Input dataframe, returns dataframe. 
## Modify as required - Missing categorical are replaced with 'blank', numeric with -99
def replace_missing(dataset):
    # get a dictionary of the different data types
    types = dataset.dtypes.to_dict()
    # replace object or categorical NAs with 'blank', and numerical with -99
    for col_nam, typ in types.items():
        if (typ == 'O' or typ == 'c'):
            dataset[col_nam] = dataset[col_nam].fillna('blank')
        if (typ == 'float64' or typ == 'int64'):
            dataset[col_nam] = dataset[col_nam].fillna(-99)
    return(dataset)


###############################################################################################################
## Generate a "random" pandas dataframe the same size and shape as the original dataframe. Assumes NA values
## have been replaced with a suitable value (e.g. -999)
## By default the type is "univariate" - this will sample from the univariate distribution of each variable. 
## If the type is set to "uniform", it samples from the uniform distribution.
## If the type is set to "noise", it samples from uniform distribution of 100 values (0-99, can edit this)
## That is, the "noise" values are not taken from the source data (although some may match) but just made up
## Input pandas dataframe, output pandas dataframe
def generate_random_dataset(source_dataset, type="univariate", random_seed=None):
    ## Extract information from the original/source dataset
    num_variables = source_dataset.shape[1]          # number of variables
    num_rows = source_dataset.shape[0]               # number of records
    var_names = list(source_dataset.columns.values)  # variable names
    # Create a new (empty) dataframe using the column names
    random_df = pd.DataFrame(columns=var_names)
    # Use a for loop to populate the columns with data. This loops through the variables/columns and
    # gets the number of unique categories and their values and then samples from the univariate or uniform 
    # distribution. It only samples values that are in the original data
    for i in range(num_variables):
        if random_seed==None:                                 # If random seed is not specified then
            random.seed()                                     # set a random seed (defaults to current system time)
        else:                                                 # otherwise use the specified random seed but add i to it so it is
            random.seed(random_seed+i)                        # different for each dataset generated (but still reproducible)
        if type=='univariate':                                # use actual proportions for univariate data
            random_df[var_names[i]] = random.choices(list(source_dataset[var_names[i]]),k=num_rows)
        elif type=='uniform':                                 # use even proportions for uniform data
            weight = len(list(source_dataset[var_names[i]].value_counts().index))
            random_df[var_names[i]] = random.choices(list(source_dataset[var_names[i]].value_counts().index),
                                                     weights=[100/weight]*weight,k=num_rows)
        elif type=='noise':                                   
            vals = list(range(100))                           # if noise, use list of 100 values
            val_weights = len(vals) * [1/len(vals)]           # with equal proportions
            random_df[var_names[i]] = random.choices(vals, weights=val_weights, k=num_rows)
        else:
            raise Exception('type must be "uniform", "univariate" or "noise"')
    
    return(random_df)

#### generate many datasets
def generate_multiple_random_datasets(source_dataset, num_datasets=1, type="univariate", random_seed=None):
    dataset_list = []
    if random_seed==None:                           # If random seed is not specified then
        random_seed=99                              # set a random seed
    for i in range(num_datasets):
        ran_seed = random_seed+i                      # use different random seed for each dataset
        dataset = generate_random_dataset(source_dataset, type, ran_seed)
        dataset_list.append(dataset)
    return(dataset_list)


##### FL version, this takes the dataset distribution (instead of original dataset) as input (generated by the
## get_variable_dn_fl() function). And returns a uniform, univariate or noise dataset
def generate_random_dataset_fl(source_dns, dist_type="univariate", random_seed=None):
    ## Extract information from the source distribution
    num_variables = len(source_dns[3])               # number of variables
    num_rows = source_dns[4]                         # number of records
    var_names = source_dns[3]                        # variable names
    # Create a new (empty) dataframe using the column names
    random_df = pd.DataFrame(columns=var_names)
    # Use a for loop to populate the columns with data. This loops through the variables/columns and
    # gets the number of unique categories and their values and then samples from the univariate or uniform 
    # distribution. It only samples values that are in the original data
    for i in range(num_variables):           
        if random_seed==None:                             # If random seed is not specified then
            random.seed()                                 # set a random seed (defaults to current system time)
        else:                                             # otherwise use the specified random seed but add i to it so it is
            random.seed(random_seed+i)                    # different for each dataset generated (but still reproducible)
        if dist_type=='univariate':                            # use actual proportions for univariate data
            random_df[var_names[i]] = random.choices(source_dns[0][i], weights = source_dns[1][i], k=num_rows)
        elif dist_type=='uniform':                             # use even proportions for uniform data
            random_df[var_names[i]] = random.choices(source_dns[0][i], weights = source_dns[2][i], k=num_rows)
        elif dist_type=='noise':                                   
            vals = list(range(100))                       # if noise, use list of 100 values
            val_weights = len(vals) * [1/len(vals)]       # with equal proportions
            random_df[var_names[i]] = random.choices(vals, weights=val_weights, k=num_rows)
        else:
            raise Exception('type must be "uniform", "univariate" or "noise"')
    
    return(random_df)

#### generate many datasets FL version, slight modification
def generate_multiple_random_datasets_fl(source_dns, num_datasets=1, dist_type="univariate", random_seed=None):
    dataset_list = []
    if random_seed==None:                           # If random seed is not specified then
        random_seed=99                              # set a random seed
    for i in range(num_datasets):
        ran_seed = random_seed+i                    # use different random seed for each dataset
        dataset = generate_random_dataset_fl(source_dns, dist_type, ran_seed)
        dataset_list.append(dataset)
    return(dataset_list)



###############################################################################################################
## Get distribution of pandas dataset
## this gets the values and proportions for each variable (column)
## Input: pandas dataframe
## Output: list with unique values and proportions, and uniform distribution (unif_dist)
def get_variable_dn(source_dataset):
    var_names = list(source_dataset.columns.values)       # variable names
    num_vars = source_dataset.shape[1]                    # number of variables
    num_rows = source_dataset.shape[0]                    # number of records
    values, dist, unif_dist = [], [], []                  # create empty lists to store results in
    for i in range(num_vars):
        v = list(source_dataset[var_names[i]].value_counts().index) # get category values
        values.append(v)
        d = list(source_dataset[var_names[i]].value_counts()) # get number for each category
        d = [x/num_rows for x in d]                           # get proportions by dividing by total no. rows
        dist.append(d)
        u = len(v) * [1/len(v)]                               # use number of categories to get uniform dist
        unif_dist.append(u)
    return [values, dist, unif_dist]


## Get distribution of pandas dataset (same as above, but returns number of values and records as well)
## this gets the values and proportions for each variable (column)
## Input: pandas dataframe
## Output: list with unique values and proportions, and uniform distribution (unif_dist), variable names 
## and number of rows
def get_variable_dn_fl(source_dataset):
    var_names = list(source_dataset.columns.values)       # variable names
    num_vars = source_dataset.shape[1]                    # number of variables
    num_rows = source_dataset.shape[0]                    # number of records
    values, num_values, dist, unif_dist = [], [], [], []  # create empty lists to store results in
    for i in range(num_vars):
        v = list(source_dataset[var_names[i]].value_counts().index) # get category values
        values.append(v)
        d = list(source_dataset[var_names[i]].value_counts()) # get number for each category
        num_values.append(d)
        e = [x/num_rows for x in d]                           # get proportions by dividing by total no. rows
        dist.append(e)
        u = len(v) * [1/len(v)]                               # use number of categories to get uniform dist
        unif_dist.append(u)
    return [values, dist, unif_dist, #num_values, 
            var_names, num_rows]



###############################################################################################################
## A function to read in a set of csv files as the initial population (instead of generating them), e.g. using
## data generated through synthpop
## Input: filepath and what the file ends with (e.g. the filetype 'csv' if it ends with csv)
## Output: List of dataframes (csv files that were in the folder, as Pandas df, with missing values replaced)
def get_pop(filepath, file_ends_with):
    files = os.listdir(filepath)
    popsyn = []
    for file in files:
        if file.endswith(file_ends_with):
            filename = filepath+'/'+file
            temp_df = pd.read_csv(filename)
            temp_df = replace_missing(temp_df)
            popsyn.append(temp_df)
    return(popsyn)

## The same but for file starts with
def get_pop_alt(filepath, file_starts_with):
    files = os.listdir(filepath)
    popsyn = []
    for file in files:
        if file.startswith(file_starts_with):
            filename = filepath+'/'+file
            temp_df = pd.read_csv(filename)
            temp_df = replace_missing(temp_df)
            popsyn.append(temp_df)
    return(popsyn)



################################################################################################################
################################################################################################################
## TOURNAMENT SELECTION - MAXIMUM
## this randomly chooses two datasets, selects the one with the highest fitness score, then returns the index. 
## vals is a list of scores, k can be set to any number but defaults to 2.
## If the scores are all the same, then one will be chosen randomly
## Input: list of fitness scores
## Output: index of chosen fitness score (i.e. dataset)
def selection(vals, k=2):    
    if len(set(vals)) < 2: # if scores are all the same then choose randomly (not just the first index)
        return randint(0,len(vals))
    candidates = random.sample(list(enumerate(vals)), k)     # sample k candidates (returns index and value)
    max_tuple = max(candidates, key=lambda x:x[1])           # get the maximum value
    max_tuple_index = candidates.index(max_tuple)            # get the index of this
    index = candidates[max_tuple_index][0]    
    return index


## TOURNAMENT SELECTION - MINIMUM
## this randomly chooses two datasets, selects the one with the lowest score, then returns the index. 
## vals is a list of scores, k can be set to any number but defaults to 2.
## If the scores are all the same, then one will be chosen randomly
## Input: list of fitness scores
## Output: index of chosen fitness score (i.e. dataset)
def selection_min(vals, k=2):    
    if len(set(vals)) < 2: # if scores are all the same then choose randomly (not just the first index)
        return randint(0,len(vals))
    candidates = random.sample(list(enumerate(vals)), k)     # sample k candidates (returns index and value)
    max_tuple = min(candidates, key=lambda x:x[1])           # get the minimum value
    max_tuple_index = candidates.index(max_tuple)            # get the index of this
    index = candidates[max_tuple_index][0]    
    return index

################################################################################################################
################################################################################################################




################################################################################################################
################################################################################################################
## CROSSOVER
## crossover two parents (pandas dataframes) to create two children (pandas dataframes)
## this crossover is a random selection of records from each (not a block)
## cross_rate - whether to crossover - is set to 0.8 by default, which seems fairly standard
## cross_prob is probability of crossover for each record, this is 0.1 by default but can be set
## INPUT: two pandas dataframes (parents)
## OUTPUT: two pandas dataframes (children)
def crossover(p1, p2, cross_rate=None, cross_prob=None):
    c1, c2 = p1.copy(), p2.copy()                                  # children are copies of parents by default
    if cross_rate==0:                                              # if crossover rate is 0, don't do crossover
        return [c1,c2]
    if cross_rate==None or cross_rate > 1 or cross_rate < 0:       # if cross_rate not spec. or invalid set to 0.7
        cross_rate = 0.8
    if rand() <= cross_rate:                                       # check for whether to crossover
        if cross_prob == None or cross_prob > 1 or cross_prob < 0: # if cross_prob not spec. or invalid set to 0.1
            cross_prob = 0.1 # rand()                              # (or could set to a random value between 0 & 1)

        idx_list = []
        for rec in range(len(p1)):                                 # for each record in the dataset
            if rand() <= cross_prob:                               # decide whether to crossover
                idx_list.append(rec)                               # store the list of indices  
              
        # perform crossover, taking idx_list rows from p1 and !idx_list rows from p2 (and the opposite for c2)
        c1 = pd.concat([p1.loc[p1.index.isin(idx_list)], p2.loc[~ p2.index.isin(idx_list)]], ignore_index=True)
        c2 = pd.concat([p2.loc[p2.index.isin(idx_list)], p1.loc[~ p1.index.isin(idx_list)]], ignore_index=True)
        # note this reorders the rows
    return [c1, c2]


#########################################################
######### OLDER CROSSOVER VERSION 
## Crossover two parents (dataframes) to create two children (dataframes)
## this crossovers a block of rows from each using a random breakpoint
def crossover_breakpoint(p1, p2, cross_rate):
    # children are copies of parents by default
    c1, c2 = p1.copy(), p2.copy()
    # check for recombination
    if rand() < cross_rate:
        # select the crossover point (cannot be the last row)
        pt = randint(1, p1.shape[0] - 1) ## need to do this row-wise
        # perform crossover
        c1 = pd.concat([p1[:pt],p2[pt:]], ignore_index=True)
        c2 = pd.concat([p2[:pt],p1[pt:]], ignore_index=True)
    return [c1, c2]
################################################################################################################
################################################################################################################



################################################################################################################
################################################################################################################
## MUTATION 
## INPUT: pandas dataframe, the source data distributions, mutation rate (defaults to 1/number of vars)
## and which distribution to use for mutation (default is univariate, but can do uniform too)
## Added later - if there is a column with weights (it would be the last one), ignore it
## OUTPUT: mutated dataframe
## (Could be coded in a more numpy/pandas way, but takes only a few seconds to run as is)
def mutation(dataset, distributions, mut_rate=None, mut_dist='univariate',weights=False):
    if weights==True:
        num_vars = dataset.shape[1] - 1 # if weights, exclude the last variable (Weight)
    else:
        num_vars = dataset.shape[1]     # get the number of variables
    if mut_rate==None:                  # if the mut_rate is not specified set it as 1/number of variables
        mut_rate = 1/num_vars
    for rec in range(len(dataset)):     # for each record in the dataset
        for j in range(num_vars):       # for each variable in the record
            if rand() <= mut_rate:      # check for a mutation
                if mut_dist=='uniform': # if uniform is specified use the uniform distribution
                    dataset.iloc[rec,j] = random.choices(distributions[0][j], weights = distributions[2][j], k=1)[0]
                else:                   # if not specified or anything else use the univariate distribution
                    dataset.iloc[rec,j] = random.choices(distributions[0][j], weights = distributions[1][j], k=1)[0]
    return dataset



## Mutation where the variables to be mutated are selected
## Same as above, but the "variables_select" parameter contains a list of variables to mutate (all are mutated
## if not specified)
def mutation_select(dataset, distributions, mut_rate=None, mut_dist='univariate',weights=False, variables_select=None):
    ## If there are weights, exclude them (this assumes weights are in the final column)
    if weights==True:
        num_vars = dataset.shape[1] - 1   # exclude the last variable (Weight)
    else:
        num_vars = dataset.shape[1]       # get the number of variables
    if mut_rate==None:                    # if the mut_rate is not specified set it as 0.005
        mut_rate = 0.005
    ## Select which variables to use
    if variables_select is not None:      # if there is a list of variables to mutate on, use those
        vars_to_mutate = variables_select
    else:                                 # if there is no list, use them all (excluding weights if included)
        vars_to_mutate = list(dataset.columns[:num_vars])
    ## get the column index of the variables to mutate on
    idx_list = []
    for var in vars_to_mutate:
        idx_list.append(dataset.columns.get_loc(var))
    ## Then mutate by cycling through each record and variable (there are more efficient ways than this)
    for rec in range(len(dataset)):     # for each record in the dataset
        for j in idx_list:              # for each variable that we are mutating
            if rand() <= mut_rate:      # check for a mutation
                #print(f"{j} and record {rec}")
                if mut_dist=='uniform': # if uniform is specified use the uniform distribution
                    dataset.iloc[rec,j] = random.choices(distributions[0][j], weights = distributions[2][j], k=1)[0]
                else:                   # if not specified or anything else use the univariate distribution
                    dataset.iloc[rec,j] = random.choices(distributions[0][j], weights = distributions[1][j], k=1)[0]
    return dataset


################################################################################################################
## ADAPTIVE MUTATION
## Changes the mutation rate as the ea runs, multiplying by a factor depending on whether the fitness has
## improved or not. Assuming low fitness is the goal. If current fitness is less than previous fitness, this
## is an improvement so decrease the mutation rate. If current fitness is the same or greater than previous
## fitness this is no improvement so increase the mutation rate
## INPUT: current fitness, previous fitness, the current mutation rate, a minimum and maximum mutation rate
## and factors to increase or decrease the mutation rate by
## OUTPUT: mutation rate
def adaptive_mutation_rate(current_fitness, previous_fitness, current_mrate, min_mrate, max_mrate, 
                           increase_factor=1.1, decrease_factor=0.9):
    if current_fitness < previous_fitness:       # if fitness has improved, decrease mutation rate
        mrate = current_mrate * decrease_factor
    else:                                        # if fitness has not improve, increase mutation rate
        mrate = current_mrate * increase_factor   
    # Ensure mutation rate is within upper and lower bounds
    if mrate >= max_mrate:
        mrate = max_mrate
    if mrate <= min_mrate:
        mrate = min_mrate
    
    return mrate

## changing it so that if there is little change the mutation rate will increase
def adaptive_mutation_rate_v2(current_fitness, previous_fitness, current_mrate, min_mrate, max_mrate, 
                              increase_factor=1.1, decrease_factor=0.9):
    if (previous_fitness - current_fitness) > 0.01: # if fitness has changed quite a bit, leave as is
        mrate = current_mrate
    elif (previous_fitness - current_fitness) > 0.0000001: # if fitness has improved a little,
        mrate = current_mrate * decrease_factor            # decrease mutation rate
    else:
        mrate = current_mrate * increase_factor            # if fitness not changed much or worse increase rate
    # Ensure mutation rate is within upper and lower bounds
    if mrate >= max_mrate:
        mrate = max_mrate
    if mrate <= min_mrate:
        mrate = min_mrate
    
    return mrate

################################################################################################################
################################################################################################################



################################################################################################################
################################################################################################################
## SELECTION OF NEXT GENERATION
## If not using the children as the next generation, put parents and children together and choose the strongest
## based on the score.
## (In the case of all scores being the same a random selection will be chosen).
## Input: population scores, child scores, the population and the children (list of DFs)
## Output: chosen population and their scores

### where we are minimising the weighted score, and there are multiple scores. This gets the lowest scores
def next_gen_min_v2(pop_scores, child_scores, population, children):
    popn_size = len(population)                                    # get the population size
    population = population + children                             # combine parent & child populations
    com0 = pop_scores[0] + child_scores[0]                         # combine parent & child scores
    com1 = pop_scores[1] + child_scores[1]
    com2 = pop_scores[2] + child_scores[2]
    avg_com = pop_scores[3] + child_scores[3]                     
    
    if len(set(avg_com)) < 2: 
        indx = np.random.permutation(popn_size*2)[:popn_size]      # if scores are all the same, choose randomly
    else:
        indx = list((np.array(avg_com)).argsort()[:popn_size])     # get index of lowest scores
        
    population = list(population[i] for i in indx)                 # keep the top datasets
    com0 = list(com0[i] for i in indx)                             # keep the corresponding scores
    com1 = list(com1[i] for i in indx)                             # keep the corresponding scores
    com2 = list(com2[i] for i in indx)                             # keep the corresponding scores
    avg_com = list(avg_com[i] for i in indx)                       # keep the corresponding weighted sum scores
    # keep as a list of lists
    scores_com =[]
    scores_com.append(com0)
    scores_com.append(com1)
    scores_com.append(com2)
    scores_com.append(avg_com)   
    return population, scores_com # return best population with their scores


### where we are minimising the score and there's only one score. This gets the lowest scores
def next_gen_min(pop_scores, child_scores, population, children):
    popn_size = len(population)                                    # get the population size
    population = population + children                             # combine parent & child populations
    scores_com = pop_scores + child_scores                         # combine parent & child scores
    
    if len(set(scores_com)) < 2: 
        indx = np.random.permutation(popn_size*2)[:popn_size]      # if scores are all the same, choose randomly
    else:
        indx = list((np.array(scores_com)).argsort()[:popn_size])  # get index of lowest scores
        
    population = list(population[i] for i in indx)                 # keep the top datasets
    scores_com = list(scores_com[i] for i in indx)                 # keep the corresponding similarity scores
        
    return population, scores_com                                  # return best population with their scores


## The same as above but for when using the diversity function
## This adds in a part to remove candidates that are not useful (i.e. where no regression could run).
## And a part to calculate the diversity across all candidates (parents and children) - the optimal dataset
## is chosen and the remaining are compared to that - those furthest away would be most diverse.
## A combined score of the MSE score and diversity (new_com_score) is returned as the fitness
def next_gen_min_div(pop_scores, child_scores, population, children, pop_coeffs, child_coeffs, population_size):
    population = population + children                             # combine parent & child populations
    scores_com = pop_scores + child_scores                         # combine parent & child scores
    coeffs_com = pop_coeffs + child_coeffs                         # combine parent & child reg coeffs

    ## check if there are any dummy scores (a dataset where the regression could not run) and remove
    ## the scores, coeffs and dataframes associated with them, so they do not continue to the next
    ## generation. (those with a score of 1000 are dummy scores)
    indx_of_good = [index for index, value in enumerate(scores_com) if value != 1000]
    ## just keep those that are good
    population = list(population[i] for i in indx_of_good)         # datasets
    scores_com = list(scores_com[i] for i in indx_of_good)         # corresponding similarity scores
    coeffs_com = list(coeffs_com[i] for i in indx_of_good)         # corresponding reg coeffs
    ## If too many datasets have been removed due to poor quality (in the previous step) throw an error
    ## e.g. where there are now fewer datasets than the population size
    if len(population) < population_size:
        return f"Error: not enough quality candidates left in the population"

    ## Find the ordering of the scores, lowest first
    if len(set(scores_com)) < 2: 
        indx = np.random.permutation(len(population))              # if scores are all the same, choose randomly
    else:
        indx = list((np.array(scores_com)).argsort())              # order by lowest scores
    
    ## order the datasets, scores and coeffs by lowest (strongest first):
    population = list(population[i] for i in indx)                 # order datasets by lowest scores
    scores_com = list(scores_com[i] for i in indx)                 # the corresponding similarity scores
    coeffs_com = list(coeffs_com[i] for i in indx)                 # the corresponding reg coeffs

    ## get the difference between the regression coeffs of the strongest dataset compared to the others
    ## (this also compares it to itself - difference=0)
    coeff_diff = urfuncs.get_coeff_error_paral(coeffs_com[0],coeffs_com,type='mse')
    ## get the maximum difference - furthest away from the optimal dataset
    max_dist = np.max(coeff_diff)
    if max_dist != 0:  # check whether max_dist=0, if it does do not divide
        coeff_diff = list(coeff_diff/max_dist) # scale between 0 and 1 by dividing by max
    ## the optimal dataset will have a value of zero, change this to 1 as we will then subtract
    ## scores from 1, and we want this to still be optimal
    coeff_diff = [1.0 if x ==0 else x for x in coeff_diff]
    coeff_diff = [1 - x for x in coeff_diff]  ## subtract all values from 1
    ## add the scores to 1-the coefficient differences, this will favour the more different ones
    new_scores = [a+b for a,b in zip(coeff_diff,scores_com)]
    #new_scores = [(1-a)+b for a,b in zip(coeff_diff,scores_com)]

    ## Now sort them into order again
    if len(set(new_scores)) < 2: 
        indx = np.random.permutation(len(population))[:population_size] # if scores are all the same, choose randomly
    else:
        indx = list((np.array(new_scores)).argsort()[:population_size])   # get index of lowest scores

    ## order the datasets, scores and coeffs by lowest (strongest first):
    population = list(population[i] for i in indx)                 # order datasets by lowest scores
    scores_com = list(scores_com[i] for i in indx)                 # the corresponding similarity scores
    coeffs_com = list(coeffs_com[i] for i in indx)                 # the corresponding reg coeffs
    coeff_diff = list(coeff_diff[i] for i in indx)                 # the corresponding differences
    new_com_scores = list(new_scores[i] for i in indx)             # the new combined score
    ## return the population, scores, coefficients, differences, and combined score
    return population, scores_com, coeffs_com, coeff_diff, new_com_scores


################################################################################################################
################################################################################################################



################################################################################################################
################################################################################################################
##### CREATE STARTING POINT
## Creates the initial population and calculates the risk/utility and scores
## input:  source_distribution = distribution of original data 
##         pop_size = number of dataframes in the population
##         initial_pop_dn = initial population distribution (uniform,univariate)
##         rand_seed = random seed for generating the initial population (set automatically if not specified)
##         filename = name of file to store scores in
##         output1 = analytical output (logistic regression coefficients) as pandas dataframe
##         catvars = list of categorical variables (for regression)
##         numvars = list of numerical variables (for regression)
##         target = target variable (for regression)
##         reflevels = reference levels (list) for the regression
##         le, scaler = initialised for regression
##         errortype = for error calculation, default MSE (otherwise MAE)
##         diversity_meas = whether using the diversity function (TRUE/FALSE)
##         standardise_mse = whether to standardise the MSE/MAE score (TRUE/FALSE)
##         joblib_num_cores = number of cores to use in parallel processing (-2 is all but one)
##         joblib_max_nbytes = this threw an error at '1M' so it is set larger ('10M')
##         verbose = will save the scores
## output: initial_pop = population of synthetic dataframes (uniform or univariate distribution)
##         scores_all = list of mean squared error scores for means of the source data compared to synth means
##                      A file with the scores for each generation
##         coeffs = (if diversity_meas=TRUE) regression coefficients for each synthetic dataset

def setup_initial_pop(source_distribution, pop_size, initial_pop_dn,rand_seed,filename,
                      output1,catvars, numvars, target, reflevels, le, scaler, errortype='mse', 
                      diversity_meas=False,standardise_mse=False,
                      joblib_num_cores=-2,joblib_max_nbytes='10M',verbose=True):
    
    ##### generate datasets (using uniform distribution as default) to create initial population
    initial_pop = generate_multiple_random_datasets_fl(source_distribution, num_datasets=pop_size, 
                                                       dist_type=initial_pop_dn, random_seed=rand_seed) 
    
    if verbose==True:
        print(f'Start EA:\nPopulation initialised using {initial_pop_dn} distribution') 
    
    ##### Get the scores
    ## compare the data to the outputs
    if diversity_meas==True:
        scores,coeffs = get_all_scores(initial_pop,output1,catvars, numvars, target, reflevels, le, 
                                       scaler,errortype,return_coeffs=True,standardise=standardise_mse,
                                       jlib_num_cores=joblib_num_cores,jlib_max_nbytes=joblib_max_nbytes)
        new_div_scores = scores  ## create dummy scores (same as MSE) as we can't calculate this yet, but need it for GA
    else:
        scores = get_all_scores(initial_pop,output1,catvars, numvars, target, reflevels, le, scaler,
                                errortype,return_coeffs=False,standardise=standardise_mse,
                                jlib_num_cores=joblib_num_cores,jlib_max_nbytes=joblib_max_nbytes)

    if verbose==True:
        print(f'Scores calculated') 
        write_scores(scores, filename)

    if diversity_meas==True:
        return initial_pop, scores, new_div_scores, coeffs
    else:
        return initial_pop, scores



######## As above, but if we already have a population that we want to start with:
def setup_existing_pop(existing_pop,filename,output1,catvars,numvars,target,reflevels,le,scaler,
                       errortype='mse',diversity_meas=False,standardise_mse=False,joblib_num_cores=-2,
                       joblib_max_nbytes='10M', verbose=True):

    ##### Get the scores
    if diversity_meas==True:
        scores,coeffs = get_all_scores(existing_pop,output1,catvars, numvars, target,reflevels, le, scaler,
                                       errortype,return_coeffs=True,standardise=standardise_mse,
                                       jlib_num_cores=joblib_num_cores,jlib_max_nbytes=joblib_max_nbytes)
    else:
        scores = get_all_scores(existing_pop,output1,catvars, numvars, target,reflevels, le, scaler,
                                errortype,return_coeffs=False,standardise=standardise_mse,
                                jlib_num_cores=joblib_num_cores,jlib_max_nbytes=joblib_max_nbytes)

    if verbose==True:
        print(f'Start EA:\nExisting population initialised') 
        write_scores(scores, filename)
    
    if diversity_meas==True:
        return existing_pop, scores, coeffs
    else:
        return existing_pop, scores



################################################################################################################
#################### A function to write the scores to a csv file
def write_scores(scores,filename):
    with open(filename, "a", newline='') as f:
        wr = csv.writer(f, dialect='excel')
        wr.writerow(scores)  

def write_scores_multi(scores,filename):
    with open(filename, "a", newline='') as f:
        wr = csv.writer(f, dialect='excel')
        for j in range(len(scores)):
            wr.writerow(scores[j]) 

def write_value(value,filename):
    with open(filename, "a",newline='\n') as file:
        writer = csv.writer(file)
        writer.writerow([value])



################################################################################################################
## calculates all the similarity scores and returns result
## INPUT:  population = all dataframes in the population
##         output1 = analytical output (logistic regression coefficients) as pandas dataframe
##         catvars = list of categorical variables (for regression)
##         numvars = list of numerical variables (for regression)
##         target = target variable (for regression)
##         reflevels = reference levels (list) for the regression
##         le, scaler = initialised for regression
##         errortype = for error calculation, default MSE (otherwise MAE)
##         return_coeffs = whether to return regression coeffs (TRUE/FALSE), needed if using diversity function
##         standardise_mse = whether to standardise the MSE/MAE score (TRUE/FALSE)
##         joblib_num_cores = number of cores to use in parallel processing (-2 is all but one)
##         joblib_max_nbytes = this threw an error at '1M' so it is set larger ('10M')
## output: scores = list of error scores for original output data compared to synthetic data
##         coeffs = (if diversity_meas=TRUE) regression coefficients for each synthetic dataset
def get_all_scores(population,output1,catvars, numvars, target, reflevels, le, scaler,
                   errortype='mse',return_coeffs=False, standardise=False, 
                   jlib_num_cores=-2,jlib_max_nbytes='10M'):
    if return_coeffs==True:
        scores, coeffs = urfuncs.get_reg_error_paral(output1,population,catvars,numvars,target,reflevels,
                                                     le, scaler,errortype,return_coeffs,standardise,
                                                     jlib_num_cores,jlib_max_nbytes)
        return scores, coeffs
    else:
        scores = urfuncs.get_reg_error_paral(output1,population,catvars,numvars,target,reflevels,le,
                                             scaler,errortype,return_coeffs,standardise,
                                             jlib_num_cores,jlib_max_nbytes)
        return scores





################################################################################################################
################################################################################################################
## Main function, uses parallel processing
## input:  pop = population of dataframes
##         scores_pop = the MSE scores between pop dataframes and source dataset
##         pop_size = number of dataframes in the population
##         source_distribution = distribution of original data (generated by get_variable_dn_fl() function)
##         new_div_scores = the diversity scores (if using diversity function)
##         coeffs_pop = the coefficients for the regression (if using diversity function)
##         filename = filename to write the scores for each generation to
##         filename_ch = filename for the children scores at each generation
##         output1 = original analytical output
##         catvars = list of the categorical columns in the synthetic dataframe
##         numvars = list of the numerical columns in the synthetic dataframe
##         target = the target variable for the regression
##         reflevels = list of reference levels for the regression
##         le = the initiliazed label encoder for one-hot encoding
##         scaler = the initialized scaler for scaling the numerical variables
##         errortype = 'mse' or 'mae' used to calculate scores
##         joblib_num_cores = for parallel processing (default of -2 uses all but one)
##         joblib_max_nbytes = joblib Parallel.py -threw an error set at '1M' - a larger value is needed (default '10M')
##         cross_rate = crossover rate (default of None uses a value of 0.8)
##         cross_prob = the probability of crossing over a record (default is 0.1)
##         mut_rate = mutation rate (default of None uses 1/number of vars)
##         mut_dist = distribution of mutation values (univariate by default, but could use uniform)
##         mut_vars = list of variables to mutate (if None, all are mutated)
##         next_gen = what to use as the next generation, defaults to children replacing parents
##         diversity_meas = whether using diversity measure function (TRUE/FALSE)
##         standardise_mse = whether to standardise the mse/mae (TRUE/FALSE)
##         filename_coeff_div = filename to write the scores for diversity function
##         filename_new_scores = filename to write the combined scores for diversity function
##         verbose = whether to save the scores into a csv file
## output: pop = population of dataframes
##         scores = the fitness scores for pop dataframes 
##         coeffs = the regression coeffs, if using diversity function

#####################
def GA_parallel(pop,scores_pop,pop_size,source_distribution,new_div_scores=None,coeffs_pop=None,filename=None,
                filename_ch=None,output1=None,catvars=None, numvars=None, target=None, reflevels=None, 
                le=None, scaler=None, errortype='mse',joblib_num_cores=-2, joblib_max_nbytes='10M',
                cross_rate=0, cross_prob=None, mut_rate=None, mut_dist='univariate',mutation_vars=None,
                next_gen='children',diversity_meas=False,standardise_mse=False,filename_coeff_div=None,
                filename_new_scores=None,verbose=True):
    
    ##### using pop and their scores, create children
    children = list()
    for _ in range(pop_size//2):
        # get selected parents in pairs, using tournament selection (minimum)
        if diversity_meas==True:  # if using diversity, use combined score for selection
            p1_id, p2_id = selection_min(new_div_scores), selection_min(new_div_scores)
            while p1_id == p2_id: # if p2_id is the same as p1_id, choose again
                p2_id = selection_min(new_div_scores)
        else:
            p1_id, p2_id = selection_min(scores_pop), selection_min(scores_pop)
            while p1_id == p2_id: # if p2_id is the same as p1_id, choose again
                p2_id = selection_min(scores_pop)
        # do crossover
        child1, child2 = crossover(pop[p1_id],pop[p2_id],cross_rate,cross_prob)
        # store
        children.append(child1)
        children.append(child2)

    ##### mutate first, then apply the weights (if required)
    children = Parallel(n_jobs=joblib_num_cores,max_nbytes=joblib_max_nbytes)(delayed(mutation_select)(_,source_distribution,mut_rate,mut_dist,weights=False,variables_select=mutation_vars) for _ in children)

    ##### Get scores for children
    if diversity_meas==True:
        scores_ch,coeffs_ch = get_all_scores(children,output1,catvars, numvars, target, reflevels, le, 
                                             scaler, errortype,True,standardise_mse,
                                             joblib_num_cores,joblib_max_nbytes)
    else:
        scores_ch = get_all_scores(children,output1,catvars, numvars, target, reflevels, le, scaler, 
                                   errortype,False,standardise_mse,joblib_num_cores,joblib_max_nbytes)
    if verbose==True:
        write_scores(scores_ch, filename_ch)


    ##### Either use children as next gen, or combine parents and children and choose the best for next generation/output
    if next_gen == 'children':
        pop = children
        scores = scores_ch
    else:
        if diversity_meas==True:
            pop, scores, coeffs, coeff_div, new_div_scores = next_gen_min_div(scores_pop,scores_ch,pop,children,coeffs_pop,coeffs_ch,pop_size)
        else:
            pop, scores = next_gen_min(scores_pop, scores_ch, pop, children)

    ##### Store the scores for the chosen generation
    if verbose==True:
        write_scores(scores, filename)   # mean squared error
        if diversity_meas==True:
            write_scores(coeff_div, filename_coeff_div) # scaled difference between optimal and other datasets
            write_scores(new_div_scores, filename_new_scores) # combined scores (MSE and scaled diff)
    if diversity_meas==True:
        return pop, scores, new_div_scores, coeffs   
    else:
        return pop, scores




################################################################################################################
## get diversity of the population using greedy similarity (this is not the diversity function)
## calculate the mean similarity of all datasets in the population compared to the first (optimal) one
## Take this away from 1 to get the dissimilarity - we will call this diversity for now
## Input: population
## Output: diversity value (if 0 all the datasets are the same)
def get_diversity(population):
    total_sim = 0
    for i in range(1,len(population)):
        sim = urfuncs.get_greedy_similarity(population[0],population[i])
        total_sim += sim
    dissim = 1-(total_sim/(len(population)-1))
    return dissim

## Do this using parallel processing
def get_diversity_paral(population, joblib_num_cores=-2,joblib_max_nbytes='10M'):
    best_df = population[0]
    scores = Parallel(n_jobs=joblib_num_cores,max_nbytes=joblib_max_nbytes)(delayed(urfuncs.get_greedy_similarity)(best_df,_) for _ in population)
    total = sum(scores) - 1                # take away 1 as the best_df is compared to itself (and gets a value of 1)
    dissim = 1-(total/(len(population)-1)) # exclude the best_df when dividing
    return dissim


################################################################################################################
## get the regression coefficients given a dataset
def get_coeffs(df, catvars, numvars, target, reflevels, le, scaler):
    optimal_df = df.copy()
    optimal_df = urfuncs.preprocess_cols(optimal_df, catvars, numvars, le, scaler, drop_orig_col=True)
    ## drop reference levels
    optimal_df = optimal_df.drop(reflevels, axis=1)
    ## run the logistic regression and get the coefficients
    optimal_coeffs = urfuncs.run_logreg(optimal_df, target)
    return optimal_coeffs

## get the mse between regression coefficients of each of the datasets in the population compared to a set of 
## regression coefficients
def get_diversity_coeffs(population,optimal_coeffs,catvars, numvars, target, reflevels, le, scaler,type='mse'):
    total_div = 0
    for i in range(1,len(population)):
        div = urfuncs.get_reg_error(optimal_coeffs, population[i], catvars, numvars, target, reflevels, le, scaler, 
                                    type=type, return_coeffs=False)
        total_div += div
    mean_div = total_div/(len(population)-1)
    return mean_div

## Do this using parallel processing
def get_diversity_coeffs_paral(population,catvars, numvars, target, reflevels, le, scaler, type='mse',joblib_num_cores=-2,joblib_max_nbytes='10M'):
    optimal_coeffs = get_coeffs(population[0],catvars, numvars, target, reflevels, le, scaler)
    scores = Parallel(n_jobs=joblib_num_cores,max_nbytes=joblib_max_nbytes)(delayed(urfuncs.get_reg_error)(optimal_coeffs, _, catvars, numvars, target, reflevels, le, scaler, type=type) for _ in population)
    total = sum(scores)                    # since the optimal compared to itself will result in zero we don't need to subtract anything
    mean = total/(len(population)-1)       # exclude the best_df when dividing
    return mean
