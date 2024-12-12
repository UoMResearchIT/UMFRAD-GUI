# SPDX-FileCopyrightText: 2024 University of Manchester
#
# SPDX-License-Identifier: apache-2.0

import csv
import jsonschema

from jsonschema.exceptions import ValidationError

def validate_headers():
    pass

def validate_data(data, schema):
    pass

def validate_csv(filename, schema, input_type=None):
    print("Validating: " + filename)
    if input_type is None or input_type == 'var_name_type':
        with open(filename, newline='') as file:
            dict_reader = csv.DictReader(file, delimiter=',')
            for row in dict_reader:
                try:
                    jsonschema.validate(row, schema)
                except ValidationError as e:
                    print(e.message)
            return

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

        # Templates 02, 05, 06
        dict_reader = csv.DictReader(file, delimiter=',')

        # Code to filter out certain rows, might be useful
        # dict_reader = csv.DictReader(filter(lambda row: row[0] != 'Input Type', file), delimiter=',')

        for row in dict_reader:
            try:
                print(row)
                for header in schema['required']:
                    if schema['properties'][header]['type'] == 'integer':
                        row[header] = int(row[header])
                    elif schema['properties'][header]['type'] == 'number':
                        row[header] = float(row[header])
            except Exception as e:
                print(dir(e))

            try:
                jsonschema.validate(row, schema)
            except ValidationError as e:
                print(e.message)
                # TODO: Construct error messages
                # print(e.instance) # eg 95
                # print(e.path.pop()) # AGE
                # print(e.validator) # type
                # print(e.validator_value) # integer
    pass
