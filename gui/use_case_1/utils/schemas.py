# SPDX-FileCopyrightText: 2024 - 2026 University of Manchester
#
# SPDX-License-Identifier: apache-2.0

"""
This module contains schemas that are used with the `jsonschema` library for validating CSV files in the application.

Usage:
- Import this module
- Import `deepcopy` from `copy` library
- schema = deepcopy(schemas.<schema_name>) or schema = deepcopy(getattr(schemas, '<schema_name>') 

Guidelines:
- The schemas in this module should not be modified directly in the code to prevent unintended behaviours
- The schemas (dictionaries) should be deep copied before any modification can be made
"""

var_name_type_schema = {
    'type': 'object',
    'properties': {
        'Variable_name': {
            'type': 'string',
            'minLength': 1
        },
        'Type': {
            'type': 'string',
            'enum': ['Integer', 'Categorical', 'Continuous']
        }
    },
    'required': ['Variable_name', 'Type'],
    'additionalProperties': False
}

# This schema is modified before use in the `validators.validate_csv()` function
# The 'variable_placeholder' in univ_tab_schema['required'] is replaced with a 
# variable name provided in the 'variable names and types' file and the same variable 
# name is added into 'properties' as a key with the value {'type': 'integer'}}
univ_tab_schema = {
    'type': 'object',
    'properties': {
        'Proportion': {'type': 'number'},
        'Missing': {
            'type': 'string',
            'enum': ['X', '']
        }
    },
    'required': ['variable_placeholder', 'Proportion', 'Missing'],
    'additionalProperties': False
}

# This schema is modified before use in the `validators.validate_csv()` function
# The 'variable_placeholder' in cont_var_schema['required'] is replaced with a 
# variable name provided in the 'variable names and types' file and the same variable 
# name is added into 'properties' as a key with the value {'type': 'integer'}
cont_var_schema = {
    'type': 'object',
    'properties': {
        'Proportion': {'type': 'number'},
        'Missing': {'const': 'X'}
    },
    'required': ['variable_placeholder', 'Proportion', 'Missing'],
    'additionalProperties': False
}

cont_var_schema_2 = {
    'type': 'object',
    'properties': {
        'Max': {'type': 'number'},
        'Min': {'type': 'number'},
        'Mean': {
            'anyOf': [
                {'type': 'number'},
                {'type': 'string', 'enum': ['']}
            ]
        },
        'Standard deviation': {
            'anyOf': [
                {'type': 'number'},
                {'type': 'string', 'enum': ['']}
            ]
        },
        'Skew': {
            'anyOf': [
                {'type': 'number'},
                {'type': 'string', 'enum': ['']}
            ]
        },
        'Distribution': {
            'type': 'string',
            'enum': ['Normal', 'Poisson', '']
        }
    },
    'required': ['Max', 'Min', 'Mean', 'Standard deviation', 'Skew', 'Distribution'],
    'additionalProperties': False
}


# This schema is modified before use in the `validators.validate_csv()` function
# The 'variable_placeholder' in biv_tab_schema['required'] is replaced with a 
# variable name provided in the 'variable names and types' file and the same variable 
# name is added into 'properties' as a key with the value {'type': 'integer'}.
# 'int1' and 'int2' should be replaced with integers.
biv_tab_schema = {
    'type': 'object',
    'properties': {},
    'patternProperties': {
        '^[0-9]+$': {'type': 'number'}
    },
    'required': ['variable_placeholder', 'int1', 'int2'],
    'additionalProperties': False
}

# The following two schemas are modified before use in the `validators.validate_csv()` function
# The 'var1' and 'var2' in schema['required'] is replaced with variable names provided in the 
# 'variable names and types' file, and the same variable names are added into 'properties' as keys: 
#   'var1': {'type': 'integer'}, 
#   'var2': {
#       'anyOf': [
#           {'type': 'number'},
#           {'type': 'string', 'enum': ['']}
#       ]
#   }
univ_mean_tab_schema = {
    'type': 'object',
    'properties': {},
    'required': ['var1', 'var2'],
    'additionalProperties': False
}
univ_med_tab_schema = {
    'type': 'object',
    'properties': {},
    'required': ['var1', 'var2'],
    'additionalProperties': False
}

# The following two schemas are modified before use in the `validators.validate_csv()` function
# The 'variable_placeholder' in schema['required'] is replaced with a 
# variable name provided in the 'variable names and types' file and the same variable 
# name is added into 'properties' as a key with the value {'type': 'integer'}.
# Integer headers are appended to schema['required'].
biv_mean_tab_schema = {
    'type': 'object',
    'properties': {},
    'patternProperties': {
        '^-?[0-9]+$': {
            'anyOf': [
                {'type': 'number'},
                {'type': 'string', 'enum': ['']}
            ]
        }
    },
    'required': ['variable_placeholder'],
    'additionalProperties': False
}
biv_med_tab_schema = {
    'type': 'object',
    'properties': {},
    'patternProperties': {
        '^-?[0-9]+$': {
            'anyOf': [
                {'type': 'number'},
                {'type': 'string', 'enum': ['']}
            ]
        }
    },
    'required': ['variable_placeholder'],
    'additionalProperties': False
}

# The following two schemas are modified before use in the `validators.validate_csv()` function
# schema['properties']['variables']['enum'] is populated with a list of variable names 
# provided in the 'variable names and types' file
log_reg_schema = {
    'type': 'object',
    'properties': {
        'Variables': {
            'type': 'string',
            'enum': []
        },
        'B': {'type': 'number'},
        'S.E.': {'type': 'number'}
    },
    'required': ['Variables', 'B', 'S.E.'],
    'additionalProperties': False
}
lin_reg_schema = {
    'type': 'object',
    'properties': {
        'Variables': {
            'type': 'string',
            'enum': []
        },
        'B': {'type': 'number'},
        'S.E.': {'type': 'number'}
    },
    'required': ['Variables', 'B', 'S.E.'],
    'additionalProperties': False
}

# The following two schemas are modified before use in the `validators.validate_csv()` function
# schema['properties']['variables']['pattern'] is populated with regex '^(VARS)(_[0-9]+)?(_ref)?$', 
# where 'VARS' is the variable names provided in the 'variable names and types' file 
# joined by '|' (e.g. AGE|HEIGHT|...)
log_reg_with_cat_schema = {
    'type': 'object',
    'properties': {
        'Variables': {
            'type': 'string',
            'pattern': ''
        },
        'B': {},
        'S.E.': {}
    },
    'if': {
        'properties': {
            'Variables': {
                'type': 'string',
                'pattern': '^.*(_ref)$'
            },
        },
    },
    'then': {
        'properties': {
            'B': {'const': ''},
            'S.E.': {'const': ''}
        }
    },
    'else': {
        'properties': {
            'B': {'type': 'number'},
            'S.E.': {
                'anyOf': [
                    {'type': 'number'},
                    {'type': 'string', 'enum': ['']}
                ]
            },
        }
    },
    'required': ['Variables', 'B', 'S.E.'],
    'additionalProperties': False
}
lin_reg_with_cat_schema = {
    'type': 'object',
    'properties': {
        'Variables': {
            'type': 'string',
            'pattern': ''
        },
        'B': {},
        'S.E.': {}
    },
    'if': {
        'properties': {
            'Variables': {
                'type': 'string',
                'pattern': '^.*(_ref)$'
            },
        },
    },
    'then': {
        'properties': {
            'B': {'const': ''},
            'S.E.': {'const': ''}
        }
    },
    'else': {
        'properties': {
            'B': {'type': 'number'},
            'S.E.': {
                'anyOf': [
                    {'type': 'number'},
                    {'type': 'string', 'enum': ['']}
                ]
            },
        }
    },
    'required': ['Variables', 'B', 'S.E.'],
    'additionalProperties': False
}

reg_constant_schema = {
    'type': 'object',
    'properties': {
        'Variables': {'const': 'Constant'},
        'B': {
            'anyOf': [
                {'type': 'number'},
                {'type': 'string', 'enum': ['']}
            ]
        },
        'S.E.': {
            'anyOf': [
                {'type': 'number'},
                {'type': 'string', 'enum': ['']}
            ]
        },
    },
    'required': ['Variables', 'B', 'S.E.'],
    'additionalProperties': False
}

# This schema is modified before use in the `validators.validate_csv()` function
# corr_mat_schema['required'] is populated with headers which will be a list of
# variable names provided in the 'variable names and types' file
# A key and value pair will be added to corr_mat_schema['patternProperties'], 
# where the key is a regex of the vars and the value is
# {'anyOf': [{'type': 'number'}, {'type': 'string', 'enum': ['']}]}
# The value of corr_mat_schema['properties']['']['enum'] will be a
# list of the variables
corr_mat_schema = {
    'type': 'object',
    'properties': {
        '': {
            'type': 'string',
            'enum': []
        },
    },
    'patternProperties': {},
    'required': [''],
    'additionalProperties': False
}

pca_schema = {
    'type': 'object',
    'properties': {
        'Component': {
            'type': 'integer',
            'minimum': 1
        },
        '% of Variance': {'type': 'number'}
    },
    'required': ['Component', '% of Variance'],
    'additionalProperties': False
}

# This schema is modified before use in the `validators.validate_csv()` function
# pca_schema_2['required'] is populated with headers which will be a list of
# integers provided by the 'Component' column in the same file
# The value of pca_schema_2['properties']['Variable']['enum'] will be a
# list of the variables
pca_schema_2 = {
    'type': 'object',
    'properties': {
        'Variable': {
            'type': 'string',
            'enum': []
        },
    },
    'patternProperties': {
        '^-?[0-9]+$': {'type': 'number'}
    },
    'required': ['Variable'],
    'additionalProperties': False
}

# This schema is modified before use in the `validators.validate_csv()` function
# pca_schema_3['required'] is populated with headers which will be a list of
# integers provided by the 'Component' column in the same file
pca_schema_3 = {
    'type': 'object',
    'properties': {
        'Correlation between': {'type': 'integer'}
    },
    'patternProperties': {
        '^-?[0-9]+$': {'type': 'number'}
    },
    'required': ['Correlation between'],
    'additionalProperties': False
}

# This schema is modified before use in the `validators.validate_csv()` function
# k_means_schema['required'] is populated with headers which will be a list of
# integers starting from 1
# The value of pca_schema_2['properties']['Variable']['enum'] will be a
# list of the variables
k_means_schema = {
    'type': 'object',
    'properties': {
        'Variable': {
            'type': 'string',
            'enum': []
        },
    },
    'patternProperties': {
        '^-?[0-9]+$': {'type': 'number'}
    },
    'required': ['Variable'],
    'additionalProperties': False
}

k_means_schema_2 = {
    'type': 'object',
    'properties': {
        'Number of cases in each cluster': {'enum': ['']},
        'Cluster': {
            'type': 'integer',
            'minimum': 1
        },
        'N': {'type': 'integer'}
    },
    'required': ['Number of cases in each cluster', 'Cluster', 'N'],
    'additionalProperties': False
}
