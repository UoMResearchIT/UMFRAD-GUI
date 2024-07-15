# SPDX-FileCopyrightText: 2024 University of Manchester
#
# SPDX-License-Identifier: apache-2.0

## October 2023
## Functions for calculating fitness in the EA
## Author: Claire Little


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
#import wquantiles as wq
from operator import add
from sklearn import preprocessing
from sklearn.preprocessing import StandardScaler
#from sklearn.linear_model import LinearRegression
import statsmodels.api as sm
from statsmodels.discrete.discrete_model import Logit
from numpy.linalg import LinAlgError
import warnings
from statsmodels.tools.sm_exceptions import ConvergenceWarning
warnings.simplefilter('ignore', ConvergenceWarning)  # suppressing the convergence warning for log reg



###############################################################################################################
## Function to calculate the mean squared error of the differences between the proportions
## for a single variable (var_name)
## INPUT: original proportions (pandas df), synthetic dataset, variable name
## OUTPUT: mse value
def get_freqs_mse(orig_props, syn, var_name):                      ## input the df with proportions, & synth df
    syn_prop = pd.DataFrame(syn[var_name].value_counts())          ## get counts
    syn_prop[var_name] = syn_prop[var_name]/len(syn)               ## get proportion
    syn_prop.rename(columns={f"{var_name}": "proportion"}, inplace=True)  ## rename column to match orig
    syn_prop.index.name = 'code'
    ## get mse
    diff = abs(orig_props-syn_prop)               ## difference
    diff['diff_squared'] = diff['proportion']**2  ## squared
    return diff['diff_squared'].mean()            ## return mean


## Function to get the two way proportions between two variables, and then calculate the mean squared error
## INPUT: original proportions (pandas df), synthetic dataset, variable name 1, variable name 2
## OUTPUT: mse value
def get_twoway_mse(orig_props, syn, var_name1, var_name2):
    ## change column name type to int (to be comparable to the syn crosstab table)
    orig_props.columns = orig_props.columns.astype(int) 
    syn_prop = pd.crosstab(syn[var_name1], syn[var_name2])  ## get frequencies
    syn_prop = syn_prop/len(syn)                            ## get proportions
    syn_prop.index.name = 'code'                            ## change index name to match orig
    diff = (abs(orig_props  - syn_prop)**2)                 ## get squared difference
    diff['mean'] = diff.mean(axis=1)                        ## get mean of each row
    return diff['mean'].mean()

## Code to parallelise the above two functions
def get_freqs_mse_paral(orig_props,population,var_name,joblib_num_cores=-2,joblib_max_nbytes='10M'):
    scores = Parallel(n_jobs=joblib_num_cores,max_nbytes=joblib_max_nbytes)(delayed(get_freqs_mse)(orig_props,_,var_name) for _ in population)
    return scores

def get_twoway_mse_paral(orig_props,population,var_name1,var_name2,joblib_num_cores=-2,joblib_max_nbytes='10M'):
    scores = Parallel(n_jobs=joblib_num_cores,max_nbytes=joblib_max_nbytes)(delayed(get_twoway_mse)(orig_props,_,var_name1,var_name2) for _ in population)
    return scores



###############################################################################################################
## Preprocessing the df ready for regression
## This function (from previous code) takes the synthetic dataframe and transforms the categorical columns to
## one-hot encoded, and can scale the numerical columns.
## It also drops the original column (if drop_orig_col = True).
## Added later - first it removes rows with NAN (-99, missing) values
## INPUT: pandas dataframe, list of categorical columns, list of numerical columns, le, scaler, whether to 
## drop the original column when one-hot encoding
def preprocess_cols(df, catcols, numcols, le, scaler, drop_orig_col=False):
    ## remove NAN or -99 values
    df1 = df.copy(deep=True)                  ## make a deep copy
    df1 = df1.replace(-99,np.NaN)             ## replace -99 with NaN
    df1 = df1.dropna(axis=0)                  ## Drop rows with Nan
    df1.reset_index(drop=True,inplace=True)   ## Reset index

    ## categorical columns - previously we treated binary differently but do them all the same
    ## as we need a way to specify the reference level - the only way I can find at the moment is
    ## to get dummy variables for all levels and then drop the reference one after
    for ccol in catcols:
        #n = len(df1[ccol].value_counts())  
        #if (n > 2):   # if it has more than two categories, one-hot encode, dropping the first category
        X = pd.get_dummies(df1[ccol],drop_first=False,prefix=ccol, prefix_sep='_',dtype=int) ## keep first
        df1[X.columns] = X
        if drop_orig_col==True:
            df1.drop(ccol, axis=1, inplace=True)  # drop the original categorical variable (optional)
        #else:         # if it is binary, change to 0 and 1
        #    le.fit(df1[ccol])
         #   df1[ccol] = le.transform(df1[ccol])

    ## scale numerical columns
    for ncol in numcols:
        df1[f"{ncol}scaled"] = scaler.fit_transform(df1[[ncol]])
        if drop_orig_col==True:
            df1.drop(ncol, axis=1, inplace=True)  # drop the original numerical variable (optional)

    return df1


## A function to perform the logistic regression
## Input: preprocessed pandas dataframe, target variable
## Output: a pandas df with the coefficients and constant value
## This includes code to catch any singular matrix errors and send back a value of 999, rather
## than have the whole program crash. (this error will be dealt with further on by giving a
## very high score and so discouraging the use of that dataset)
def run_logreg(prep_df, target, constant=True):
    X = prep_df.drop(columns=[target])           # separate the predictors
    y = prep_df[target]                          # target 
    if constant==True:
        X = sm.add_constant(X)                   # need to add the constant
    try:
        model = Logit(y, X)                      # run the model
        logit_model = model.fit(disp=0)          # suppress output displaying with disp=0
        coefs = logit_model.params               # get the coefficients
        result = pd.DataFrame(zip(X.columns, np.transpose(coefs)), columns=['features', 'coef']).set_index('features').T
        return result
    ## If a singular matrix error occurs returns a value of 999, rather than crash
    except LinAlgError as e:
        if 'Singular matrix' in str(e):
            return 999
        else:
            raise


## A function to get the error between the original coeffs and the synthetic ones
## Input: original coefficients, synthetic dataset, list of categorical variables, list of numerical vars,
## the target variable, list of reference levels. And initialised le and scaler instances.
## Type is mse (mean squared error) by default, but can also use "mae" (mean absolute error)
## return_coeffs=True means that the regression coefficients are also returned in a list, otherwise just scores
## standardise=True divides the coeff difference by the coefficient, False does not
## Output: the mse (or mae) value, and regression coefficients (if True)
def get_reg_error(source_coeffs, pop_df, catvars, numvars, target, reflevels, le, scaler, type='mse', 
                  return_coeffs=False, standardise=False):
    ## preprocess the dataframe
    df = preprocess_cols(pop_df, catvars, numvars, le, scaler, drop_orig_col=True)
    ## drop reference levels
    df = df.drop(reflevels, axis=1)
    ## run the logistic regression and get the coefficients
    df_coeffs = run_logreg(df, target)

    ## If df_coeffs==999 and therefore is not a pandas dataframe, it means there was an error with
    ## the regression and no results were returned
    if not isinstance(df_coeffs, pd.DataFrame):   # assign a very large score if no logistic regression
        mean_diff=1000                        # could be performed
        if return_coeffs==True:               # if we are returning coeffs, create some dummy ones
            df_coeffs = source_coeffs.copy()  # each with a value of 100
            df_coeffs = source_coeffs.applymap(lambda x: 100)
            return mean_diff, df_coeffs
        else:
            return mean_diff
    
    if type=='mae':   # get mean absolute error
        diff = abs(source_coeffs-df_coeffs)
    else:             # get the mean squared difference
        diff = (source_coeffs-df_coeffs)**2
    if standardise==True:
        diff = abs(diff/source_coeffs)    ## standardise by dividing by the regression coeff
    diff = diff.fillna(10)                ## set NAN to 10 - this could be any (big) value
    mean_diff = (diff.mean(axis=1))[0]    ## get the mean 
    if return_coeffs==True:
        return mean_diff, df_coeffs       ## return the difference and the regression coefficients
    else:
        return mean_diff              ## return the difference


def get_reg_error_paral(source_coeffs,population,catvars, numvars, target, reflevels, le, scaler,type='mse',return_coeffs=False,standardise=False,joblib_num_cores=-2,joblib_max_nbytes='10M'):
    result = Parallel(n_jobs=joblib_num_cores,max_nbytes=joblib_max_nbytes)(delayed(get_reg_error)(source_coeffs,_,catvars, numvars, target, reflevels, le, scaler,type,return_coeffs,standardise) for _ in population)
    if return_coeffs==True:
        scores=[item[0] for item in result]   
        coeffs=[item[1] for item in result]
        return scores,coeffs
    else:
        return result


## get the error between two lots of regression coefficients
## Input: 2 sets of coefficients each in pandas dataframe, type can be either "mse" or "mae"
## Output: mse or mae value
def get_coeff_error(source_coeffs, other_coeffs, type='mse'):
    ## If dummy coeffs have been received this means no regression could be done, so return a dummy value
    ## of 1000 for the difference
    if other_coeffs.mean(axis=0).mean()== 100:  # each value in the df was set to 100, so mean should be 100
        return 1000
    if type=='mae':   # get mean absolute error
        diff = abs(source_coeffs-other_coeffs)
    else:             # get the mean squared difference
        diff = (source_coeffs-other_coeffs)**2
    diff = diff.fillna(10)                ## set NAN to 10 - this could be any (big) value
    mean_diff = (diff.mean(axis=1))[0]    ## get the mean 
    return mean_diff              ## return the difference

def get_coeff_error_paral(source_coeffs,population_coeffs,type='mse',joblib_num_cores=-2,joblib_max_nbytes='10M'):
    result = Parallel(n_jobs=joblib_num_cores,max_nbytes=joblib_max_nbytes)(delayed(get_coeff_error)(source_coeffs,_,type) for _ in population_coeffs)
    return result




###############################################################################################################




###############################################################################################################
## Ratio of Counts (ROC) utility measure - an alternative to greedy/full similarity
## Modified to take any number of variables (i.e. 2 for bivariate, 3 for trivariate, etc.) in the var_list arg.
## If the dn_diff parameter is True this will calculate the difference measure (this is the
## number of different possible unique rows, e.g. 1,1 1,0, 0,1, and 1,1 for two binary variables)
## Takes the original and synthetic datasets, and variable/column names (var1, var2,etc.) and returns
## the ratio of counts for those variables

def get_roc(original, synthetic, var_list, dn_diff=False):
    if len(set(var_list)) == len(var_list):    # if there are no duplicates in the variable names
        # group to get unique row counts        
        orig_table = original.groupby(var_list).size().reset_index(name='count')
        syn_table = synthetic.groupby(var_list).size().reset_index(name='count')
        # calculate proportions:
        orig_table['prop'] = orig_table['count']/len(original)
        syn_table['prop'] = syn_table['count']/len(synthetic)
        # merge such that all categories from both datasets are included:
        combined = pd.merge(orig_table, syn_table, how='outer', on=var_list)
        # merging will induce NANs where there is a category mismatch - i.e. they exist in one but not the other
        # to deal with this set the NAN values to zero (since there are zero occurrences):
        combined = combined.fillna(0)
        # get the max and min:
        combined['max'] = np.maximum(combined['prop_x'], combined['prop_y'])
        combined['min'] = np.minimum(combined['prop_x'], combined['prop_y'])
        # divide min by max to calculate the roc; (dividing by zero does not induce NAN, just zero)
        combined['roc'] = combined['min']/combined['max']
        # get the mean of the roc values
        mean_roc = np.mean(combined['roc'])
        # if specified calculate the difference measure 
        if dn_diff ==True:
            # get the absolute difference
            combined['diff'] = abs(combined['prop_x']-combined['prop_y'])
            # where there was a category mismatch (where prop_x or prop_y ==0), set the difference as 1
            # NOTE: this does not work in an FL setting (as there will always be mismatches)
            combined.loc[(combined["prop_x"] == 0) | (combined["prop_y"] == 0), "diff"] = 1
            # return the mean difference
            mean_diff = 1 - np.mean(combined['diff'])
            return mean_diff  
        else:
            return mean_roc
    #else:
    #    raise Exception('Cannot calculate ROC. All variables need to be different')


## get specified combinations of variable names for ROC calculations
## This takes list of variable names, and a number and returns a list of all combinations of that 
## number of variables (without duplicates)
def get_roc_combinations(vnames, num_of_vars):
    # use itertools to get all combinations, use set to select unique ones, sorted to make it neater
    com = sorted(set(itertools.combinations(vnames, num_of_vars)))
    com = [list(j) for j in com]  # put values in lists
    return com


## to get the number of unique row combination values, given all variable values
def get_row_combinations(variable_values):    
    combs = list(itertools.product(*variable_values))
    return combs       # return all combinations
    #return len(combs) # or return the number of combinations


## This calculates the ROC for the whole dataset, going through each combination of two variables
## (or however many are specified)
## Input: original and synthetic datasets, and the list of all combinations of variables, and
##        nrow_combs is the number of unique possible rows for the distribution difference measure 
## Output: either the mean, or the list of ROC values for each combination (comment as appropriate)
def get_roc_all(original, synthetic, combinations):
    ROC = []
    for i in range(len(combinations)):
        val = get_roc(original, synthetic, combinations[i])
        ROC.append(val)
    ## Depending on what we want, can either return the mean ROC, or the list of ROC values
    mean = sum(ROC)/len(ROC)
    return mean #ROC

###############################################################################################################



###############################################################################################################
############# TCAP
## Input:  original = original pandas dataframe
##         synth = synthetic pandas dataframe
##         num_keys = number of key variables
##         target = target variable name
##         key1,.. = the key value names. Minimum of to be used 3, maximum of six
## Output: TCAP value (undefined), TCAP zero
## an updated tcap version with tau and eqmax

def tcap_new(original, synth, num_keys, target, key1, key2, key3, key4=None, key5=None, key6=None, 
         tau=1, eqmax=None, verbose=False):
    
    # define the keys and target. using the num_keys parameter means that a dataset with any number of columns can
    # be used, and only the relevant keys analysed
    if num_keys==6:
        keys_target = [key1,key2,key3,key4,key5,key6,target]
    if num_keys==5:
        keys_target = [key1,key2,key3,key4,key5,target]
    if num_keys==4:
        keys_target = [key1,key2,key3,key4,target] 
    if num_keys==3:
        keys_target = [key1,key2,key3,target]
    
    # select just the required columns (keys and target)    
    orig = original[keys_target]
    syn = synth[keys_target]
    
    # set eqmax to the length of source dataset (unless otherwise set)
    if eqmax == None:
        eqmax = len(orig)
    
    # count the categories for the target (for calculating baseline)
    uvd = orig[target].value_counts()
    
    # use groupby to get the equivalance classes for synth data
    eqkt_syn = pd.DataFrame({'count' : syn.groupby( keys_target ).size()}).reset_index()           # with target
    eqk_syn = pd.DataFrame({'count' : syn.groupby( keys_target[:num_keys] ).size()}).reset_index() # without target
    # equivalance classes for orig data without target
    eqk_orig = pd.DataFrame({'count' : orig.groupby( keys_target[:num_keys] ).size()}).reset_index()
    
    if eqmax < len(orig):
        # drop those classes with a count greater than eqmax
        eqk_orig.drop(eqk_orig[eqk_orig['count'] > eqmax].index, inplace=True)
    # merge with orig to calculate eqmaxcount and baseline    
    orig_merge_eqk = pd.merge(orig, eqk_orig, on= keys_target[:num_keys]) 
    orig_merge_eqk.rename({'count': 'count_eqk_orig'}, axis=1, inplace=True)
    eqmaxcount = len(orig_merge_eqk) # the no. of original records with eq class size less than eqmax
    
    # calculate the baseline
    uvt = sum(uvd[orig_merge_eqk[target]]/sum(uvd))
    baseline = uvt/eqmaxcount
    
    if tau == 1: 
        # calculate synthetic cap score. merge syn eq classes (with keys) with syn eq classes (with keys/target)
        temp1 = eqk_syn.merge(eqkt_syn, on=keys_target[:num_keys])
        temp1['prop'] = temp1['count_y']/temp1['count_x']
        # filter out those less than tau
        temp1 = temp1[temp1['prop'] >= tau]
        # merge with original, if in syn eq classes (just keys) then this is a matching record (taub)
        temp1 = temp1.merge(orig_merge_eqk, on=keys_target[:num_keys], how='inner')
        matching_records = len(temp1)
        # drop records where the targets are not equal
        temp1 = temp1[temp1[target + '_x']==temp1[target + '_y']]
        dcaptotal = len(temp1)
    else:
        # if orig record is in the syn equivalence classes (just keys) then this is a matching record (elliot)
        temp = orig_merge_eqk.merge(eqk_syn, on=keys_target[:num_keys], how='inner')
        temp.rename({'count': 'count_eqk_syn'}, axis=1, inplace=True)
        matching_records = len(temp)
        # if orig record (with target and keys) is in syn eq classes (with target and keys)
        temp = temp.merge(eqkt_syn, on=keys_target, how='inner') 
        temp.rename({'count': 'count_eqkt_syn'}, axis=1, inplace=True)
        # calculate the cap score (number in class for keys/target divided by number in class for keys)
        temp['prop'] = temp['count_eqkt_syn']/temp['count_eqk_syn']
        # drop records with prop less than tau
        temp.drop(temp[temp['prop'] < tau].index, inplace=True)    
        dcaptotal = temp['prop'].sum()
        
    if matching_records == 0:
        tcap_undef = 0
    else:
        tcap_undef = dcaptotal/matching_records
        
    tcap_zero = dcaptotal/eqmaxcount
    
    # this is [the TCAP with non-matches undefined, with non-matches as zero, and the baseline]
    #output = ([tcap_undef,tcap_zero,baseline])
    output = ([tcap_undef,tcap_zero])
    
    if verbose==True:
        print('\nTCAP calculation')
        print('===============')
        print('The total number of records in the source dataset is: ', len(orig))
        print('The total number of records in the target dataset is: ', len(syn))
        print('The target variable is: ', target)
        print('The key size is: ', num_keys)
        print('The keys are: ', key1, key2, key3, key4, key5, key6)
        print('Tau is set to: ', tau)
        print('Number of matching records: ', matching_records)
        print('DCAP total is: ', dcaptotal)
        print('eqmax count is: ', eqmaxcount)
        print('Maximum source equivalence class size is set to: ', eqmax)
        print('TCAP with non-matches undefined is: ', tcap_undef)
        print('TCAP with non-matches as zero is: ', tcap_zero)
        print('The baseline is: ', baseline)

    return(output)


## A function to return all possible key combinations of 3 - 6 (or more) keys, given a list of keys
## Returns a list of lists
def get_all_key_combos(key_list):
    number_keys = len(key_list)
    #if number_keys > 6 :     # only use up to 6 keys for TCAP
    #    number_keys=6
    combo_list = []
    if number_keys > 2:      # if number of keys is greater than 3
        for i in range(3,number_keys+1): 
            combos = sorted(set(itertools.combinations(key_list, i)))
            combos = [list(j) for j in combos]
            combo_list.extend(combos)
    return combo_list


## A function to calculate the tcap using all possible key combinations (as generated above)
## Input: original, synthetic dataset, list of target variables (assuming all could be keys), and
## list of keys (if none is provided all variables are used as keys (other than the target))
## Output: mean of all tcaps
def get_multi_tcap_v2(original, synth, target_list, key_list=None):
    number_targets = len(target_list)                # number of target variables
    if key_list==None:
        key_list = list(original.columns)            # if no keylist, use all vars as keys
    results = []                                     # list to store results in
    if number_targets <= original.shape[1]:          # if number of targets is not bigger than possible
        for j in range(0, number_targets):           # cycle through all targets
            keys= key_list.copy()                    # make a copy of the key list
            target = target_list[j]                  # select target
            keys.remove(target)                      # remove target from key list (these are now the keys)
            key_combos = get_all_key_combos(keys)    # get all combinations of key variables 
            for i in range(len(key_combos)):         # calculate tcap using target and different key combos
                result = tcap_new(original, synth, len(key_combos[i]), target, *key_combos[i])[0] # just tcap undef
                results.append(result)
    else:
        raise Exception("Enter a valid amount of target variables")
        
    return sum(results)/len(results) # return the mean

def get_multi_tcap_v2_paral(original, population, target_list, joblib_num_cores=-2,joblib_max_nbytes='1M'):
    tcap_scores = Parallel(n_jobs=joblib_num_cores,max_nbytes=joblib_max_nbytes)(delayed(get_multi_tcap_v2)(original, _, target_list) for _ in population)
    return tcap_scores

###############################################################################################################


###############################################################################################################
## Greedy Similarity
## Get the similarity between two pandas dataframes. Both dataframes must be in numerical format (although it is 
## assumed the variables are categorical)
## This compares the other dataset to each row of the source dataset and calculates the similarity (by counting the 
## number of identical values for each column). If they are identical the similarity is 1. If no values match the 
## similarity is zero. If 8 out of 10 values match, the similarity is 0.8, etc.
## For each row of the other dataset, the most similar record in the source dataset is selected, the similarity between
## value added to the total, then the record is removed (so it cannot be selected again). By the end no records 
## are left in the source dataset. And a total similarity score has been calculated by adding together all the similarity 
## scores and dividing by the number of records

def get_greedy_similarity(source_df, other_df):
    # check if the dataframes are the same size (same number of records and variables), otherwise exit
    if source_df.shape == other_df.shape:       
        sim_count = 0                          # to store the cumulative similarity score
        num_vars = source_df.shape[1]          # number of variables
        num_rows = source_df.shape[0]          # number of records
        var_names = list(source_df.columns)    # variable names
        #### First remove duplicates - create a copy and number the duplicates (0,1,2,...) in both dataframes
        source_temp,other_temp = source_df.copy(deep=True),other_df.copy(deep=True)
        source_temp['dup_num'] = source_temp.groupby(var_names).cumcount()
        other_temp['dup_num'] = other_temp.groupby(var_names).cumcount()
        # merge, those existing in both other_df and source will say 'both' in the Exist column
        other_temp = pd.merge(other_temp, source_temp, how='left', indicator='Exist')
        both_df = other_temp[other_temp['Exist']=='both']         # get the subset that exist in both df
        other_temp = other_temp[other_temp['Exist']=='left_only'] # and remove them from other_df
        # remove both from source
        source_temp =pd.merge(source_temp,both_df, indicator=True, how='outer').query('_merge=="left_only"').drop('_merge', axis=1)
        # drop exist and num_dup columns
        source_temp=source_temp.drop(['Exist','dup_num'], axis=1).reset_index(drop=True)
        other_temp=other_temp.drop(['Exist','dup_num'], axis=1).reset_index(drop=True)
        # update sim count:
        sim_count= num_rows - len(other_temp)
        
        ## convert to numpy
        source_temp = source_temp.to_numpy()
        other_temp = other_temp.to_numpy()        
        ##### Now match the non-duplicates
        for i in range(len(other_temp)):
            # loop through each of the rows of other_df and find the most similar record in source_df,
            # store the similarity score, then remove that record
            source_temp = source_temp - other_temp[i]
            # count where the difference is zero (i.e. they are identical):
            sim = ((source_temp == 0).astype(int).sum(axis=1)/num_vars) # calculate similarity score
            row_index = sim.argmax()                                    # get row index of the maximum similarity score
            sim_count += sim[row_index]                                 # add maximum sim score to the count
            source_temp = np.delete(source_temp, row_index, 0)          # then remove that row from the dataset
            source_temp = source_temp + other_temp[i]                   # add the values back to reset the df
        return sim_count / num_rows
    else:
        raise Exception('The dataframes are different sizes')



###############################################################################################################



###############################################################################################################

############### Comparing the synthetic datasets to the original dataset
## Calculating bivariate and trivariate ROC, and the TCAP
# INPUT: original, list of pandas datasets
# OUTPUT: data frame with all results, one line for each dataset

def compare_to_orig(original, datasets, target_list, num_jlib_cores=-2, max_jlib_bytes='1M'):
    var_names = list(original.columns)
    ## Bivariate ROC
    biv_combs = get_roc_combinations(var_names, 2)
    biv_scores = Parallel(n_jobs=num_jlib_cores,max_nbytes=max_jlib_bytes)(delayed(get_roc_all)(original,_,biv_combs) for _ in datasets)
    
    ## Trivariate ROC
    triv_combs = get_roc_combinations(var_names, 3)
    triv_scores = Parallel(n_jobs=num_jlib_cores,max_nbytes=max_jlib_bytes)(delayed(get_roc_all)(original,_,triv_combs) for _ in datasets)

    ## TCAP
    tcap_scores = Parallel(n_jobs=num_jlib_cores,max_nbytes=max_jlib_bytes)(delayed(get_multi_tcap_v2)(original,_,target_list) for _ in datasets)

    results = []
    results.extend((biv_scores,triv_scores,tcap_scores))
    return results