# SPDX-FileCopyrightText: 2024 - 2025 University of Manchester
#
# SPDX-License-Identifier: apache-2.0

import csv
import itertools
import jsonschema
import re
import warnings

from copy import deepcopy
from decimal import Decimal, getcontext
from jsonschema.exceptions import ValidationError
from jsonschema.validators import Draft7Validator

from . import schemas
from .exceptions import FileValidationError
from ..models.file import FileModel


def validate_multiple_files(files, is_analytical_outputs=False, valid_var_names=[]):
    """
    This function calls validate_csv() to validate multiple files of similar types.
    i.e. the files in the files list must all be variable information files (templates 02-03) 
         or all be analytical files (templates 02, 04-15), they cannot be mixed.

    Warnings and exceptions:
    - If the files are variable information files and valid_var_names list is provided, 
      a warning will be raised to let developers know that the argument will not be used.
    - If the files are analytical output files and valid_var_names list is not provided,
      a TypeError will be raised as it is required for these types of files.
    - If there are errors in the files, the FileValidationErrors from validate_csv() are
      caught and rethrown with all the error messages. 
    """
    if is_analytical_outputs and not valid_var_names:
        raise TypeError("'valid_var_names' is required when 'is_analytical_outputs' is True")

    if not is_analytical_outputs and valid_var_names:
        valid_var_names = []
        warnings.warn("'valid_var_names' is provided but 'is_analytical_outputs' is False; 'valid_var_names' is not used")

    error_messages = []
    for file in files:
        try:
            var_name = None if is_analytical_outputs else file.var_name
            label = f'Analytical output \'{file.type.label}\'' if is_analytical_outputs else f'Variable information file \'{var_name}\'' 
            validate_csv(file.path, input_type=file.type.uid, var_name=var_name, valid_var_names=valid_var_names, label=label)
            file.validation_status = FileModel.ValidationStatus.VALID
        except FileValidationError as e:
            file.validation_status = FileModel.ValidationStatus.INVALID
            error_messages.append(e.message)
    if error_messages:
        raise FileValidationError(error_messages)

# TODO: Move to backend

def get_error_message(error, label='', path=None):
    """
    This function takes a jsonschema.exceptions.ValidationError, constructs an error message
    using the error and label before returning it.
    """
    if path is None:
        path = error.path.pop() if len(error.path) > 0 else ''
    # e.g. 95, AGE, type, integer; e.path.pop() is sometimes empty
    # print(error.instance, path, error.validator, error.validator_value) 
    error_message = f"{label}{path}{' ' if path != '' else ''}{error.message}"
    if error.instance is None:
        error_message = f"{label}{path} value is missing"
    elif error.validator == 'enum' and '' in error.validator_value:
        non_blank_values = [value for value in error.validator_value if value != '']
        non_blank_values_text = f"one of {non_blank_values} or " if non_blank_values else ''
        error_message = f"{label}{path} '{error.instance}' is not {non_blank_values_text}blank"
    elif error.validator == 'enum' or error.validator == 'const':
        error_message = f"{label}{path} {error.message}"
    elif error.validator == 'additionalProperties':
        additional_values = error.instance.get(None, [])
        if additional_values:
            # TODO: Remove hard coded 2
            error_message = f"{label}Additional values are not allowed (expected {2}, got {2 + len(additional_values)})"
    elif error.validator == 'minLength' and error.validator_value == 1:
        # Required string
        error_message = f"{label}{path} should not be blank"
    elif error.validator == 'type' and error.instance == '':
        # Required string or integer
        error_message = f"{label}{path} should not be blank"
    elif error.validator == 'anyOf':
        details = []
        for schema in error.schema['anyOf']:
            try:
                jsonschema.validate(error.instance, schema)
            except ValidationError as e:
                details.append(get_error_message(e, path=path))
        error_message = f"{label}{', '.join(details)}"
    elif error.validator == 'pattern':
        error_message = f"{label}{path} does not match any valid input pattern"
    return error_message

def validate_input_type(row, input_type, label):
    if len(row) < 2:
        raise FileValidationError({label: "Not enough values in row 1 (Require 2)"})
    if row[0] != 'Input Type':
        raise FileValidationError({label: "'Input Type' was expected at row 1 column 1"})
    if row[1] != input_type:
        raise FileValidationError({label: f"Input Type '{input_type}' was expected at row 1 column 2"})

def validate_headers(headers, required_headers, row_num=None):
    """
    This function validates the headers list against the required headers list.
    FileValidationError is raised if there are errors.
    """
    error_messages = []
    count = len(headers)
    required_count = len(required_headers)
    location_text = f'at row {row_num} ' if row_num is not None else ''
    # Add an error message when number of headers is different to number of required headers
    if count > required_count:
        unexpected_headers = list(set(headers) - set(required_headers))
        auxiliary_verb = 'was' if len(unexpected_headers) == 1 else 'were'
        error_messages.append(f"Additional headers are not allowed {location_text}({unexpected_headers} {auxiliary_verb} unexpected)")
    elif count < required_count:
        raise FileValidationError(f"Expected {required_count} headers {location_text}({required_headers}), got {count} ({headers})")
    # Validate value and position of headers 
    # (only when number of headers is greater than or equal to number of required headers)
    for i, required_header in enumerate(required_headers):
        if required_header != headers[i]:
            col_location_text = f'in column {i+1}' if location_text == '' else f'{location_text}column {i+1}'
            error_messages.append(f"'{required_header}' is a required header {col_location_text}")
    if error_messages:
        raise FileValidationError(error_messages)

def validate_data(data, schema, row_num=None):
    """
    This function validates a row of data against the schema.
    FileValidationError is raised if there are errors.
    """
    # TODO: Fix additionalProperties validator for schemas with patternProperties
    # additional_values = data.pop(None, None)
    # if additional_values is not None:
    #     data['None'] = additional_values
    label = f"Row {row_num}: " if row_num is not None else ''
    error_messages = []
    validator = Draft7Validator(schema)
    errors = validator.iter_errors(data)
    for error in errors:
        error_messages.append(get_error_message(error, label))
    if error_messages:
        raise FileValidationError("\n- ".join(error_messages))

def convert_values(data, schema):
    headers = schema['required']
    for header in headers:
        # Leave empty string as it is
        if data[header] == '':
            continue

        # Get property
        property = schema['properties'].get(header, None)
        # Try 'patternProperties' if the key does not exist in 'properties'
        if property is None and 'patternProperties' in schema:
            for pattern in schema['patternProperties'].keys():
                if re.match(pattern, header):
                    property = schema['patternProperties'][pattern]
                    break
        # Skip type conversion if property is still not found
        if property is None:
            continue

        # Get data type(s) of current column
        type = property.get('type', None)
        if type is None:
            types = [d['type'] for d in property.get('anyOf', [])]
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

def validate_csv(filename, input_type=None, var_name=None, valid_var_names=[], label=None):
    print("Validating: " + filename)
    getcontext().prec = 5
    label = 'Unlabelled file' if label is None else label
    eof_error_message = f'Unexpected end of file, please check that the file contain the required sections'

    # Template 01
    if input_type is None or input_type == 'var_name_type':
        try:
            validate_var_name_type(filename)
        except StopIteration:
            raise FileValidationError({label: [eof_error_message]})
        return

    # Get (first) schema
    schema = deepcopy(getattr(schemas, input_type + '_schema'))

    # Add variable name to schema for CSVs in variable information table (templates 02 and 03)
    if var_name is not None:
        schema['properties'][var_name] = {'type': 'integer'}
        schema['required'][schema['required'].index('variable_placeholder')] = var_name

    try:
        validation_function = globals()[f'validate_{input_type}']
        validation_function(filename, input_type, var_name, valid_var_names, label, schema)
    except StopIteration:
        raise FileValidationError({label: [eof_error_message]})


def validate_var_name_type(filename):
    error_messages = []
    schema = getattr(schemas, 'var_name_type_schema')
    label = 'Variable names and types file'
    with open(filename, newline='') as file:
        headers = next(file).strip().split(',')
        try:
            validate_headers(headers, schema['required'])
        except FileValidationError as e:
            raise FileValidationError({label: e.messages})
        dict_reader = csv.DictReader(file, fieldnames=headers, delimiter=',')
        for i, row in enumerate(dict_reader):
            try:
                validate_data(row, schema, i+2)
            except FileValidationError as e:
                error_messages.append(e.message)
        if error_messages:
            raise FileValidationError({label: error_messages})

def validate_univ_tab(filename, input_type, var_name, valid_var_names, label, schema):
    error_messages = []
    with open(filename, newline='') as file:
        # Input type validation
        row1 = next(file).strip().split(',')
        validate_input_type(row1, input_type, label)

        # Preprocessing
        filtered_rows = file

        # Main validation section

        # Headers
        headers = next(filtered_rows).strip().split(',')
        try:
            if valid_var_names:
                placeholder_index = schema['required'].index('variable_placeholder')
                if headers[placeholder_index] in valid_var_names:
                    var_name = headers[placeholder_index]
                    schema['properties'][var_name] = {'type': 'integer'}
                    schema['required'][placeholder_index] = var_name
            validate_headers(headers, schema['required'])
        except FileValidationError as e:
            raise FileValidationError({label: e.messages})

        # Data
        sum = 0
        unique_values = []
        dict_reader = csv.DictReader(filtered_rows, fieldnames=headers, delimiter=',')
        for i, row in enumerate(dict_reader):
            row = convert_values(row, schema)
            try:
                validate_data(row, schema, i+3)
                sum += Decimal(row['Proportion'])
                unique_values.append(row[var_name])
            except FileValidationError as e:
                error_messages.append(e.message)

        # Column validation
        if len(unique_values) != len(set(unique_values)):
            error_messages.append(f"The values in column '{var_name}' must be unique")
        if sum != 1:
            error_messages.append(f"The values in column 'Proportions' must add up to 1 (got {sum})")

        if error_messages:
            raise FileValidationError({label: error_messages})

def validate_cont_var(filename, input_type, var_name, valid_var_names, label, schema):
    error_messages = []
    with open(filename, newline='') as file:
        # Input type validation
        row1 = next(file).strip().split(',')
        validate_input_type(row1, input_type, label)

        # Preprocessing
        filtered_rows = itertools.takewhile(lambda line: line.strip().split(',')[0] != 'Max', file)

        # Main validation section

        # Headers
        headers = next(filtered_rows).strip().split(',')
        try:
            if valid_var_names:
                placeholder_index = schema['required'].index('variable_placeholder')
                if headers[placeholder_index] in valid_var_names:
                    var_name = headers[placeholder_index]
                    schema['properties'][var_name] = {'type': 'integer'}
                    schema['required'][placeholder_index] = var_name
            validate_headers(headers, schema['required'])
        except FileValidationError as e:
            raise FileValidationError({label: e.messages})

        # Data
        sum = 0
        unique_values = []
        dict_reader = csv.DictReader(filtered_rows, fieldnames=headers, delimiter=',')
        for i, row in enumerate(dict_reader):
            row = convert_values(row, schema)
            try:
                validate_data(row, schema, i+3)
                sum += Decimal(row['Proportion'])
                unique_values.append(row[var_name])
            except FileValidationError as e:
                error_messages.append(e.message)

        # Column validation
        if len(unique_values) != len(set(unique_values)):
            error_messages.append(f"The values in column '{var_name}' must be unique")
        if sum >= 1:
            error_messages.append(f"The values in column 'Proportions' must add up to less than 1 (got {sum})")

        if error_messages:
            raise FileValidationError({label: error_messages})

        # Remaining data validation

        schema = getattr(schemas, input_type + '_schema_2')
        file.seek(0)
        filtered_rows = itertools.dropwhile(lambda line: line.strip().split(',')[0] != 'Max', file)
        data = {}
        headers = []
        for row in filtered_rows:
            row = row.strip().split(',')
            data[row[0]] = row[1]
            headers.append(row[0])

        try:
            validate_headers(headers, schema['required'])
        except FileValidationError as e:
            raise FileValidationError({label: e.messages})

        # Get multiple errors
        data = convert_values(data, schema)
        validator = Draft7Validator(schema)
        errors = validator.iter_errors(data)
        for error in errors:
            error_messages.append(get_error_message(error))
        if error_messages:
            raise FileValidationError({label: error_messages})

        if data['Max'] <= data ['Min']:
            raise FileValidationError({label: "Value of 'Max' must be greater than the value of 'Min'"})

def validate_biv_cat(filename, input_type, var_name, valid_var_names, label, schema):
    error_messages = []
    with open(filename, newline='') as file:
        # Input type validation
        row1 = next(file).strip().split(',')
        validate_input_type(row1, input_type, label)

        # Preprocessing
        row2 = next(file).strip().split(',')
        if len(row2) != 3:
            error_messages.append(f"Expected 3 values at row 2, got {len(row2)} ({row2})")
            raise FileValidationError({label: error_messages})
        if row2[0] != '':
            error_messages.append(f"Expected empty cell at row 2 column 1, got '{row2[0]}'")
        if row2[1] not in valid_var_names:
            error_messages.append(f"Expected a valid variable from {valid_var_names} at row 2 column 2, got '{row2[1]}'")
        if row2[2] != '':
            error_messages.append(f"Expected empty cell at row 2 column 3, got '{row2[2]}'")
        if error_messages:
            raise FileValidationError({label: error_messages})
        filtered_rows = file

        # Main validation section

        # Headers
        headers = next(filtered_rows).strip().split(',')
        if len(headers) != 3:
            error_messages.append(f"Expected 3 values at row 3, got {len(headers)} ({headers})")
            raise FileValidationError({label: error_messages})
        placeholder_index = schema['required'].index('variable_placeholder')
        if headers[placeholder_index] in valid_var_names:
            var_name = headers[placeholder_index]
            schema['properties'][var_name] = {'type': 'integer'}
            schema['required'][placeholder_index] = var_name
        else:
            error_messages.append(f"Expected a valid variable from {valid_var_names} at row 3 column 1, got '{headers[placeholder_index]}'")
        int1_index = schema['required'].index('int1')
        if headers[int1_index].isdigit():
            schema['required'][int1_index] = headers[int1_index]
        else:
            error_messages.append(f"Expected an integer at row 3 column 2, got '{headers[int1_index]}'")
        int2_index = schema['required'].index('int2')
        if headers[int2_index].isdigit():
            schema['required'][int2_index] = headers[int2_index]
        else:
            error_messages.append(f"Expected an integer at row 3 column 3, got '{headers[int2_index]}'")
        if error_messages:
            raise FileValidationError({label: error_messages})
        try:
            validate_headers(headers, schema['required'])
        except FileValidationError as e:
            raise FileValidationError({label: e.messages})

        # Data
        sum1 = 0
        sum2 = 0
        dict_reader = csv.DictReader(filtered_rows, fieldnames=headers, delimiter=',')
        for i, row in enumerate(dict_reader):
            row = convert_values(row, schema)
            try:
                validate_data(row, schema, i+4)
                sum1 += Decimal(row[headers[int1_index]])
                sum2 += Decimal(row[headers[int2_index]])
            except FileValidationError as e:
                error_messages.append(e.message)

        # Column validation
        if sum1 != 1:
            error_messages.append(f"The values in column '{headers[int1_index]}' must add up to 1 (got {sum1})")
        if sum2 != 1:
            error_messages.append(f"The values in column '{headers[int2_index]}' must add up to 1 (got {sum2})")

        if error_messages:
            raise FileValidationError({label: error_messages})
        
def validate_csv_05_06(filename, input_type, var_name, valid_var_names, label, schema):
    error_messages = []
    with open(filename, newline='') as file:
        # Input type validation
        row1 = next(file).strip().split(',')
        validate_input_type(row1, input_type, label)

        # Preprocessing
        filtered_rows = file

        # Main validation section

        # Headers
        headers = next(filtered_rows).strip().split(',')
        if len(headers) != 2:
            error_messages.append(f"Expected 2 values at row 2, got {len(headers)} ({headers})")
            raise FileValidationError({label: error_messages})
        var1_index = schema['required'].index('var1')
        var2_index = schema['required'].index('var2')
        if headers[var1_index] in valid_var_names:
            var_name = headers[var1_index]
            schema['properties'][var_name] = {'type': 'integer'}
            schema['required'][var1_index] = var_name
        else:
            error_messages.append(f"Expected a valid variable from {valid_var_names} at row 2 column 1, got '{headers[var1_index]}'")
        if headers[var2_index] in valid_var_names:
            var_name = headers[var2_index]
            schema['properties'][var_name] = {'anyOf': [{'type': 'number'}, {'type': 'string', 'enum': ['']}]}
            schema['required'][var2_index] = var_name
        else:
            error_messages.append(f"Expected a valid variable from {valid_var_names} at row 2 column 2, got '{headers[var2_index]}'")
        if error_messages:
            raise FileValidationError({label: error_messages})
        try:
            validate_headers(headers, schema['required'])
        except FileValidationError as e:
            raise FileValidationError({label: e.messages})

        # Data
        dict_reader = csv.DictReader(filtered_rows, fieldnames=headers, delimiter=',')
        for i, row in enumerate(dict_reader):
            row = convert_values(row, schema)
            try:
                validate_data(row, schema, i+3)
            except FileValidationError as e:
                error_messages.append(e.message)

        if error_messages:
            raise FileValidationError({label: error_messages})

def validate_univ_mean_tab(filename, input_type, var_name, valid_var_names, label, schema):
    validate_csv_05_06(filename, input_type, var_name, valid_var_names, label, schema)

def validate_univ_med_tab(filename, input_type, var_name, valid_var_names, label, schema):
    validate_csv_05_06(filename, input_type, var_name, valid_var_names, label, schema)

def validate_csv_07_08(filename, input_type, var_name, valid_var_names, label, schema, row2_label):
    error_messages = []
    with open(filename, newline='') as file:
        # Input type validation
        row1 = next(file).strip().split(',')
        validate_input_type(row1, input_type, label)

        # Preprocessing
        row2 = next(file).strip().split(',')
        if len(row2) < 2:
            error_messages.append(f"Not enough values in row 2. Require 2, got {len(row2)} ({row2})")
            raise FileValidationError({label: error_messages})
        if row2[0] != row2_label:
            error_messages.append(f"Expected '{row2_label}' at row 2 column 1, got '{row2[0]}'")
        if row2[1] not in valid_var_names:
            error_messages.append(f"Expected a valid variable from {valid_var_names} at row 2 column 2, got '{row2[1]}'")
        for i in range(2, len(row2)):
            if row2[i] != '':
                error_messages.append(f"Expected empty cell at row 2 column {i+1}, got '{row2[i]}'")
        if error_messages:
            raise FileValidationError({label: error_messages})
        row3 = next(file).strip().split(',')
        if len(row3) < 2:
            error_messages.append(f"Not enough values in row 3. Require 2, got {len(row3)} ({row3})")
            raise FileValidationError({label: error_messages})
        if row3[0] != '':
            error_messages.append(f"Expected empty cell at row 3 column 1, got '{row3[0]}'")
        if row3[1] not in valid_var_names:
            error_messages.append(f"Expected a valid variable from {valid_var_names} at row 3 column 2, got '{row3[1]}'")
        for i in range(2, len(row3)):
            if row3[i] != '':
                error_messages.append(f"Expected empty cell at row 3 column {i+1}, got '{row3[i]}'")
        if error_messages:
            raise FileValidationError({label: error_messages})
        filtered_rows = file

        # Main validation section

        # Headers
        headers = next(filtered_rows).strip().split(',')
        if len(headers) < 3:
            error_messages.append(f"Expected 3 or more values at row 4, got {len(headers)} ({headers})")
            raise FileValidationError({label: error_messages})
        placeholder_index = schema['required'].index('variable_placeholder')
        if headers[placeholder_index] in valid_var_names:
            var_name = headers[placeholder_index]
            schema['properties'][var_name] = {'type': 'integer'}
            schema['required'][placeholder_index] = var_name
        else:
            error_messages.append(f"Expected a valid variable from {valid_var_names} at row 4 column 1, got '{headers[placeholder_index]}'")
        for i in range(1, len(headers)):
            if re.match(r'^-?[0-9]+$', headers[i]):
                schema['required'].append(headers[i])
            else:
                error_messages.append(f"Expected an integer at row 4 column {i+1}, got '{headers[i]}'")
        if error_messages:
            raise FileValidationError({label: error_messages})
        try:
            validate_headers(headers, schema['required'])
        except FileValidationError as e:
            raise FileValidationError({label: e.messages})

        # Data
        data_rows = 0
        dict_reader = csv.DictReader(filtered_rows, fieldnames=headers, delimiter=',')
        for i, row in enumerate(dict_reader):
            data_rows += 1
            row = convert_values(row, schema)
            try:
                validate_data(row, schema, i+5)
            except FileValidationError as e:
                error_messages.append(e.message)

        if data_rows == 0:
            error_messages.append(f"There must be one or more rows of data")

        if error_messages:
            raise FileValidationError({label: error_messages})

def validate_biv_mean_tab(filename, input_type, var_name, valid_var_names, label, schema):
    row2_label = 'Means of'
    validate_csv_07_08(filename, input_type, var_name, valid_var_names, label, schema, row2_label)

def validate_biv_med_tab(filename, input_type, var_name, valid_var_names, label, schema):
    row2_label = 'Medians of'
    validate_csv_07_08(filename, input_type, var_name, valid_var_names, label, schema, row2_label)

def validate_csv_09_11(filename, input_type, var_name, valid_var_names, label, schema, row3_label):
    error_messages = []
    with open(filename, newline='') as file:
        # Input type validation
        row1 = next(file).strip().split(',')
        validate_input_type(row1, input_type, label)

        # Preprocessing
        row2 = next(file).strip().split(',')
        if len(row2) < 2:
            error_messages.append(f"Not enough values in row 2. Require 2, got {len(row2)} ({row2})")
            raise FileValidationError({label: error_messages})
        if row2[0] != 'Target':
            error_messages.append(f"Expected 'Target' at row 2 column 1, got '{row2[0]}'")
        if row2[1] not in valid_var_names:
            error_messages.append(f"Expected a valid variable from {valid_var_names} at row 2 column 2, got '{row2[1]}'")
        for i in range(2, len(row2)):
            if row2[i] != '':
                error_messages.append(f"Expected empty cell at row 2 column {i+1}, got '{row2[i]}'")
        if error_messages:
            raise FileValidationError({label: error_messages})
        row3 = next(file).strip().split(',')
        if len(row3) < 2:
            error_messages.append(f"Not enough values in row 3. Require 2, got {len(row3)} ({row3})")
            raise FileValidationError({label: error_messages})
        if row3[0] != row3_label:
            error_messages.append(f"Expected '{row3_label}' at row 3 column 1, got '{row3[0]}'")
        if not re.match(r'^-?[0-9]*\.?[0-9]+$', row3[1]) and row3[1] != '':
            error_messages.append(f"Expected a number or an empty cell at row 3 column 2, got '{row3[1]}'")
        for i in range(2, len(row3)):
            if row3[i] != '':
                error_messages.append(f"Expected empty cell at row 3 column {i+1}, got '{row3[i]}'")
        if error_messages:
            raise FileValidationError({label: error_messages})
        filtered_rows = file

        # Main validation section

        # Headers
        headers = next(filtered_rows).strip().split(',')
        try:
            validate_headers(headers, schema['required'])
        except FileValidationError as e:
            raise FileValidationError({label: e.messages})
        
        # Create reader object
        dict_reader = csv.DictReader(filtered_rows, fieldnames=headers, delimiter=',')

        # Row 5
        const_schema = schemas.reg_constant_schema
        row5 = convert_values(next(dict_reader), const_schema)
        try:
            validate_data(row5, const_schema, i+6)
        except FileValidationError as e:
            error_messages.append(e.message)

        # Data
        data_rows = 0
        schema['properties']['Variables']['enum'] = valid_var_names
        for i, row in enumerate(dict_reader):
            data_rows += 1
            row = convert_values(row, schema)
            try:
                validate_data(row, schema, i+6)
            except FileValidationError as e:
                error_messages.append(e.message)

        if data_rows == 0:
            error_messages.append(f"There must be one or more rows of data")

        if error_messages:
            raise FileValidationError({label: error_messages})

def validate_csv_10_12(filename, input_type, var_name, valid_var_names, label, schema, row3_label):
    error_messages = []
    with open(filename, newline='') as file:
        # Input type validation
        row1 = next(file).strip().split(',')
        validate_input_type(row1, input_type, label)

        # Preprocessing
        row2 = next(file).strip().split(',')
        if len(row2) < 2:
            error_messages.append(f"Not enough values in row 2. Require 2, got {len(row2)} ({row2})")
            raise FileValidationError({label: error_messages})
        if row2[0] != 'Target':
            error_messages.append(f"Expected 'Target' at row 2 column 1, got '{row2[0]}'")
        if row2[1] not in valid_var_names:
            error_messages.append(f"Expected a valid variable from {valid_var_names} at row 2 column 2, got '{row2[1]}'")
        for i in range(2, len(row2)):
            if row2[i] != '':
                error_messages.append(f"Expected empty cell at row 2 column {i+1}, got '{row2[i]}'")
        if error_messages:
            raise FileValidationError({label: error_messages})
        row3 = next(file).strip().split(',')
        if len(row3) < 2:
            error_messages.append(f"Not enough values in row 3. Require 2, got {len(row3)} ({row3})")
            raise FileValidationError({label: error_messages})
        if row3[0] != row3_label:
            error_messages.append(f"Expected '{row3_label}' at row 3 column 1, got '{row3[0]}'")
        if not re.match(r'^-?[0-9]*\.?[0-9]+$', row3[1]) and row3[1] != '':
            error_messages.append(f"Expected a number or an empty cell at row 3 column 2, got '{row3[1]}'")
        for i in range(2, len(row3)):
            if row3[i] != '':
                error_messages.append(f"Expected empty cell at row 3 column {i+1}, got '{row3[i]}'")
        if error_messages:
            raise FileValidationError({label: error_messages})
        filtered_rows = file

        # Main validation section

        # Headers
        headers = next(filtered_rows).strip().split(',')
        try:
            validate_headers(headers, schema['required'])
        except FileValidationError as e:
            raise FileValidationError({label: e.messages})
        
        # Create reader object
        dict_reader = csv.DictReader(filtered_rows, fieldnames=headers, delimiter=',')

        # Row 5
        const_schema = schemas.reg_constant_schema
        row5 = convert_values(next(dict_reader), const_schema)
        try:
            validate_data(row5, const_schema, i+6)
        except FileValidationError as e:
            error_messages.append(e.message)

        # Data
        data_rows = 0
        var_count = 0
        var_ref_count = 0
        joined_var_names = "|".join(valid_var_names)
        schema['properties']['Variables']['pattern'] = f'^({joined_var_names})(_[0-9]+)?(_ref)?$'
        for i, row in enumerate(dict_reader):
            data_rows += 1
            if re.match(f'^({joined_var_names})(_[0-9]+)?$', row['Variables']):
                var_count += 1
            if re.match(f'^({joined_var_names})(_[0-9]+)?(_ref)$', row['Variables']):
                var_ref_count += 1
            # Use const_schema as convert_values() doesn't support schema with if-then-else structure
            row = convert_values(row, const_schema)
            try:
                validate_data(row, schema, i+6)
            except FileValidationError as e:
                error_messages.append(e.message)

        if data_rows == 0:
            error_messages.append(f"There must be one or more rows of data")
        if data_rows != 0 and var_count == 0:
            error_messages.append(f"There must be one or more rows with valid variable names")
        if data_rows != 0 and var_ref_count == 0:
            error_messages.append(f"There must be one or more rows with valid variable names ending in '_ref'")

        if error_messages:
            raise FileValidationError({label: error_messages})

def validate_log_reg(filename, input_type, var_name, valid_var_names, label, schema):
    row3_label = 'Log-Likelihood'
    validate_csv_09_11(filename, input_type, var_name, valid_var_names, label, schema, row3_label)

def validate_log_reg_with_cat(filename, input_type, var_name, valid_var_names, label, schema):
    row3_label = 'Log-Likelihood'
    validate_csv_10_12(filename, input_type, var_name, valid_var_names, label, schema, row3_label)

def validate_lin_reg(filename, input_type, var_name, valid_var_names, label, schema):
    row3_label = 'R-squared'
    validate_csv_09_11(filename, input_type, var_name, valid_var_names, label, schema, row3_label)

def validate_lin_reg_with_cat(filename, input_type, var_name, valid_var_names, label, schema):
    row3_label = 'R-squared'
    validate_csv_10_12(filename, input_type, var_name, valid_var_names, label, schema, row3_label)

def validate_corr_mat(filename, input_type, var_name, valid_var_names, label, schema):
    error_messages = []
    row2_label = 'Correlation'
    corr_type = ['Pearson', 'Kendall', 'Spearman']
    with open(filename, newline='') as file:
        # Input type validation
        row1 = next(file).strip().split(',')
        validate_input_type(row1, input_type, label)

        # Preprocessing
        row2 = next(file).strip().split(',')
        if len(row2) < 2:
            error_messages.append(f"Not enough values in row 2. Require 2, got {len(row2)} ({row2})")
            raise FileValidationError({label: error_messages})
        if row2[0] != row2_label:
            error_messages.append(f"Expected '{row2_label}' at row 2 column 1, got '{row2[0]}'")
        if row2[1] not in corr_type:
            error_messages.append(f"Expected a valid correlation type from {corr_type} at row 2 column 2, got '{row2[1]}'")
        for i in range(2, len(row2)):
            if row2[i] != '':
                error_messages.append(f"Expected empty cell at row 2 column {i+1}, got '{row2[i]}'")
        if error_messages:
            raise FileValidationError({label: error_messages})
        filtered_rows = file

        # Main validation section

        # Headers
        headers = next(filtered_rows).strip().split(',')
        if len(headers) < 3:
            error_messages.append(f"Expected 3 or more values at row 3, got {len(headers)} ({headers})")
            raise FileValidationError({label: error_messages})
        for i in range(1, len(headers)):
            if headers[i] in valid_var_names:
                schema['required'].append(headers[i])
        if error_messages:
            raise FileValidationError({label: error_messages})
        try:
            validate_headers(headers, schema['required'])
        except FileValidationError as e:
            raise FileValidationError({label: e.messages})

        # Data
        data_rows = 0
        var_num = len(headers) - 1 
        joined_var_names = "|".join(valid_var_names)
        schema['properties']['']['pattern'] = f'^{joined_var_names}$'
        schema['patternProperties'][f'^{joined_var_names}$'] = {'type': 'number'}
        dict_reader = csv.DictReader(filtered_rows, fieldnames=headers, delimiter=',')
        for i, row in enumerate(dict_reader):
            data_rows += 1
            row = convert_values(row, schema)
            if data_rows > var_num:
                error_messages.append(f"Expected {var_num} rows of data only")
                raise FileValidationError({label: error_messages})
            if row[''] != headers[i+1]:
                error_messages.append(f"Expected {headers[i+1]} at row {i+4} column 1, got '{row['']}'")
            if row[headers[i+1]] != 1:
                error_messages.append(f"Expected number '1' at row {i+4} column {i+1}, got '{row[headers[i+1]]}'")
            try:
                validate_data(row, schema, i+4)
            except FileValidationError as e:
                error_messages.append(e.message)

        if data_rows < 2:
            error_messages.append(f"There must be two or more rows of data")
        if data_rows < var_num:
            error_messages.append(f"Expected {var_num} rows of data, got {data_rows}")

        if error_messages:
            raise FileValidationError({label: error_messages})

def validate_pca(filename, input_type, var_name, valid_var_names, label, schema):
    error_messages = []
    row2_label = 'KMO'
    row3_label = 'Rotation'
    rotation_type = ['None', 'varimax', 'oblimax', 'quartimax', 'equamax', 'geomin_ort', 'promax', 'oblimin', 'quartimin', 'geomin_obl']
    with open(filename, newline='') as file:
        # Input type validation
        row1 = next(file).strip().split(',')
        validate_input_type(row1, input_type, label)

        # Preprocessing
        row2 = next(file).strip().split(',')
        if len(row2) < 2:
            error_messages.append(f"Not enough values in row 2. Require 2, got {len(row2)} ({row2})")
            raise FileValidationError({label: error_messages})
        if row2[0] != row2_label:
            error_messages.append(f"Expected '{row2_label}' at row 2 column 1, got '{row2[0]}'")
        if row2[1] != '':
            msg = f"Expected a numerical value between 0 and 1 or an empty cell at row 2 column 2, got '{row2[1]}'"
            try:
                row2[1] = float(row2[1])
                if row2[1] < 0 or row2[1] > 1.0:
                    error_messages.append(msg)
            except Exception:
                # Failed to convert
                error_messages.append(msg)
        for i in range(2, len(row2)):
            if row2[i] != '':
                error_messages.append(f"Expected empty cell at row 2 column {i+1}, got '{row2[i]}'")
        if error_messages:
            raise FileValidationError({label: error_messages})
        row3 = next(file).strip().split(',')
        if len(row3) < 2:
            error_messages.append(f"Not enough values in row 3. Require 2, got {len(row3)} ({row3})")
            raise FileValidationError({label: error_messages})
        if row3[0] != row3_label:
            error_messages.append(f"Expected '{row3_label}' at row 3 column 1, got '{row3[0]}'")
        if row3[1] not in rotation_type:
            error_messages.append(f"Expected 'None' or a valid rotation type from {rotation_type} at row 3 column 2, got '{row3[1]}'")
        for i in range(2, len(row3)):
            if row3[i] != '':
                error_messages.append(f"Expected empty cell at row 3 column {i+1}, got '{row3[i]}'")
        if error_messages:
            raise FileValidationError({label: error_messages})
        filtered_rows = itertools.takewhile(lambda line: line.strip().split(',')[0] != '', file)

        # First validation section

        # Headers
        headers = next(filtered_rows).strip().split(',')
        if len(headers) > 2:
            for i in range(2, len(headers)):
                if headers[i] != '':
                    error_messages.append(f"Expected empty cell at row 4 column {i+1}, got '{headers[i]}'")
        if error_messages:
            raise FileValidationError({label: error_messages})
        else:
            headers = headers[:2] if len(headers) > 2 else headers
        try:
            validate_headers(headers, schema['required'])
        except FileValidationError as e:
            raise FileValidationError({label: e.messages})

        # Data
        n_data_rows = 0
        n_data_values = []
        sorted = True
        dict_reader = csv.DictReader(filtered_rows, fieldnames=headers, delimiter=',')
        for i, row in enumerate(dict_reader):
            n_data_rows += 1
            row = convert_values(row, schema)
            try:
                validate_data(row, schema, i+4)
                component = row['Component']
                n_data_values.append(str(component))
                if component != n_data_rows:
                    sorted = False
            except FileValidationError as e:
                error_messages.append(e.message)

        if not sorted:
            error_messages.append(f"Component must be sequentially numbered, starting from 1")

        if error_messages:
            raise FileValidationError({label: error_messages})
        
        # Second validation section

        schema = deepcopy(getattr(schemas, input_type + '_schema_2'))
        filtered_rows = itertools.takewhile(lambda line: line.strip().split(',')[0] != '', file)

        row = next(filtered_rows).strip().split(',')
        row_num = 6 + n_data_rows
        if len(row) < 2:
            error_messages.append(f"Not enough values in row {row_num}. Require 2, got {len(row)} ({row})")
            raise FileValidationError({label: error_messages})
        if row[0] != 'Factor loadings':
            error_messages.append(f"Expected 'Factor loadings' at row {row_num} column 1, got '{row[0]}'")
        if row[1] != 'Component':
            error_messages.append(f"Expected 'Component' at row {row_num} column 2, got '{row[1]}'")
        for i in range(2, len(row)):
            if row[i] != '':
                error_messages.append(f"Expected empty cell at row {row_num} column {i+1}, got '{row[i]}'")
        if error_messages:
            raise FileValidationError({label: error_messages})

        # Headers
        headers = next(filtered_rows).strip().split(',')
        col_count = n_data_rows + 1
        row_num += 1 
        if len(headers) != col_count:
            error_messages.append(f"Expected {col_count} values at row {row_num}, got {len(headers)} ({headers})")
            raise FileValidationError({label: error_messages})
        schema['required'] += n_data_values
        try:
            validate_headers(headers, schema['required'], row_num)
        except FileValidationError as e:
            raise FileValidationError({label: e.messages})

        # Data
        v_data_rows = 0
        joined_var_names = "|".join(valid_var_names)
        schema['properties']['Variable']['pattern'] = f'^{joined_var_names}$'
        dict_reader = csv.DictReader(filtered_rows, fieldnames=headers, delimiter=',')
        for i, row in enumerate(dict_reader):
            v_data_rows += 1
            row = convert_values(row, schema)
            try:
                validate_data(row, schema, row_num+1+i)
            except FileValidationError as e:
                error_messages.append(e.message)

        if error_messages:
            raise FileValidationError({label: error_messages})
        
        # Third validation section (Optional)

        schema = deepcopy(getattr(schemas, input_type + '_schema_3'))
        filtered_rows = file

        # Headers
        headers = next(filtered_rows).strip().split(',')
        row_num += v_data_rows + 2
        if len(headers) != col_count:
            error_messages.append(f"Expected {col_count} values at row {row_num}, got {len(headers)} ({headers})")
            raise FileValidationError({label: error_messages})
        schema['required'] += n_data_values
        try:
            validate_headers(headers, schema['required'], row_num)
        except FileValidationError as e:
            raise FileValidationError({label: e.messages})

        # Data
        data_rows = 0
        sorted = True
        dict_reader = csv.DictReader(filtered_rows, fieldnames=headers, delimiter=',')
        for i, row in enumerate(dict_reader):
            data_rows += 1
            row = convert_values(row, schema)
            try:
                validate_data(row, schema, row_num+1+i)
                if row['Correlation between'] != data_rows:
                    sorted = False
            except FileValidationError as e:
                error_messages.append(e.message)

        if data_rows != n_data_rows:
            error_messages.append(f"There must be {n_data_rows} rows of data from row {row_num+1}")
        if not sorted:
            error_messages.append(f"Values in column 1 from row {row_num+1} must be sequentially numbered, starting from 1")

        if error_messages:
            raise FileValidationError({label: error_messages})

def validate_k_means(filename, input_type, var_name, valid_var_names, label, schema):
    error_messages = []
    row2_1 = 'Final cluster centres'
    row2_2 = 'Cluster'
    with open(filename, newline='') as file:
        # Input type validation
        row1 = next(file).strip().split(',')
        validate_input_type(row1, input_type, label)

        # Preprocessing
        row2 = next(file).strip().split(',')
        if len(row2) < 2:
            error_messages.append(f"Not enough values in row 2. Require 2, got {len(row2)} ({row2})")
            raise FileValidationError({label: error_messages})
        if row2[0] != row2_1:
            error_messages.append(f"Expected '{row2_1}' at row 2 column 1, got '{row2[0]}'")
        if row2[1] != row2_2:
            error_messages.append(f"Expected '{row2_2}' at row 2 column 1, got '{row2[1]}'")
        for i in range(2, len(row2)):
            if row2[i] != '':
                error_messages.append(f"Expected empty cell at row 2 column {i+1}, got '{row2[i]}'")
        if error_messages:
            raise FileValidationError({label: error_messages})
        filtered_rows = itertools.takewhile(lambda line: line.strip().split(',')[0] != '', file)

        # First validation section

        # Headers
        headers = next(filtered_rows).strip().split(',')
        if len(headers) < 3:
            error_messages.append(f"Expected 3 or more values at row 3, got {len(headers)} ({headers})")
            raise FileValidationError({label: error_messages})
        for i in range(1, len(headers)):
            if re.match(r'^-?[0-9]+$', headers[i]):
                schema['required'].append(str(i))
            else:
                error_messages.append(f"Expected an integer at row 3 column {i+1}, got '{headers[i]}'")
        if error_messages:
            raise FileValidationError({label: error_messages})
        try:
            validate_headers(headers, schema['required'])
        except FileValidationError as e:
            raise FileValidationError({label: e.messages})

        # Data
        data_rows = 0
        joined_var_names = "|".join(valid_var_names)
        schema['properties']['Variable']['pattern'] = f'^{joined_var_names}$'
        dict_reader = csv.DictReader(filtered_rows, fieldnames=headers, delimiter=',')
        for i, row in enumerate(dict_reader):
            data_rows += 1
            row = convert_values(row, schema)
            try:
                validate_data(row, schema, 4+i)
            except FileValidationError as e:
                error_messages.append(e.message)

        if error_messages:
            raise FileValidationError({label: error_messages})
        
        # Second validation section

        schema = getattr(schemas, input_type + '_schema_2')
        filtered_rows = file

        # Headers
        headers = next(filtered_rows).strip().split(',')
        row_num = data_rows+5
        if len(headers) < 3:
            error_messages.append(f"Expected 3 or more values at row {row_num}, got {len(headers)} ({headers})")
            raise FileValidationError({label: error_messages})
        try:
            validate_headers(headers, schema['required'], row_num)
        except FileValidationError as e:
            raise FileValidationError({label: e.messages})

        # Data
        data_rows = 0
        sorted = True
        dict_reader = csv.DictReader(filtered_rows, fieldnames=headers, delimiter=',')
        for i, row in enumerate(dict_reader):
            data_rows += 1
            row = convert_values(row, schema)
            try:
                validate_data(row, schema, row_num+1+i)
                if row['Cluster'] != data_rows:
                    sorted = False
            except FileValidationError as e:
                error_messages.append(e.message)

        if data_rows < 2:
            error_messages.append(f"There must be two or more rows of data from row {row_num+1}")
        if not sorted:
            error_messages.append(f"Values in column 2 from row {row_num+1} must be sequentially numbered, starting from 1")

        if error_messages:
            raise FileValidationError({label: error_messages})
