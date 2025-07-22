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
         or all be analytical output files (templates 02-15), they cannot be mixed.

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
        error_message = f"{label}{path} '{error.instance}' does not match any valid input pattern ({error.validator_value})"
    return error_message

def validate_row_length(row, min_cols, label, row_num):
    if len(row) < min_cols:
        raise FileValidationError({label: [f"Not enough values in row {row_num}. Require {min_cols}, got {len(row)} ({row})"]})

def validate_row(row, expected_values, label, row_num, expected_types=None):
    """
    This function validates a row in the csv file against the expected values list.
    FileValidationError is raised if there are errors.
    """
    min_cols = len(expected_values)
    validate_row_length(row, min_cols, label, row_num)

    error_messages = []
    padded_values = expected_values + [''] * (len(row) - min_cols)
    expected_types = [None] * len(padded_values) if expected_types is None else expected_types
    for i, value in enumerate(padded_values):
        if isinstance(value, re.Pattern):
            if not re.match(value, row[i]):
                expected_type = f'a value matching regex \'{value.pattern}\'' if expected_types[i] is None else expected_types[i]
                error_messages.append(f"Expected {expected_type} at row {row_num} column {i+1}, got '{row[i]}'")
        elif isinstance(value, list):
            if row[i] not in value:
                expected_type = 'a valid variable' if expected_types[i] is None else expected_types[i]
                error_messages.append(f"Expected {expected_type} from {value} at row {row_num} column {i+1}, got '{row[i]}'")
        else:
            if row[i] != value:
                value = 'empty cell' if value == '' else f'\'{value}\''
                error_messages.append(f"Expected {value} at row {row_num} column {i+1}, got '{row[i]}'")
    if error_messages:
        raise FileValidationError({label: error_messages})

def validate_data(data, schema, row_num=None):
    """
    This function validates a row of data against the schema.
    FileValidationError is raised if there are errors.
    """
    label = f"Row {row_num}: " if row_num is not None else ''
    error_messages = []

    # Handle additional values
    additional_values = data.pop(None, [])
    additional_values = [value for value in additional_values if value != '']
    if len(additional_values) > 0:
        raise FileValidationError(f"{label}Additional non-empty values are not allowed (got {additional_values})")

    validator = Draft7Validator(schema)
    errors = validator.iter_errors(data)
    for error in errors:
        error_messages.append(get_error_message(error, label))
    if error_messages:
        raise FileValidationError("\n- ".join(set(error_messages)))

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

    try:
        validation_function = globals()[f'validate_{input_type}']
        with open(filename, newline='') as file:
            # Input type validation
            row1 = next(file).strip().split(',')
            validate_row(row1, ['Input Type', input_type], label=label, row_num=1)

            validation_function(file, input_type, var_name, valid_var_names, label, schema)
    except StopIteration:
        raise FileValidationError({label: [eof_error_message]})


def validate_var_name_type(filename):
    error_messages = []
    schema = getattr(schemas, 'var_name_type_schema')
    label = 'Variable names and types file'
    with open(filename, newline='') as file:
        headers = next(file).strip().split(',')
        validate_row(headers, schema['required'], label=label, row_num=1)
        dict_reader = csv.DictReader(file, fieldnames=schema['required'], delimiter=',')
        for i, row in enumerate(dict_reader):
            try:
                validate_data(row, schema, i+2)
            except FileValidationError as e:
                error_messages.append(e.message)
        if error_messages:
            raise FileValidationError({label: error_messages})

def validate_univ_tab(file, input_type, var_name, valid_var_names, label, schema):
    error_messages = []

    # Preprocessing
    filtered_rows = file

    # Main validation section

    # Headers
    headers = next(filtered_rows).strip().split(',')
    if var_name is None:
        validate_row(headers, [valid_var_names] + schema['required'][1:3], label=label, row_num=3)
        var_name = headers[0]
    schema['properties'][var_name] = {'type': 'integer'}
    schema['required'][0] = var_name
    validate_row(headers, schema['required'], label=label, row_num=3)

    # Data
    sum = 0
    unique_values = []
    dict_reader = csv.DictReader(filtered_rows, fieldnames=schema['required'], delimiter=',')
    for i, row in enumerate(dict_reader):
        row = convert_values(row, schema)
        try:
            validate_data(row, schema, i+3)
            sum += Decimal(row['Proportion']) # Prevent floating point arithmetic issues
            unique_values.append(row[var_name])
        except FileValidationError as e:
            error_messages.append(e.message)

    # Column validation
    values_count = len(unique_values)
    max_rounding_error = Decimal(values_count) * Decimal(0.005)
    if values_count != len(set(unique_values)):
        error_messages.append(f"The values in column '{var_name}' must be unique")
    if abs(sum-Decimal(1)) > max_rounding_error:
        error_messages.append(f"The values in column 'Proportions' must add up to 1 (got {sum}), give or take some rounding error ({max_rounding_error})")

    if error_messages:
        raise FileValidationError({label: error_messages})

def validate_cont_var(file, input_type, var_name, valid_var_names, label, schema):
    error_messages = []

    # Preprocessing
    filtered_rows = itertools.takewhile(lambda line: line.strip().split(',')[0] != 'Max', file)

    # Main validation section

    # Headers
    headers = next(filtered_rows).strip().split(',')
    if var_name is None:
        validate_row(headers, [valid_var_names] + schema['required'][1:3], label=label, row_num=3)
        var_name = headers[0]
    schema['properties'][var_name] = {'type': 'integer'}
    schema['required'][0] = var_name
    validate_row(headers, schema['required'], label=label, row_num=3)

    # Data
    sum = 0
    unique_values = []
    dict_reader = csv.DictReader(filtered_rows, fieldnames=schema['required'], delimiter=',')
    for i, row in enumerate(dict_reader):
        row = convert_values(row, schema)
        try:
            validate_data(row, schema, i+3)
            sum += Decimal(row['Proportion']) # Prevent floating point arithmetic issues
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

    row_num = len(unique_values) + 3
    padded_headers = headers + [None] * (len(schema['required']) - len(headers))
    for i, required_header in enumerate(schema['required']):
        if padded_headers[i] != required_header:
            error_messages.append(f"Expected \'{required_header}\' at row {row_num+i} column 1, got '{padded_headers[i]}'")
    additional_count = len(padded_headers) - len(schema['required'])
    if additional_count != 0:
        error_messages.append(f"Additional rows are not allowed (row {row_num+6} to {row_num+5+additional_count})")
    if error_messages:
        raise FileValidationError({label: error_messages})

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

def validate_biv_cat(file, input_type, var_name, valid_var_names, label, schema):
    error_messages = []

    # Preprocessing
    row2 = next(file).strip().split(',')
    validate_row(row2, ['', valid_var_names, ''], label, 2)
    filtered_rows = file

    # Main validation section

    # Headers
    headers = next(filtered_rows).strip().split(',')
    pattern = re.compile(r'^[0-9]+$')
    validate_row(headers, [valid_var_names, pattern, pattern], label=label, row_num=3, expected_types=[None, 'a positive integer', 'a positive integer'])
    schema['properties'][headers[0]] = {'type': 'integer'}
    schema['required'] = headers[:3]
    validate_row(headers, schema['required'], label=label, row_num=3)

    # Data
    sum1 = 0
    sum2 = 0
    data_rows = 0
    dict_reader = csv.DictReader(filtered_rows, fieldnames=schema['required'], delimiter=',')
    for i, row in enumerate(dict_reader):
        row = convert_values(row, schema)
        try:
            validate_data(row, schema, i+4)
            # Prevent floating point arithmetic issues
            sum1 += Decimal(row[headers[1]])
            sum2 += Decimal(row[headers[2]])
            data_rows += 1
        except FileValidationError as e:
            error_messages.append(e.message)

    # Column validation
    max_rounding_error = Decimal(data_rows*2) * Decimal(0.005)
    for sum, header in zip([sum1, sum2], headers[1:2]):
        if abs(sum-Decimal(1)) > max_rounding_error:
            error_messages.append(f"The values in column '{header}' must add up to 1 (got {sum}), give or take some rounding error ({max_rounding_error})")

    if error_messages:
        raise FileValidationError({label: error_messages})
        
def validate_csv_05_06(file, input_type, var_name, valid_var_names, label, schema):
    error_messages = []

    # Preprocessing
    filtered_rows = file

    # Main validation section

    # Headers
    headers = next(filtered_rows).strip().split(',')
    validate_row(headers, [valid_var_names, valid_var_names], label=label, row_num=2)
    schema['properties'][headers[0]] = {'type': 'integer'}
    schema['properties'][headers[1]] = {'anyOf': [{'type': 'number'}, {'type': 'string', 'enum': ['']}]}
    schema['required'] = headers[:2]
    validate_row(headers, schema['required'], label=label, row_num=2)

    # Data
    dict_reader = csv.DictReader(filtered_rows, fieldnames=schema['required'], delimiter=',')
    for i, row in enumerate(dict_reader):
        row = convert_values(row, schema)
        try:
            validate_data(row, schema, i+3)
        except FileValidationError as e:
            error_messages.append(e.message)

    if error_messages:
        raise FileValidationError({label: error_messages})

def validate_univ_mean_tab(file, input_type, var_name, valid_var_names, label, schema):
    validate_csv_05_06(file, input_type, var_name, valid_var_names, label, schema)

def validate_univ_med_tab(file, input_type, var_name, valid_var_names, label, schema):
    validate_csv_05_06(file, input_type, var_name, valid_var_names, label, schema)

def validate_csv_07_08(file, input_type, var_name, valid_var_names, label, schema, row2_label):
    error_messages = []

    # Preprocessing
    row2 = next(file).strip().split(',')
    validate_row(row2, [row2_label, valid_var_names], label=label, row_num=2)
    row3 = next(file).strip().split(',')
    validate_row(row3, ['', valid_var_names], label=label, row_num=3)
    filtered_rows = file

    # Main validation section

    # Headers
    headers = next(filtered_rows).strip().split(',')
    validate_row_length(headers, 3, label=label, row_num=4)
    pattern = re.compile(r'^-?[0-9]+$')
    pattern_count = len(list(itertools.takewhile(lambda v: v != '', headers[1:])))
    expected_values = [valid_var_names] + [pattern] * pattern_count
    expected_types = [None] + ['an integer'] * pattern_count
    validate_row(headers, expected_values, label=label, row_num=4, expected_types=expected_types)
    schema['properties'][headers[0]] = {'type': 'integer'}
    schema['required'] = headers[:1+pattern_count]
    validate_row(headers, schema['required'], label=label, row_num=4)

    # Data
    data_rows = 0
    dict_reader = csv.DictReader(filtered_rows, fieldnames=schema['required'], delimiter=',')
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

def validate_biv_mean_tab(file, input_type, var_name, valid_var_names, label, schema):
    row2_label = 'Means of'
    validate_csv_07_08(file, input_type, var_name, valid_var_names, label, schema, row2_label)

def validate_biv_med_tab(file, input_type, var_name, valid_var_names, label, schema):
    row2_label = 'Medians of'
    validate_csv_07_08(file, input_type, var_name, valid_var_names, label, schema, row2_label)

def validate_csv_09_11(file, input_type, var_name, valid_var_names, label, schema, row3_label):
    error_messages = []

    # Preprocessing
    row2 = next(file).strip().split(',')
    validate_row(row2, ['Target', valid_var_names], label=label, row_num=2)
    row3 = next(file).strip().split(',')
    pattern = re.compile(r'^-?([0-9]*\.?[0-9]+)|([0-9]+\.?[0-9]*)$|^$')
    validate_row(row3, [row3_label, pattern], label=label, row_num=3, expected_types=[None, 'a numerical value or an empty cell'])
    filtered_rows = file

    # Main validation section

    # Headers
    headers = next(filtered_rows).strip().split(',')
    validate_row(headers, schema['required'], label, row_num=4)
    
    # Create reader object
    dict_reader = csv.DictReader(filtered_rows, fieldnames=schema['required'], delimiter=',')

    # Row 5
    const_schema = schemas.reg_constant_schema
    row5 = convert_values(next(dict_reader), const_schema)
    try:
        validate_data(row5, const_schema, 5)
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

def validate_csv_10_12(file, input_type, var_name, valid_var_names, label, schema, row3_label):
    error_messages = []

    # Preprocessing
    row2 = next(file).strip().split(',')
    validate_row(row2, ['Target', valid_var_names], label=label, row_num=2)
    row3 = next(file).strip().split(',')
    pattern = re.compile(r'^-?([0-9]*\.?[0-9]+)|([0-9]+\.?[0-9]*)$|^$')
    validate_row(row3, [row3_label, pattern], label=label, row_num=3, expected_types=[None, 'a numerical value or an empty cell'])
    filtered_rows = file

    # Main validation section

    # Headers
    headers = next(filtered_rows).strip().split(',')
    validate_row(headers, schema['required'], label, row_num=4)
    
    # Create reader object
    dict_reader = csv.DictReader(filtered_rows, fieldnames=schema['required'], delimiter=',')

    # Row 5
    const_schema = schemas.reg_constant_schema
    row5 = convert_values(next(dict_reader), const_schema)
    try:
        validate_data(row5, const_schema, 5)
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

def validate_log_reg(file, input_type, var_name, valid_var_names, label, schema):
    row3_label = 'Log-Likelihood'
    validate_csv_09_11(file, input_type, var_name, valid_var_names, label, schema, row3_label)

def validate_log_reg_with_cat(file, input_type, var_name, valid_var_names, label, schema):
    row3_label = 'Log-Likelihood'
    validate_csv_10_12(file, input_type, var_name, valid_var_names, label, schema, row3_label)

def validate_lin_reg(file, input_type, var_name, valid_var_names, label, schema):
    row3_label = 'R-squared'
    validate_csv_09_11(file, input_type, var_name, valid_var_names, label, schema, row3_label)

def validate_lin_reg_with_cat(file, input_type, var_name, valid_var_names, label, schema):
    row3_label = 'R-squared'
    validate_csv_10_12(file, input_type, var_name, valid_var_names, label, schema, row3_label)

def validate_corr_mat(file, input_type, var_name, valid_var_names, label, schema):
    error_messages = []
    row2_label = 'Correlation'
    corr_type = ['Pearson', 'Kendall', 'Spearman']

    # Preprocessing
    row2 = next(file).strip().split(',')
    validate_row(row2, [row2_label, corr_type], label=label, row_num=2, expected_types=[None, 'a valid correlation type'])
    filtered_rows = file

    # Main validation section

    # Headers
    headers = next(filtered_rows).strip().split(',')
    validate_row_length(headers, min_cols=3, label=label, row_num=3)
    var_count = len(list(itertools.takewhile(lambda v: v != '', headers[1:])))
    validate_row(headers, [''] + [valid_var_names] * var_count, label=label, row_num=3)
    schema['required'] = headers[:1+var_count]
    validate_row(headers, schema['required'], label=label, row_num=3)

    # Data
    data_rows = 0
    joined_var_names = "|".join(valid_var_names)
    schema['properties']['']['enum'] = valid_var_names
    schema['patternProperties'][f'^{joined_var_names}$'] = {'anyOf': [{'type': 'number'}, {'type': 'string', 'enum': ['']}]}
    dict_reader = csv.DictReader(filtered_rows, fieldnames=schema['required'], delimiter=',')
    for i, row in enumerate(dict_reader):
        data_rows += 1
        row = convert_values(row, schema)
        if data_rows > var_count:
            error_messages.append(f"Expected {var_count} rows of data only")
            raise FileValidationError({label: error_messages})
        try:
            validate_data(row, schema, i+4)
            if row[''] != headers[i+1]:
                error_messages.append(f"Expected {headers[i+1]} at row {i+4} column 1, got '{row['']}'")
            if row[headers[i+1]] != 1:
                error_messages.append(f"Expected number '1' at row {i+4} column {i+1}, got '{row[headers[i+1]]}'")
            for header in headers[i+2:]:
                if row[header] == '':
                    error_messages.append(f"Row {i+4}: {header} should not be blank")
        except FileValidationError as e:
            error_messages.append(e.message)

    if data_rows < 2:
        error_messages.append(f"There must be two or more rows of data")
    if data_rows < var_count:
        error_messages.append(f"Expected {var_count} rows of data, got {data_rows}")

    if error_messages:
        raise FileValidationError({label: error_messages})

def validate_pca(file, input_type, var_name, valid_var_names, label, schema):
    error_messages = []
    row2_label = 'KMO'
    row3_label = 'Rotation'
    rotation_type = ['None', 'varimax', 'oblimax', 'quartimax', 'equamax', 'geomin_ort', 'promax', 'oblimin', 'quartimin', 'geomin_obl']

    # Preprocessing
    row2 = next(file).strip().split(',')
    pattern = re.compile(r'^-?([0-9]*\.?[0-9]+)|([0-9]+\.?[0-9]*)$|^$')
    expected_types = [None, 'a numerical value between 0 and 1 or an empty cell']
    validate_row(row2, [row2_label, pattern], label=label, row_num=2, expected_types=expected_types)
    row2[1] = float(row2[1])
    if row2[1] < 0 or row2[1] > 1.0:
        error_messages.append(f"Expected {expected_types[1]} at row 2 column 2, got '{row2[1]}'")
        raise FileValidationError({label: error_messages})
    row3 = next(file).strip().split(',')
    validate_row(row3, [row3_label, rotation_type], label=label, row_num=3, expected_types=[None, 'a valid rotation type'])
    filtered_rows = itertools.takewhile(lambda line: line.strip().split(',')[0] != '', file)

    # First validation section

    # Headers
    headers = next(filtered_rows).strip().split(',')
    validate_row(headers, schema['required'], label=label, row_num=4)

    # Data
    n_data_rows = 0
    n_data_values = []
    sorted = True
    dict_reader = csv.DictReader(filtered_rows, fieldnames=schema['required'], delimiter=',')
    for i, row in enumerate(dict_reader):
        n_data_rows += 1
        row = convert_values(row, schema)
        try:
            validate_data(row, schema, i+5)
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
    validate_row(row, ['Factor loadings', 'Component'], label=label, row_num=row_num)

    # Headers
    headers = next(filtered_rows).strip().split(',')
    row_num += 1 
    schema['required'] += n_data_values
    validate_row(headers, schema['required'], label=label, row_num=row_num)

    # Data
    v_data_rows = 0
    schema['properties']['Variable']['enum'] = valid_var_names
    dict_reader = csv.DictReader(filtered_rows, fieldnames=schema['required'], delimiter=',')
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
    try:
        headers = next(filtered_rows).strip().split(',')
    except StopIteration:
        # No optional section
        return
    row_num += v_data_rows + 2
    schema['required'] += n_data_values
    validate_row(headers, schema['required'], label=label, row_num=row_num)

    # Data
    data_rows = 0
    sorted = True
    dict_reader = csv.DictReader(filtered_rows, fieldnames=schema['required'], delimiter=',')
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
        error_messages.append(f"There must be exactly {n_data_rows} rows of data from row {row_num+1}")
    if not sorted:
        error_messages.append(f"Values in column 1 from row {row_num+1} must be sequentially numbered, starting from 1")

    if error_messages:
        raise FileValidationError({label: error_messages})

def validate_k_means(file, input_type, var_name, valid_var_names, label, schema):
    error_messages = []

    # Preprocessing
    row2 = next(file).strip().split(',')
    validate_row(row2, [['Final cluster centres', 'Final cluster centers'], 'Cluster'], label=label, row_num=2, expected_types=['a valid label'])
    filtered_rows = itertools.takewhile(lambda line: line.strip().split(',')[0] != '', file)

    # First validation section

    # Headers
    headers = next(filtered_rows).strip().split(',')
    validate_row_length(headers, 3, label=label, row_num=3)
    int_count = len(list(itertools.takewhile(lambda v: v != '', headers[1:])))
    schema['required'] += [str(i) for i in range(1, int_count+1)]
    validate_row(headers, schema['required'], label=label, row_num=3)

    # Data
    data_rows = 0
    schema['properties']['Variable']['enum'] = valid_var_names
    dict_reader = csv.DictReader(filtered_rows, fieldnames=schema['required'], delimiter=',')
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
    validate_row(headers, schema['required'], label=label, row_num=row_num)

    # Data
    data_rows = 0
    sorted = True
    dict_reader = csv.DictReader(filtered_rows, fieldnames=schema['required'], delimiter=',')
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
