# SPDX-FileCopyrightText: 2024 - 2025 University of Manchester
#
# SPDX-License-Identifier: apache-2.0

import os 
import pytest

from copy import deepcopy
from decimal import getcontext
from io import StringIO
from pathlib import Path

from ..utils import validators, schemas
from ..utils.exceptions import FileValidationError
from ..models.file import FileModel

getcontext().prec = 5


class TestValidators:
    def setup_method(self, method):
        current_path = os.path.dirname(os.path.realpath(__file__))
        self.data_path = os.path.join(current_path, '../../..', 'data/test')

    def test_validate_multiple_files_valid_var_info_files(self):
        files = []
        file_types = ['univ_tab', 'cont_var']
        var_names = ['AGE', 'HEIGHT']
        for file_type, var_name in zip(file_types, var_names):
            path = os.path.join(self.data_path, f'valid/{var_name}.csv')
            type = FileModel.Type.from_uid(file_type)
            files.append(FileModel(path, type, var_name=var_name))
        assert validators.validate_multiple_files(files) is None
    
    def test_validate_multiple_files_invalid_var_info_files(self):
        files = []
        file_ids = ['02', '03']
        file_types = ['univ_tab', 'cont_var']
        var_names = ['AGE', 'HEIGHT']
        for file_id, file_type, var_name in zip(file_ids, file_types, var_names):
            path = os.path.join(self.data_path, f'invalid/{file_id}_invalid_variable.csv')
            type = FileModel.Type.from_uid(file_type)
            files.append(FileModel(path, type, var_name=var_name))
        with pytest.raises(FileValidationError) as excinfo:
            validators.validate_multiple_files(files)
        assert "Expected 'AGE' at row 3 column 1, got 'UNKNOWN'" in str(excinfo.value)
        assert "Expected 'HEIGHT' at row 3 column 1, got 'UNKNOWN'" in str(excinfo.value)

    def test_validate_multiple_files_valid_analytical_output_files(self):
        files = []
        file_ids = ['05', '06']
        file_types = ['univ_mean_tab', 'univ_med_tab']
        for file_id, file_type in zip(file_ids, file_types):
            path = os.path.join(self.data_path, f'valid/{file_id}_{file_type}.csv')
            type = FileModel.Type.from_uid(file_type)
            files.append(FileModel(path, type))
        assert validators.validate_multiple_files(files, True, ['ETHGROUP', 'PAY']) is None

    def test_validate_multiple_files_invalid_analytical_output_files(self):
        files = []
        file_ids = ['05', '06']
        file_types = ['univ_mean_tab', 'univ_med_tab']
        for file_id, file_type in zip(file_ids, file_types):
            path = os.path.join(self.data_path, f'invalid/{file_id}_invalid_variable.csv')
            type = FileModel.Type.from_uid(file_type)
            files.append(FileModel(path, type))
        with pytest.raises(FileValidationError) as excinfo:
            validators.validate_multiple_files(files, True, ['ETHGROUP', 'PAY'])
        assert "got 'UNKNOWN'" in str(excinfo.value)

    def test_validate_csv_valid(self):
        path = os.path.join(self.data_path, 'valid/01_var_names_and_types.csv')
        assert validators.validate_csv(path) is None
        path = os.path.join(self.data_path, 'valid/02_univ_tab.csv')
        assert validators.validate_csv(path, input_type='univ_tab', var_name='AREAP') is None
        path = os.path.join(self.data_path, 'valid/03_cont_var.csv')
        assert validators.validate_csv(path, input_type='cont_var', valid_var_names=['PAY']) is None

    @pytest.mark.parametrize("filename, input_type, errors", [
        ("invalid_row1_1.csv", "pca", ["Expected 'Input Type' at row 1 column 1", "Expected 'pca' at row 1 column 2"]),
        ("invalid_row1_1.csv", "var_name_type", ["Expected 'Variable_name' at row 1 column 1", "Expected 'Type' at row 1 column 2"]),
        ("invalid_row1_2.csv", "var_name_type", ["Not enough values in row 1. Require 2, got 1 (['Input Type'])"]),
        ("01_invalid_header.csv", "var_name_type", ["Expected 'Type' at row 1 column 2", "Expected empty cell at row 1 column 3"]),
    ], ids=["invalid_values", "invalid_values-template01", "insufficient_values", "excess_values"])
    def test_validate_csv_invalid_row1(self, filename, input_type, errors):
        path = os.path.join(self.data_path, 'invalid', filename)
        with pytest.raises(FileValidationError) as excinfo:
            validators.validate_csv(path, input_type=input_type, var_name=None, valid_var_names=[], label=None)
        for error in errors:
            assert error in str(excinfo.value)
    
    def test_validate_csv_invalid_eof(self, tmp_path):
        file = tmp_path / 'eof.txt'
        file.write_text("")  
        path = str(file)
        error_msg = "Unexpected end of file, please check that the file contain the required sections"
        with pytest.raises(FileValidationError) as excinfo:
            validators.validate_csv(path)
        assert error_msg in str(excinfo.value)
        with pytest.raises(FileValidationError) as excinfo:
            validators.validate_csv(path, input_type='univ_tab', var_name='AREAP')
        assert error_msg in str(excinfo.value)


class TestTemplate01Validation:
    def setup_method(self, method):
        current_path = os.path.dirname(os.path.realpath(__file__))
        self.data_path = os.path.join(current_path, '../../..', 'data/test')

    @pytest.mark.parametrize("filename, valid, errors", [
        # Valid
        ("01_var_names_and_types.csv", True, None),
        # Invalid
        ("01_invalid_header.csv", False, ["Expected 'Type' at row 1 column 2", "got 'Header3'"]),
        ("01_invalid_data.csv", False, [
            "Row 2: Type 'Int'", 
            "Row 4: Type 'Cat'", 
            "Row 5: Type 'Cont'", 
            "Row 6: Additional non-empty values are not allowed", 
            "Row 7", 
            "Row 8: Variable_name should not be blank", 
            "Row 9: Type ''",
            "Row 10: Type value is missing"
        ]),
    ], ids=["valid", "invalid_row1", "invalid_data"])
    def test_validate_var_name_type_with_data_files(self, filename, valid, errors):
        path = os.path.join(self.data_path, 'valid' if valid else 'invalid', filename)
        if not valid:
            with pytest.raises(FileValidationError) as excinfo:
                validators.validate_var_name_type(path)
            for error in errors:
                assert error in str(excinfo.value)
        else:
            assert validators.validate_var_name_type(path) is None


class TestTemplate02Validation:
    def setup_method(self, method):
        current_path = os.path.dirname(os.path.realpath(__file__))
        self.data_path = os.path.join(current_path, '../../..', 'data/test')
        self.input_type = 'univ_tab'
        self.valid_var_names = ['AGE', 'AREAP', 'CARS', 'ETHGROUP', 'LTILL', 'SEX', 'TENURE']
        self.label = 'Template 2'
        self.schema = deepcopy(getattr(schemas, self.input_type + '_schema'))

    @pytest.mark.parametrize("filename, valid, var_name, errors", [
        # Valid
        ("02_univ_tab.csv", True, "AREAP", None),
        ("02_univ_tab_rounding_1.csv", True, "AREAP", None),
        ("02_univ_tab_rounding_2.csv", True, "AREAP", None),
        ("AGE.csv", True, "AGE", None),
        ("AREAP.csv", True, "AREAP", None),
        ("CARS.csv", True, "CARS", None),
        ("ETHGROUP.csv", True, "ETHGROUP", None),
        ("LTILL.csv", True, "LTILL", None),
        ("SEX.csv", True, "SEX", None),
        ("TENURE.csv", True, "TENURE", None),
        # Invalid
        ("02_invalid_variable.csv", False, "AGE", ["Expected 'AGE' at row 3 column 1, got 'UNKNOWN'"]),
        ("02_invalid_rounding_1.csv", False, "AREAP", ["must add up to 1 (got 1.051", "rounding error (0.050000)"]),
        ("02_invalid_rounding_2.csv", False, "AREAP", ["must add up to 1 (got 0.949", "rounding error (0.050000)"]),
        ("ETHGROUP_02_invalid_header.csv", False, "ETHGROUP", ["Not enough values in row 3"]),
        ("LTILL_02_invalid_data.csv", False, "LTILL", ["'NotX'", "must be unique", "must add up to 1"]),
    ], ids=[
        "valid_AREAP_var", "valid_1.05_proportion", "valid_0.95_proportion", 
        "valid_AGE_var", "valid_AREAP_var", "valid_CARS_var", "valid_ETHGROUP_var", 
        "valid_LTILL_var", "valid_SEX_var", "valid_TENURE_var", "invalid_variable", 
        "invalid_1.051_propertion", "invalid_0.949_proportion", "insufficient_values",
        "invalid_data"
    ])
    def test_validate_univ_tab_with_var_name_with_data_files(self, filename, valid, var_name, errors):
        path = os.path.join(self.data_path, 'valid' if valid else 'invalid', filename)
        content = Path(path).read_text()
        content = '\n'.join(content.splitlines()[1:])
        file = StringIO(content)
        if not valid:
            with pytest.raises(FileValidationError) as excinfo:
                validators.validate_univ_tab(file, self.input_type, var_name, [], self.label, self.schema)
            for error in errors:
                assert error in str(excinfo.value)
        else:
            assert validators.validate_univ_tab(file, self.input_type, var_name, [], self.label, self.schema) is None

    @pytest.mark.parametrize("filename, valid, errors", [
        # Valid
        ("02_univ_tab.csv", True, None),
        ("02_univ_tab_rounding_1.csv", True, None),
        ("02_univ_tab_rounding_2.csv", True, None),
        ("AGE.csv", True, None),
        ("AREAP.csv", True, None),
        ("CARS.csv", True, None),
        ("ETHGROUP.csv", True, None),
        ("LTILL.csv", True, None),
        ("SEX.csv", True, None),
        ("TENURE.csv", True, None),
        # Invalid
        ("02_invalid_variable.csv", False, ["Expected a valid variable", "got 'UNKNOWN'"]),
        ("02_invalid_rounding_1.csv", False, ["must add up to 1 (got 1.051", "rounding error (0.050000)"]),
        ("02_invalid_rounding_2.csv", False, ["must add up to 1 (got 0.949", "rounding error (0.050000)"]),
    ], ids=[
        "valid_file", "valid_1.05_proportion", "valid_0.95_proportion", 
        "valid_AGE_file", "valid_AREAP_file", "valid_CARS_file", "valid_ETHGROUP_file", 
        "valid_LTILL_file", "valid_SEX_file", "valid_TENURE_file", "invalid_variable", 
        "invalid_1.051_propertion", "invalid_0.949_proportion"
    ])
    def test_validate_univ_tab_with_data_files(self, filename, valid, errors):
        path = os.path.join(self.data_path, 'valid' if valid else 'invalid', filename)
        content = Path(path).read_text()
        content = '\n'.join(content.splitlines()[1:])
        f = StringIO(content)
        if not valid:
            with pytest.raises(FileValidationError) as excinfo:
                validators.validate_univ_tab(f, self.input_type, None, self.valid_var_names, self.label, self.schema)
            for error in errors:
                assert error in str(excinfo.value)
        else:
            assert validators.validate_univ_tab(f, self.input_type, None, self.valid_var_names, self.label, self.schema) is None


class TestTemplate03Validation:
    def setup_method(self, method):
        current_path = os.path.dirname(os.path.realpath(__file__))
        self.data_path = os.path.join(current_path, '../../..', 'data/test')
        self.input_type = 'cont_var'
        self.valid_var_names = ['HEIGHT', 'PAY']
        self.label = 'Template 3'
        self.schema = deepcopy(getattr(schemas, self.input_type + '_schema'))
    
    @pytest.mark.parametrize("filename, valid, var_name, errors", [
        # Valid
        ("03_cont_var.csv", True, "PAY", None),
        ("HEIGHT.csv", True, "HEIGHT", None),
        ("PAY.csv", True, "PAY", None),
        # Invalid
        ("03_invalid_variable.csv", False, "HEIGHT", ["Expected 'HEIGHT' at row 3 column 1, got 'UNKNOWN'"]),
        ("HEIGHT_03_invalid_data.csv", False, "HEIGHT", [
            "Row 5: HEIGHT 'string' is not of type 'integer'", 
            "Row 6: Proportion 'string' is not of type 'number'", 
            "Row 7: Missing 'X' was expected", 
            "The values in column 'HEIGHT' must be unique",
            "The values in column 'Proportions' must add up to less than 1 (got 1.0000)",
        ]),
        ("HEIGHT_03_invalid_section2_header.csv", False, "HEIGHT", [
            "Expected 'Standard deviation' at row 6 column 1",
            "Additional rows are not allowed (row 9 to 10)",
        ]),
        ("HEIGHT_03_invalid_section2_data.csv", False, "HEIGHT", [
            "Max 'string' is not of type 'number'",
            "Min should not be blank",
            "Mean 'string1' is not of type 'number', Mean 'string1' is not blank",
            "Standard deviation 'string2' is not of type 'number', Standard deviation 'string2' is not blank",
            "Skew 'string3' is not of type 'number', Skew 'string3' is not blank",
            "Distribution 'N' is not one of ['Normal', 'Poisson'] or blank",
        ]),
        ("PAY_03_invalid_header.csv", False, "PAY", ["Expected 'Proportion'", "Expected 'Missing'"]),
        ("PAY_03_invalid_section2_header.csv", False, "PAY", [
            "Expected 'Min' at row 4 column 1",
            "Expected 'Mean' at row 5 column 1",
            "Expected 'Standard deviation' at row 6 column 1",
            "Expected 'Skew' at row 7 column 1",
            "Expected 'Distribution' at row 8 column 1",
        ]),
        ("PAY_03_invalid_section2_data.csv", False, "PAY", ["Value of 'Max' must be greater than the value of 'Min'"]),
    ], ids=[
        "valid_PAY_var", "valid_HEIGHT_var", "valid_PAY_var", "invalid_variable",
        "invalid_data", "invalid_section2_header", "invalid_section2_data", 
        "invalid_header", "invalid_section2_header", "invalid_section2_data"
    ])
    def test_validate_cont_var_with_var_name_with_data_files(self, filename, valid, var_name, errors):
        path = os.path.join(self.data_path, 'valid' if valid else 'invalid', filename)
        content = Path(path).read_text()
        content = '\n'.join(content.splitlines()[1:])
        file = StringIO(content)
        if not valid:
            with pytest.raises(FileValidationError) as excinfo:
                validators.validate_cont_var(file, self.input_type, var_name, [], self.label, self.schema)
            for error in errors:
                assert error in str(excinfo.value)
        else:
            assert validators.validate_cont_var(file, self.input_type, var_name, [], self.label, self.schema) is None

    @pytest.mark.parametrize("filename, valid, errors", [
        # Valid
        ("03_cont_var.csv", True, None),
        ("HEIGHT.csv", True, None),
        ("PAY.csv", True, None),
        # Invalid
        ("03_invalid_variable.csv", False, ["Expected a valid variable", "got 'UNKNOWN'"]),
    ], ids=["valid_file", "valid_HEIGHT_file", "valid_PAY_file", "invalid_variable"])
    def test_validate_cont_var_with_data_files(self, filename, valid, errors):
        path = os.path.join(self.data_path, 'valid' if valid else 'invalid', filename)
        content = Path(path).read_text()
        content = '\n'.join(content.splitlines()[1:])
        f = StringIO(content)
        if not valid:
            with pytest.raises(FileValidationError) as excinfo:
                validators.validate_cont_var(f, self.input_type, None, self.valid_var_names, self.label, self.schema)
            for error in errors:
                assert error in str(excinfo.value)
        else:
            assert validators.validate_cont_var(f, self.input_type, None, self.valid_var_names, self.label, self.schema) is None


class TestTemplate04Validation:
    def setup_method(self, method):
        current_path = os.path.dirname(os.path.realpath(__file__))
        self.data_path = os.path.join(current_path, '../../..', 'data/test')
        self.input_type = 'biv_cat'
        self.valid_var_names = ['SEX', 'ETHGROUP']
        self.label = 'Template 4'
        self.schema = deepcopy(getattr(schemas, self.input_type + '_schema'))

    @pytest.mark.parametrize("filename, valid, errors", [
        # Valid
        ("04_biv_cat.csv", True, None),
        ("04_biv_cat_rounding_1.csv", True, None),
        ("04_biv_cat_rounding_2.csv", True, None),
        # Invalid
        ("04_invalid_row2_1.csv", False, ["Not enough values in row 2. Require 3"]),
        ("04_invalid_row2_2.csv", False, [
            "Expected empty cell at row 2 column 1",
            "Expected a valid variable", "at row 2 column 2",
            "Expected empty cell at row 2 column 3"
        ]),
        ("04_invalid_variable_1.csv", False, ["Expected a valid variable", "at row 2 column 2"]),
        ("04_invalid_variable_2.csv", False, ["Expected a valid variable", "at row 3 column 1"]),
        ("04_invalid_header.csv", False, [
            "Expected a valid variable", "at row 3 column 1",
            "Expected a positive integer at row 3 column 2", "row 3 column 3"
        ]),
        ("04_invalid_data.csv", False, []),
        ("04_invalid_rounding_1.csv", False, ["must add up to 1 (got 1.05", "rounding error (0.04"]),
        ("04_invalid_rounding_2.csv", False, ["must add up to 1 (got 0.95", "rounding error (0.04"]),
    ], ids=[
        "valid_file", "valid_1.04_proportion", "valid_0.96_proportion", 
        "insufficient_row2_values", "invalid_row2_values", "invalid_var1", 
        "invalid_var2", "invalid_row3_values", "invalid_data",
        "invalid_1.05_propertion", "invalid_0.95_proportion"
    ])
    def test_validate_biv_cat_with_data_files(self, filename, valid, errors):
        path = os.path.join(self.data_path, 'valid' if valid else 'invalid', filename)
        content = Path(path).read_text()
        content = '\n'.join(content.splitlines()[1:])
        f = StringIO(content)
        if not valid:
            with pytest.raises(FileValidationError) as excinfo:
                validators.validate_biv_cat(f, self.input_type, None, self.valid_var_names, self.label, self.schema)
            for error in errors:
                assert error in str(excinfo.value)
        else:
            assert validators.validate_biv_cat(f, self.input_type, None, self.valid_var_names, self.label, self.schema) is None


class TestTemplate05Validation:
    def setup_method(self, method):
        current_path = os.path.dirname(os.path.realpath(__file__))
        self.data_path = os.path.join(current_path, '../../..', 'data/test')
        self.input_type = 'univ_mean_tab'
        self.valid_var_names = ['ETHGROUP', 'PAY']
        self.label = 'Template 5'
        self.schema = deepcopy(getattr(schemas, self.input_type + '_schema'))

    @pytest.mark.parametrize("filename, valid, errors", [
        # Valid
        ("05_univ_mean_tab.csv", True, None),
        # Invalid
        ("05_invalid_variable.csv", False, []),
        ("05_invalid_data.csv", False, []),
    ], ids=["valid_file", "invalid_variable", "invalid_data"])
    def test_validate_univ_mean_tab_with_data_files(self, filename, valid, errors):
        path = os.path.join(self.data_path, 'valid' if valid else 'invalid', filename)
        content = Path(path).read_text()
        content = '\n'.join(content.splitlines()[1:])
        f = StringIO(content)
        if not valid:
            with pytest.raises(FileValidationError) as excinfo:
                validators.validate_univ_mean_tab(f, self.input_type, None, self.valid_var_names, self.label, self.schema)
            for error in errors:
                assert error in str(excinfo.value)
        else:
            assert validators.validate_univ_mean_tab(f, self.input_type, None, self.valid_var_names, self.label, self.schema) is None


class TestTemplate06Validation:
    def setup_method(self, method):
        current_path = os.path.dirname(os.path.realpath(__file__))
        self.data_path = os.path.join(current_path, '../../..', 'data/test')
        self.input_type = 'univ_med_tab'
        self.valid_var_names = ['ETHGROUP', 'PAY']
        self.label = 'Template 6'
        self.schema = deepcopy(getattr(schemas, self.input_type + '_schema'))

    @pytest.mark.parametrize("filename, valid, errors", [
        # Valid
        ("06_univ_med_tab.csv", True, None),
        # Invalid
        ("06_invalid_variable.csv", False, []),
        ("06_invalid_data.csv", False, []),
    ], ids=["valid_file", "invalid_variable", "invalid_data"])
    def test_validate_univ_med_tab_with_data_files(self, filename, valid, errors):
        path = os.path.join(self.data_path, 'valid' if valid else 'invalid', filename)
        content = Path(path).read_text()
        content = '\n'.join(content.splitlines()[1:])
        f = StringIO(content)
        if not valid:
            with pytest.raises(FileValidationError) as excinfo:
                validators.validate_univ_med_tab(f, self.input_type, None, self.valid_var_names, self.label, self.schema)
            for error in errors:
                assert error in str(excinfo.value)
        else:
            assert validators.validate_univ_med_tab(f, self.input_type, None, self.valid_var_names, self.label, self.schema) is None


class TestTemplate07Validation:
    def setup_method(self, method):
        current_path = os.path.dirname(os.path.realpath(__file__))
        self.data_path = os.path.join(current_path, '../../..', 'data/test')
        self.input_type = 'biv_mean_tab'
        self.valid_var_names = ['PAY', 'SEX', 'AREAP']
        self.label = 'Template 7'
        self.schema = deepcopy(getattr(schemas, self.input_type + '_schema'))

    @pytest.mark.parametrize("filename, valid, errors", [
        # Valid
        ("07_biv_mean_tab.csv", True, None),
        # Invalid
        ("07_invalid_row2.csv", False, ["'Means of' at row 2 column 1", "column 2", "column 5"]),
        ("07_invalid_row3.csv", False, ["row 3 column 1", "column 2", "column 3"]),
        ("07_invalid_header.csv", False, ["row 4 column 1", "column 2"]),
        ("07_invalid_data_1.csv", False, ["Row 5", "Row 6", "Row 7"]),
        ("07_invalid_data_2.csv", False, ["There must be one or more rows of data"]),
    ], ids=[
        "valid_file", "invalid_row2_values", "invalid_row3_values",
        "invalid_row4_values", "invalid_data", "insufficient_rows"
    ])
    def test_validate_biv_mean_tab_with_data_files(self, filename, valid, errors):
        path = os.path.join(self.data_path, 'valid' if valid else 'invalid', filename)
        content = Path(path).read_text()
        content = '\n'.join(content.splitlines()[1:])
        f = StringIO(content)
        if not valid:
            with pytest.raises(FileValidationError) as excinfo:
                validators.validate_biv_mean_tab(f, self.input_type, None, self.valid_var_names, self.label, self.schema)
            for error in errors:
                assert error in str(excinfo.value)
        else:
            assert validators.validate_biv_mean_tab(f, self.input_type, None, self.valid_var_names, self.label, self.schema) is None


class TestTemplate08Validation:
    def setup_method(self, method):
        current_path = os.path.dirname(os.path.realpath(__file__))
        self.data_path = os.path.join(current_path, '../../..', 'data/test')
        self.input_type = 'biv_med_tab'
        self.valid_var_names = ['PAY', 'SEX', 'AREAP']
        self.label = 'Template 8'
        self.schema = deepcopy(getattr(schemas, self.input_type + '_schema'))

    @pytest.mark.parametrize("filename, valid, errors", [
        # Valid
        ("08_biv_med_tab.csv", True, None),
        # Invalid
        ("08_invalid_row2.csv", False, ["Expected 'Medians of'", "Expected a valid variable"]),
        ("08_invalid_row3.csv", False, ["row 3 column 1", "column 2", "column 7"]),
        ("08_invalid_header.csv", False, ["row 4 column 1", "column 3"]),
        ("08_invalid_data_1.csv", False, ["Row 5", "Row 6", "Row 7"]),
        ("08_invalid_data_2.csv", False, ["There must be one or more rows of data"]),
    ], ids=[
        "valid_file", "invalid_row2_values", "invalid_row3_values",
        "invalid_row4_values", "invalid_data", "insufficient_rows"
    ])
    def test_validate_biv_med_tab_with_data_files(self, filename, valid, errors):
        path = os.path.join(self.data_path, 'valid' if valid else 'invalid', filename)
        content = Path(path).read_text()
        content = '\n'.join(content.splitlines()[1:])
        f = StringIO(content)
        if not valid:
            with pytest.raises(FileValidationError) as excinfo:
                validators.validate_biv_med_tab(f, self.input_type, None, self.valid_var_names, self.label, self.schema)
            for error in errors:
                assert error in str(excinfo.value)
        else:
            assert validators.validate_biv_med_tab(f, self.input_type, None, self.valid_var_names, self.label, self.schema) is None


class TestTemplate09Validation:
    def setup_method(self, method):
        current_path = os.path.dirname(os.path.realpath(__file__))
        self.data_path = os.path.join(current_path, '../../..', 'data/test')
        self.input_type = 'log_reg'
        self.valid_var_names = ['CARS', 'AGE', 'PAY', 'HEIGHT']
        self.label = 'Template 9'
        self.schema = deepcopy(getattr(schemas, self.input_type + '_schema'))

    @pytest.mark.parametrize("filename, valid, errors", [
        # Valid
        ("09_log_reg.csv", True, None),
        # Invalid
        ("09_invalid_row2.csv", False, ["Expected 'Target' at row 2 column 1", "column 2", "column 5"]),
        ("09_invalid_row3.csv", False, [
            "Expected 'Log-Likelihood' at row 3 column 1", 
            "Expected a numerical value or an empty cell at row 3 column 2"
        ]),
        ("09_invalid_header.csv", False, [
            "Expected 'Variables' at row 4 column 1", 
            "Expected 'B' at row 4 column 2",
            "Expected 'S.E.' at row 4 column 3",
        ]),
        ("09_invalid_row5.csv", False, ["Row 5: Variables 'Constant' was expected", "Row 5: S.E."]),
        ("09_invalid_data_1.csv", False, ["Row 6: Variables", "Row 7: B", "Row 8: S.E."]),
        ("09_invalid_data_2.csv", False, ["There must be one or more rows of data"]),
    ], ids=[
        "valid_file", "invalid_row2_values", "invalid_row3_values", 
        "invalid_row4_values", "invalid_row5_values", "invalid_data", "insufficient_rows"
    ])
    def test_validate_log_reg_with_data_files(self, filename, valid, errors):
        path = os.path.join(self.data_path, 'valid' if valid else 'invalid', filename)
        content = Path(path).read_text()
        content = '\n'.join(content.splitlines()[1:])
        f = StringIO(content)
        if not valid:
            with pytest.raises(FileValidationError) as excinfo:
                validators.validate_log_reg(f, self.input_type, None, self.valid_var_names, self.label, self.schema)
            for error in errors:
                assert error in str(excinfo.value)
        else:
            assert validators.validate_log_reg(f, self.input_type, None, self.valid_var_names, self.label, self.schema) is None


class TestTemplate10Validation:
    def setup_method(self, method):
        current_path = os.path.dirname(os.path.realpath(__file__))
        self.data_path = os.path.join(current_path, '../../..', 'data/test')
        self.input_type = 'log_reg_with_cat'
        self.valid_var_names = ['CARS', 'AGE', 'AREAP', 'SEX', 'ETHGROUP', 'LTILL', 'TENURE']
        self.label = 'Template 10'
        self.schema = deepcopy(getattr(schemas, self.input_type + '_schema'))

    @pytest.mark.parametrize("filename, valid, errors", [
        # Valid
        ("10_log_reg_with_cat.csv", True, None),
        # Invalid
        ("10_invalid_row2.csv", False, ["Expected 'Target' at row 2 column 1", "column 2", "column 5"]) ,
        ("10_invalid_row3.csv", False, [
            "Expected 'Log-Likelihood' at row 3 column 1", 
            "Expected a numerical value or an empty cell at row 3 column 2"
        ]),
        ("10_invalid_header.csv", False, [
            "Expected 'Variables' at row 4 column 1", 
            "Expected 'B' at row 4 column 2",
            "Expected 'S.E.' at row 4 column 3",
        ]),
        ("10_invalid_row5.csv", False, ["Row 5: Variables 'Constant' was expected", "Row 5: S.E."]),
        ("10_invalid_data_1.csv", False, ["Row 6: Variables", "Row 7: B", "Row 8: S.E.", "Row 9: B", "Row 9: S.E.", "Row 10: Variables"]),
        ("10_invalid_data_2.csv", False, ["There must be one or more rows of data"]),
        ("10_invalid_data_3.csv", False, ["There must be one or more rows with valid variable names ending in '_ref'"]),
        ("10_invalid_data_4.csv", False, ["There must be one or more rows with valid variable names"]),
    ], ids=[
        "valid_file", "invalid_row2_values", "invalid_row3_values",
        "invalid_row4_values", "invalid_row5_values", "invalid_data",
        "insufficient_rows", "insufficient_ref_rows", "insufficient_var_rows"
    ])
    def test_validate_log_reg_with_cat_with_data_files(self, filename, valid, errors):
        path = os.path.join(self.data_path, 'valid' if valid else 'invalid', filename)
        content = Path(path).read_text()
        content = '\n'.join(content.splitlines()[1:])
        f = StringIO(content)
        if not valid:
            with pytest.raises(FileValidationError) as excinfo:
                validators.validate_log_reg_with_cat(f, self.input_type, None, self.valid_var_names, self.label, self.schema)
            for error in errors:
                assert error in str(excinfo.value)
        else:
            assert validators.validate_log_reg_with_cat(f, self.input_type, None, self.valid_var_names, self.label, self.schema) is None


class TestTemplate11Validation:
    def setup_method(self, method):
        current_path = os.path.dirname(os.path.realpath(__file__))
        self.data_path = os.path.join(current_path, '../../..', 'data/test')
        self.input_type = 'lin_reg'
        self.valid_var_names = ['PAY', 'WEIGHT', 'HEIGHT']
        self.label = 'Template 11'
        self.schema = deepcopy(getattr(schemas, self.input_type + '_schema'))

    @pytest.mark.parametrize("filename, valid, errors", [
        # Valid
        ("11_lin_reg.csv", True, None),
        # Invalid
        ("11_invalid_row2.csv", False, ["Expected 'Target' at row 2 column 1", "column 2", "column 7"]),
        ("11_invalid_row3.csv", False, [
            "Expected 'R-squared' at row 3 column 1", 
            "Expected a numerical value or an empty cell at row 3 column 2"
        ]),
        ("11_invalid_header.csv", False, [
            "Expected 'Variables' at row 4 column 1", 
            "Expected 'B' at row 4 column 2",
            "Expected 'S.E.' at row 4 column 3",
        ]),
        ("11_invalid_row5.csv", False, ["Row 5: Variables 'Constant' was expected", "Row 5: B"]),
        ("11_invalid_data_1.csv", False, ["Row 6: Variables", "Row 8: B", "Row 9: S.E."]),
        ("11_invalid_data_2.csv", False, ["There must be one or more rows of data"]),
    ], ids=[
        "valid_file", "invalid_row2_values", "invalid_row3_values", 
        "invalid_row4_values", "invalid_row5_values", "invalid_data", "insufficient_rows"
    ])
    def test_validate_lin_reg_with_data_files(self, filename, valid, errors):
        path = os.path.join(self.data_path, 'valid' if valid else 'invalid', filename)
        content = Path(path).read_text()
        content = '\n'.join(content.splitlines()[1:])
        f = StringIO(content)
        if not valid:
            with pytest.raises(FileValidationError) as excinfo:
                validators.validate_lin_reg(f, self.input_type, None, self.valid_var_names, self.label, self.schema)
            for error in errors:
                assert error in str(excinfo.value)
        else:
            assert validators.validate_lin_reg(f, self.input_type, None, self.valid_var_names, self.label, self.schema) is None


class TestTemplate12Validation:
    def setup_method(self, method):
        current_path = os.path.dirname(os.path.realpath(__file__))
        self.data_path = os.path.join(current_path, '../../..', 'data/test')
        self.input_type = 'lin_reg_with_cat'
        self.valid_var_names = ['WEIGHT', 'AGE', 'HEIGHT', 'PAY', 'TENURE']
        self.label = 'Template 12'
        self.schema = deepcopy(getattr(schemas, self.input_type + '_schema'))

    @pytest.mark.parametrize("filename, valid, errors", [
        # Valid
        ("12_lin_reg_with_cat.csv", True, None),
        # Invalid
        ("12_invalid_row2.csv", False, ["Expected 'Target' at row 2 column 1", "column 2", "column 7"]),
        ("12_invalid_row3.csv", False, [
            "Expected 'R-squared' at row 3 column 1", 
            "Expected a numerical value or an empty cell at row 3 column 2"
        ]),
        ("12_invalid_header.csv", False, [
            "Expected 'Variables' at row 4 column 1", 
            "Expected 'B' at row 4 column 2",
            "Expected 'S.E.' at row 4 column 3",
        ]),
        ("12_invalid_row5.csv", False, ["Row 5: Variables 'Constant' was expected", "Row 5: B"]),
        ("12_invalid_data_1.csv", False,  ["Row 6: Variables", "Row 7: B", "Row 8: S.E.", "Row 9: B", "Row 9: S.E.", "Row 10: Variables"]),
        ("12_invalid_data_2.csv", False, ["There must be one or more rows of data"]),
        ("12_invalid_data_3.csv", False, ["There must be one or more rows with valid variable names ending in '_ref'"]),
        ("12_invalid_data_4.csv", False, ["There must be one or more rows with valid variable names"]),
    ], ids=[
        "valid_file", "invalid_row2_values", "invalid_row3_values",
        "invalid_row4_values", "invalid_row5_values", "invalid_data",
        "insufficient_rows", "insufficient_ref_rows", "insufficient_var_rows"
    ])
    def test_validate_lin_reg_with_cat_with_data_files(self, filename, valid, errors):
        path = os.path.join(self.data_path, 'valid' if valid else 'invalid', filename)
        content = Path(path).read_text()
        content = '\n'.join(content.splitlines()[1:])
        f = StringIO(content)
        if not valid:
            with pytest.raises(FileValidationError) as excinfo:
                validators.validate_lin_reg_with_cat(f, self.input_type, None, self.valid_var_names, self.label, self.schema)
            for error in errors:
                assert error in str(excinfo.value)
        else:
            assert validators.validate_lin_reg_with_cat(f, self.input_type, None, self.valid_var_names, self.label, self.schema) is None


class TestTemplate13Validation:
    def setup_method(self, method):
        current_path = os.path.dirname(os.path.realpath(__file__))
        self.data_path = os.path.join(current_path, '../../..', 'data/test')
        self.input_type = 'corr_mat'
        self.valid_var_names = ['AGE', 'PAY', 'HEIGHT']
        self.label = 'Template 13'
        self.schema = deepcopy(getattr(schemas, self.input_type + '_schema'))

    @pytest.mark.parametrize("filename, valid, errors", [
        # Valid
        ("13_corr_mat.csv", True, None),
        ("13_corr_mat_2.csv", True, None),
        # Invalid
        ("13_invalid_row2.csv", False, ["Expected 'Correlation' at row 2 column 1", "Expected a valid correlation type", "column 2"]),
        ("13_invalid_header.csv", False, ["Expected empty cell at row 3 column 1", "Expected a valid variable", "column 4"]),
        ("13_invalid_data_1.csv", False, [
            "Row 4: ", "is not one of",
            "Expected PAY at row 5 column 1", 
            "Expected number '1' at row 5 column 2",
            "Row 6: AGE", "'string' is not of type 'number'",
            "Expected 3 rows of data only",
        ]),
        ("13_invalid_data_2.csv", False, [
            "Row 4: HEIGHT should not be blank",
            "Expected 3 rows of data, got 2"
        ]),
    ], ids=[
        "valid_file", "valid_empty_lower_data_triangle", "invalid_row2_values", 
        "invalid_row3_values", "invalid_data", "invalid_and_insufficient_data"
    ])
    def test_validate_corr_mat_with_data_files(self, filename, valid, errors):
        path = os.path.join(self.data_path, 'valid' if valid else 'invalid', filename)
        content = Path(path).read_text()
        content = '\n'.join(content.splitlines()[1:])
        f = StringIO(content)
        if not valid:
            with pytest.raises(FileValidationError) as excinfo:
                validators.validate_corr_mat(f, self.input_type, None, self.valid_var_names, self.label, self.schema)
            for error in errors:
                assert error in str(excinfo.value)
        else:
            assert validators.validate_corr_mat(f, self.input_type, None, self.valid_var_names, self.label, self.schema) is None


class TestTemplate14Validation:
    def setup_method(self, method):
        current_path = os.path.dirname(os.path.realpath(__file__))
        self.data_path = os.path.join(current_path, '../../..', 'data/test')
        self.input_type = 'pca'
        self.valid_var_names = ['AGE', 'PAY', 'HEIGHT', 'CARS']
        self.label = 'Template 14'
        self.schema = deepcopy(getattr(schemas, self.input_type + '_schema'))

    @pytest.mark.parametrize("filename, valid, errors", [
        # Valid
        ("14_pca.csv", True, None),
        ("14_pca_no_section3.csv", True, None),
        # Invalid
        ("14_invalid_row2_1.csv", False, [
            "Expected 'KMO' at row 2 column 1",
            "Expected a numerical value between 0 and 1 or an empty cell at row 2 column 2",
            "Expected empty cell at row 2 column 6"
        ]),
        ("14_invalid_row2_2.csv", False, ["Expected a numerical value between 0 and 1 or an empty cell at row 2 column 2"]),
        ("14_invalid_row3.csv", False, [
            "Expected 'Rotation' at row 3 column 1",
            "Expected a valid rotation type"
        ]),
        ("14_invalid_header.csv", False, [
            "Expected 'Component' at row 4 column 1",
            "Expected '% of Variance' at row 4 column 2",
            "Expected empty cell at row 4 column 3"
        ]),
        ("14_invalid_data.csv", False, [
            "Row 5: Additional non-empty values are not allowed",
            "Row 7: Component", "is not of type 'integer'",
            "Row 8: % of Variance", "is not of type 'number'",
            "Component must be sequentially numbered, starting from 1"
        ]),
        ("14_invalid_section2_row1.csv", False, [
            "Expected 'Factor loadings' at row 8 column 1",
            "Expected 'Component' at row 8 column 2"
        ]),
        ("14_invalid_section2_header.csv", False, [
            "Expected 'Variable' at row 9 column 1",
            "Expected '1' at row 9 column 2",
            "Expected empty cell at row 9 column 5"
        ]),
        ("14_invalid_section2_data.csv", False, [
            "Row 10: Variable", "is not one of",
            "Row 12: 1", "Row 13: 2", "is not of type 'number'"
        ]),
        ("14_invalid_section3_header.csv", False, [
            "Expected 'Correlation between' at row 15 column 1",
            "Expected '1' at row 15 column 2",
            "Expected empty cell at row 15 column 4"
        ]),
        ("14_invalid_section3_data_1.csv", False, [
            "Row 16: Correlation between 'string'", "is not of type 'integer", 
            "Row 17: 1", "Row 18: 2", "is not of type 'number'",
            "There must be exactly 2 rows of data from row 16"
        ]),
        ("14_invalid_section3_data_2.csv", False, [
            "There must be exactly 2 rows of data from row 16",
            "Values in column 1 from row 16 must be sequentially numbered, starting from 1"
        ]),
    ], ids=[
        "valid_file", "valid_no_section3", "invalid_row2_values", 
        "out_of_bound_row2_value", "invalid_row3_values", "invalid_row4_values", 
        "invalid_data", "invalid_section2_row1_values", "invalid_section2_row2_values", 
        "invalid_section2_data", "invalid_section3_row1_values", 
        "invalid_section3_data", "insufficient_section3_rows"
    ])
    def test_validate_pca_with_data_files(self, filename, valid, errors):
        path = os.path.join(self.data_path, 'valid' if valid else 'invalid', filename)
        content = Path(path).read_text()
        content = '\n'.join(content.splitlines()[1:])
        f = StringIO(content)
        if not valid:
            with pytest.raises(FileValidationError) as excinfo:
                validators.validate_pca(f, self.input_type, None, self.valid_var_names, self.label, self.schema)
            for error in errors:
                assert error in str(excinfo.value)
        else:
            assert validators.validate_pca(f, self.input_type, None, self.valid_var_names, self.label, self.schema) is None


class TestTemplate15Validation:
    def setup_method(self, method):
        current_path = os.path.dirname(os.path.realpath(__file__))
        self.data_path = os.path.join(current_path, '../../..', 'data/test')
        self.input_type = 'k_means'
        self.valid_var_names = ['AGE', 'PAY', 'HEIGHT', 'CARS']
        self.label = 'Template 15'
        self.schema = deepcopy(getattr(schemas, self.input_type + '_schema'))

    @pytest.mark.parametrize("filename, valid, errors", [
        # Valid
        ("15_k_means.csv", True, None),
        ("15_k_means_other_spelling.csv", True, None),
        # Invalid
        ("15_invalid_row2.csv", False, [
            "Expected a valid label from ['Final cluster centres', 'Final cluster centers'] at row 2 column 1",
            "Expected 'Cluster' at row 2 column 2, got 'invalid2'"
        ]),
        ("15_invalid_header_1.csv", False, [
            "Expected 'Variable' at row 3 column 1",
            "Expected '2' at row 3 column 3",
            "Expected '3' at row 3 column 4",
            "Expected empty cell at row 3 column 7"
        ]),
        ("15_invalid_header_2.csv", False, ["Not enough values in row 3. Require 3"]),
        ("15_invalid_data.csv", False, [
            "Row 4: Variable", "is not one of",
            "Row 5: 1", "should not be blank",
            "Row 6: 1", "Row 7: 2", "is not of type 'number'",
        ]),
        ("15_invalid_section2_header.csv", False, [
            "Expected 'Number of cases in each cluster' at row 9 column 1",
            "Expected 'Cluster' at row 9 column 2",
            "Expected 'N' at row 9 column 3",
            "Expected empty cell at row 9 column 7",
        ]),
        ("15_invalid_section2_data_1.csv", False, [
            "Row 10: Number of cases in each cluster", "is not blank",
            "Row 12: N", "Row 13: N", "is not of type 'integer'",
            "Row 14: N", "Row 15: Cluster", "should not be blank",
            "Values in column 2 from row 10 must be sequentially numbered, starting from 1"
        ]),
        ("15_invalid_section2_data_2.csv", False, ["There must be two or more rows of data from row 10"]),
    ], ids=[
        "valid_file", "valid_different_spelling", "invalid_row2_values", 
        "invalid_row3_values", "insufficient_row3_values", "invalid_data", 
        "invalid_section2_row1_values", "invalid_section2_data", "invalid_section2_data_sequence"
    ])
    def test_validate_k_means_with_data_files(self, filename, valid, errors):
        path = os.path.join(self.data_path, 'valid' if valid else 'invalid', filename)
        content = Path(path).read_text()
        content = '\n'.join(content.splitlines()[1:])
        f = StringIO(content)
        if not valid:
            with pytest.raises(FileValidationError) as excinfo:
                validators.validate_k_means(f, self.input_type, None, self.valid_var_names, self.label, self.schema)
            for error in errors:
                assert error in str(excinfo.value)
        else:
            assert validators.validate_k_means(f, self.input_type, None, self.valid_var_names, self.label, self.schema) is None
