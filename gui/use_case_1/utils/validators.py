# SPDX-FileCopyrightText: 2024 University of Manchester
#
# SPDX-License-Identifier: apache-2.0

import csv
import itertools
import jsonschema

from copy import deepcopy
from jsonschema.exceptions import ValidationError

from . import schemas


def validate_headers():
    pass

def validate_data(data, schema):
    pass

def convert_values(data, schema):
    headers = schema['properties'].keys()
    for header in headers:
        # Leave empty string as it is
        if data[header] == '':
            continue

        # Get data type(s) of current column
        type = schema['properties'][header].get('type', None)
        if type is None:
            types = [d['type'] for d in schema['properties'][header].get('anyOf', [])]
        else: 
            types = [type]

        # Try type convertion
        try:
            if 'number' in types:
                data[header] = float(data[header])
            elif 'integer' in types:
                data[header] = int(data[header])
        except Exception as e:
            # Failed to convert to the correct data type, ignore exception 
            # here and let jsonschema.validate() raise a ValidationError
            print(e)
    
    return data

def validate_csv(filename, input_type=None, var_name=None):
    print("Validating: " + filename)

    # Template 01
    if input_type is None or input_type == 'var_name_type':
        schema = getattr(schemas, 'var_name_type_schema')
        with open(filename, newline='') as file:
            dict_reader = csv.DictReader(file, delimiter=',')
            for row in dict_reader:
                try:
                    jsonschema.validate(row, schema)
                except ValidationError as e:
                    print(e.message)
            return
    
    # Get (first) schema
    schema = deepcopy(getattr(schemas, input_type + '_schema'))

    # Add variable name to schema for templates 02 and 03
    if var_name is not None:
        schema['properties'][var_name] = {'type': 'integer'}
        schema['required'][schema['required'].index('variable_placeholder')] = var_name

    with open(filename, newline='') as file:
        row1 = next(file).strip().split(',')

        # General validation
        if len(row1) < 2:
           print("not enough columns")
           return
        if row1[0] != 'Input Type' or row1[1] != input_type:
            print("incorrect input type")
            return # Raise validation error, incorrect input type
        
        # File type specific validation

        # TODO: Preprocessing for templates 04, 07, 08, 09, 10, 11, 12, 13, 14, 15

        # TODO: Templates 14, 15 might require two schemas

        # Templates 03, 
        if input_type == 'cont_var':
            filtered_rows = itertools.takewhile(lambda line: line.strip().split(',')[0] != 'Max', file)
        else:
            filtered_rows = file

        # Templates 02, 05, 06
        dict_reader = csv.DictReader(filtered_rows, delimiter=',')

        for row in dict_reader:
            row = convert_values(row, schema)

            try:
                jsonschema.validate(row, schema)
            except ValidationError as e:
                print(e.message)
                # TODO: Construct error messages
                # print(e.instance) # eg 95
                # print(e.path.pop()) # AGE
                # print(e.validator) # type
                # print(e.validator_value) # integer

        # Remaining data validation for certain input types
        if input_type == 'cont_var':
            data = {}
            file.seek(0)
            filtered_rows = itertools.dropwhile(lambda line: line.strip().split(',')[0] != 'Max', file)
            for row in filtered_rows:
                row = row.strip().split(',')
                data[row[0]] = row[1]

            schema = getattr(schemas, input_type + '_schema_2')
            data = convert_values(data, schema)

            try:
                jsonschema.validate(data, schema)
            except ValidationError as e:
                print(e.message)
                # TODO: Construct error messages
    pass
