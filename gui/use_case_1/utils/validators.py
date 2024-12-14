# SPDX-FileCopyrightText: 2024 University of Manchester
#
# SPDX-License-Identifier: apache-2.0

import csv
import itertools
import jsonschema

from copy import deepcopy
from jsonschema.exceptions import ValidationError

from . import schemas
from .exceptions import FileValidationError


def validate_headers(headers, required_headers):
    error_messages = []
    if len(headers) > len(required_headers):
        unexpected_headers = list(set(headers) - set(required_headers))
        auxiliary_verb = 'was' if len(unexpected_headers) == 1 else 'were'
        error_messages.append(f"Additional headers are not allowed ({unexpected_headers} {auxiliary_verb} unexpected)")
    for required_header in required_headers:
        if required_header not in headers:
            error_messages.append(f"'{required_header}' is a required header")
    if error_messages:
        raise FileValidationError(error_messages)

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

def validate_csv(filename, input_type=None, var_name=None, valid_var_names=[]):
    print("Validating: " + filename)
    error_messages = []

    # Template 01
    if input_type is None or input_type == 'var_name_type':
        schema = getattr(schemas, 'var_name_type_schema')
        field = 'Variable names and types file'
        with open(filename, newline='') as file:
            headers = next(file).strip().split(',')
            try:
                validate_headers(headers, schema['required'])
            except FileValidationError as e:
                raise FileValidationError({field: e.messages})
            dict_reader = csv.DictReader(file, fieldnames=headers, delimiter=',')
            for i, row in enumerate(dict_reader):
                try:
                    jsonschema.validate(row, schema)
                except ValidationError as e:
                    error_message = f"Row {i+2}: {e.message}"
                    if e.instance is None:
                        error_message = f"Row {i+2}: {e.path.pop()} value is missing"
                    elif e.validator == 'enum':
                        error_message = f"Row {i+2}: {e.path.pop()} {e.message}"
                    elif e.validator == 'additionalProperties':
                        additional_values = e.instance.get(None, [])
                        if additional_values:
                            error_message = f"Row {i+2}: Additional values are not allowed (expected {2}, got {2 + len(additional_values)})"
                    elif e.validator == 'minLength' and e.validator_value == 1:
                        error_message = f"Row {i+2}: {e.path.pop()} should not be blank"
                    error_messages.append(error_message)
            if error_messages:
                raise FileValidationError({field: error_messages})
            return

    # Get (first) schema
    schema = deepcopy(getattr(schemas, input_type + '_schema'))

    # Add variable name to schema for templates 02 and 03
    if var_name is not None:
        schema['properties'][var_name] = {'type': 'integer'}
        schema['required'][schema['required'].index('variable_placeholder')] = var_name
        field = var_name + ' file'

    with open(filename, newline='') as file:
        row1 = next(file).strip().split(',')

        # General validation
        if len(row1) < 2:
            raise FileValidationError({field: "Not enough columns (Require 2)"})
        if row1[0] != 'Input Type':
            raise FileValidationError({field: "'Input Type' is required at row 1 column 1"})
        if row1[1] != input_type:
            raise FileValidationError({field: f"Incorrect input type at row 1 column 2 (expected {input_type})"})

        # File type specific validation

        # TODO: Preprocessing for templates 04, 07, 08, 09, 10, 11, 12, 13, 14, 15

        # if input_type == 'biv_cat':
        #     row2 = next(file).strip().split(',')
        #     if row2[1] not in valid_var_names:
        #         print("Row 2: invalid variable name")
        #         return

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

    for message in error_messages:
        print(message)
