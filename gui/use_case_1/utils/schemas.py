# SPDX-FileCopyrightText: 2024 University of Manchester
#
# SPDX-License-Identifier: apache-2.0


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
            'enum': ['Normal', 'Poison', '']
        }
    },
    'required': ['Max', 'Min', 'Mean', 'Standard deviation', 'Skew', 'Distribution'],
    'additionalProperties': False
}

# biv_cat_schema = 
