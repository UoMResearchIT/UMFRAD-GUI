# SPDX-FileCopyrightText: 2024 - 2025 University of Manchester
#
# SPDX-License-Identifier: apache-2.0

import os 
import sys
import unittest
import warnings

from copy import deepcopy

from ..models.file import FileModel
from ..utils import validators, schemas
from ..utils.exceptions import FileValidationError

# app = QApplication(sys.argv)


# class TestValidators(unittest.TestCase):
#     def setUp(self):
#         warnings.simplefilter('ignore', category=DeprecationWarning)
#         current_path = os.path.dirname(os.path.realpath(__file__))
#         data_path = os.path.join(current_path, '../../..', 'data/test')
#         self.var_info_file = FileModel(os.path.join(data_path, 'valid/01_var_names_and_types.csv'), FileModel.Type.VAR_INFO, FileModel.ValidationStatus.PENDING)
#         # FileModel(filename, file_type, FileModel.ValidationStatus.PENDING, var_name)
#         # FileModel(filename, var_type, FileModel.ValidationStatus.PENDING)
#         # self.widget = MainWidget()

#     def test_input_defaults(self):
#         print(self.var_info_file.path)
        
#         validators.validate_csv(self.var_info_file.path)
#         # self.assertRaises()


class TestTemplate01Validation(unittest.TestCase):
    def setUp(self):
        current_path = os.path.dirname(os.path.realpath(__file__))
        self.data_path = os.path.join(current_path, '../../..', 'data/test')

    def test_valid(self):
        path = os.path.join(self.data_path, 'valid/01_var_names_and_types.csv')
        validators.validate_var_name_type(path)
    
    def test_invalid_header(self):
        path = os.path.join(self.data_path, 'invalid/01_invalid_header.csv')
        with self.assertRaises(FileValidationError):
            validators.validate_var_name_type(path)

    def test_invalid_data(self):
        path = os.path.join(self.data_path, 'invalid/01_invalid_data.csv')
        with self.assertRaises(FileValidationError):
            validators.validate_var_name_type(path)


class TestTemplate02Validation(unittest.TestCase):
    def setUp(self):
        current_path = os.path.dirname(os.path.realpath(__file__))
        self.data_path = os.path.join(current_path, '../../..', 'data/test')
        self.input_type = 'univ_tab'
        self.valid_var_names = ['AREA', 'AGE', 'AREAP', 'CARS', 'ETHGROUP', 'LTILL']
        self.label = 'Template 2'
        self.schema = deepcopy(getattr(schemas, self.input_type + '_schema'))

    def test_valid_with_var_name(self):
        path = os.path.join(self.data_path, 'valid/02_univ_tab.csv')
        validators.validate_univ_tab(path, self.input_type, 'AREA', self.valid_var_names, self.label, self.schema)

    def test_valid_with_no_var_name(self):
        path = os.path.join(self.data_path, 'valid/02_univ_tab.csv')
        validators.validate_univ_tab(path, self.input_type, None, self.valid_var_names, self.label, self.schema)

    def test_invalid_var(self):
        self.fail("WIP")

    def test_invalid_row1(self):
        self.fail("WIP")

    def test_invalid_header(self):
        self.fail("WIP")

    def test_invalid_data(self):
        self.fail("WIP")


class TestTemplate03Validation(unittest.TestCase):
    def setUp(self):
        current_path = os.path.dirname(os.path.realpath(__file__))
        self.data_path = os.path.join(current_path, '../../..', 'data/test')
        self.input_type = 'cont_var'
        self.valid_var_names = ['PAY', 'HEIGHT', 'PAY']
        self.label = 'Template 3'
        self.schema = deepcopy(getattr(schemas, self.input_type + '_schema'))

    def test_valid_with_var_name(self):
        path = os.path.join(self.data_path, 'valid/03_cont_var.csv')
        validators.validate_cont_var(path, self.input_type, 'PAY', self.valid_var_names, self.label, self.schema)

    def test_valid_with_no_var_name(self):
        path = os.path.join(self.data_path, 'valid/03_cont_var.csv')
        validators.validate_cont_var(path, self.input_type, None, self.valid_var_names, self.label, self.schema)
    
    def test_invalid_var(self):
        self.fail("WIP")

    def test_invalid_row1(self):
        self.fail("WIP")

    def test_invalid_header(self):
        self.fail("WIP")

    def test_invalid_data(self):
        self.fail("WIP")
    
    def test_invalid_section2_header(self):
        self.fail("WIP")

    def test_invalid_section2_data(self):
        self.fail("WIP")


class TestTemplate04Validation(unittest.TestCase):
    def setUp(self):
        current_path = os.path.dirname(os.path.realpath(__file__))
        self.data_path = os.path.join(current_path, '../../..', 'data/test')
        self.input_type = 'biv_cat'
        self.valid_var_names = ['SEX', 'ETHGROUP']
        self.label = 'Template 4'
        self.schema = deepcopy(getattr(schemas, self.input_type + '_schema'))

    def test_valid(self):
        path = os.path.join(self.data_path, 'valid/04_biv_cat.csv')
        validators.validate_biv_cat(path, self.input_type, None, self.valid_var_names, self.label, self.schema)


class TestTemplate05Validation(unittest.TestCase):
    def setUp(self):
        current_path = os.path.dirname(os.path.realpath(__file__))
        self.data_path = os.path.join(current_path, '../../..', 'data/test')
        self.input_type = 'univ_mean_tab'
        self.valid_var_names = ['ETHGROUP', 'PAY']
        self.label = 'Template 5'
        self.schema = deepcopy(getattr(schemas, self.input_type + '_schema'))

    def test_valid(self):
        path = os.path.join(self.data_path, 'valid/05_univ_mean_tab.csv')
        validators.validate_univ_mean_tab(path, self.input_type, None, self.valid_var_names, self.label, self.schema)


class TestTemplate06Validation(unittest.TestCase):
    def setUp(self):
        current_path = os.path.dirname(os.path.realpath(__file__))
        self.data_path = os.path.join(current_path, '../../..', 'data/test')
        self.input_type = 'univ_med_tab'
        self.valid_var_names = ['ETHGROUP', 'PAY']
        self.label = 'Template 6'
        self.schema = deepcopy(getattr(schemas, self.input_type + '_schema'))

    def test_valid(self):
        path = os.path.join(self.data_path, 'valid/06_univ_med_tab.csv')
        validators.validate_univ_med_tab(path, self.input_type, None, self.valid_var_names, self.label, self.schema)


class TestTemplate07Validation(unittest.TestCase):
    def setUp(self):
        current_path = os.path.dirname(os.path.realpath(__file__))
        self.data_path = os.path.join(current_path, '../../..', 'data/test')
        self.input_type = 'biv_mean_tab'
        self.valid_var_names = ['PAY', 'SEX', 'AREA']
        self.label = 'Template 7'
        self.schema = deepcopy(getattr(schemas, self.input_type + '_schema'))

    def test_valid(self):
        path = os.path.join(self.data_path, 'valid/07_biv_mean_tab.csv')
        validators.validate_biv_mean_tab(path, self.input_type, None, self.valid_var_names, self.label, self.schema)
        # TODO: Check why this fails


class TestTemplate08Validation(unittest.TestCase):
    def setUp(self):
        current_path = os.path.dirname(os.path.realpath(__file__))
        self.data_path = os.path.join(current_path, '../../..', 'data/test')
        self.input_type = 'biv_med_tab'
        self.valid_var_names = ['PAY', 'SEX', 'AREA']
        self.label = 'Template 8'
        self.schema = deepcopy(getattr(schemas, self.input_type + '_schema'))

    def test_valid(self):
        path = os.path.join(self.data_path, 'valid/08_biv_med_tab.csv')
        validators.validate_biv_med_tab(path, self.input_type, None, self.valid_var_names, self.label, self.schema)
        # TODO: Check why this fails


class TestTemplate09Validation(unittest.TestCase):
    def setUp(self):
        current_path = os.path.dirname(os.path.realpath(__file__))
        self.data_path = os.path.join(current_path, '../../..', 'data/test')
        self.input_type = 'log_reg'
        self.valid_var_names = ['CARS', 'AGE', 'PAY', 'HEIGHT']
        self.label = 'Template 9'
        self.schema = deepcopy(getattr(schemas, self.input_type + '_schema'))

    def test_valid(self):
        path = os.path.join(self.data_path, 'valid/09_log_reg.csv')
        validators.validate_log_reg(path, self.input_type, None, self.valid_var_names, self.label, self.schema)


class TestTemplate10Validation(unittest.TestCase):
    def setUp(self):
        current_path = os.path.dirname(os.path.realpath(__file__))
        self.data_path = os.path.join(current_path, '../../..', 'data/test')
        self.input_type = 'log_reg_with_cat'
        self.valid_var_names = ['CARS', 'AGE', 'AREAP', 'SEX', 'ETHGROUP', 'LTILL', 'TENURE']
        self.label = 'Template 10'
        self.schema = deepcopy(getattr(schemas, self.input_type + '_schema'))

    def test_valid(self):
        path = os.path.join(self.data_path, 'valid/10_log_reg_with_cat.csv')
        validators.validate_log_reg_with_cat(path, self.input_type, None, self.valid_var_names, self.label, self.schema)


class TestTemplate11Validation(unittest.TestCase):
    def setUp(self):
        current_path = os.path.dirname(os.path.realpath(__file__))
        self.data_path = os.path.join(current_path, '../../..', 'data/test')
        self.input_type = 'lin_reg'
        self.valid_var_names = ['PAY', 'WEIGHT', 'HEIGHT']
        self.label = 'Template 11'
        self.schema = deepcopy(getattr(schemas, self.input_type + '_schema'))

    def test_valid(self):
        path = os.path.join(self.data_path, 'valid/11_lin_reg.csv')
        validators.validate_lin_reg(path, self.input_type, None, self.valid_var_names, self.label, self.schema)


class TestTemplate12Validation(unittest.TestCase):
    def setUp(self):
        current_path = os.path.dirname(os.path.realpath(__file__))
        self.data_path = os.path.join(current_path, '../../..', 'data/test')
        self.input_type = 'lin_reg_with_cat'
        self.valid_var_names = ['WEIGHT', 'AGE', 'HEIGHT', 'PAY', 'TENURE']
        self.label = 'Template 12'
        self.schema = deepcopy(getattr(schemas, self.input_type + '_schema'))

    def test_valid(self):
        path = os.path.join(self.data_path, 'valid/12_lin_reg_with_cat.csv')
        validators.validate_lin_reg_with_cat(path, self.input_type, None, self.valid_var_names, self.label, self.schema)


class TestTemplate13Validation(unittest.TestCase):
    def setUp(self):
        current_path = os.path.dirname(os.path.realpath(__file__))
        self.data_path = os.path.join(current_path, '../../..', 'data/test')
        self.input_type = 'corr_mat'
        self.valid_var_names = ['AGE', 'PAY', 'HEIGHT']
        self.label = 'Template 13'
        self.schema = deepcopy(getattr(schemas, self.input_type + '_schema'))

    def test_valid(self):
        path = os.path.join(self.data_path, 'valid/13_corr_mat.csv')
        validators.validate_corr_mat(path, self.input_type, None, self.valid_var_names, self.label, self.schema)


class TestTemplate14Validation(unittest.TestCase):
    def setUp(self):
        current_path = os.path.dirname(os.path.realpath(__file__))
        self.data_path = os.path.join(current_path, '../../..', 'data/test')
        self.input_type = 'pca'
        self.valid_var_names = ['AGE', 'PAY', 'HEIGHT', 'CARS']
        self.label = 'Template 14'
        self.schema = deepcopy(getattr(schemas, self.input_type + '_schema'))

    def test_valid(self):
        path = os.path.join(self.data_path, 'valid/14_pca.csv')
        validators.validate_pca(path, self.input_type, None, self.valid_var_names, self.label, self.schema)
        # TODO: Fix pca_schema


class TestTemplate15Validation(unittest.TestCase):
    def setUp(self):
        current_path = os.path.dirname(os.path.realpath(__file__))
        self.data_path = os.path.join(current_path, '../../..', 'data/test')
        self.input_type = 'k_means'
        self.valid_var_names = ['AGE', 'PAY', 'HEIGHT', 'CARS']
        self.label = 'Template 15'
        self.schema = deepcopy(getattr(schemas, self.input_type + '_schema'))

    def test_valid(self):
        path = os.path.join(self.data_path, 'valid/15_k_means.csv')
        validators.validate_k_means(path, self.input_type, None, self.valid_var_names, self.label, self.schema)
