# SPDX-FileCopyrightText: 2024 University of Manchester
#
# SPDX-License-Identifier: apache-2.0


var_name_type_schema = {
    'type': 'object',
    'properties': {
        'Variable_name': {'type': 'string'},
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
        # 'variable_placeholder': {'type': 'integer'},
        'Proportion': {'type': 'number'},
        'Missing': {'type': 'string'}
    },
    'required': ['variable_placeholder', 'Proportion', 'Missing'],
    'additionalProperties': False
}
