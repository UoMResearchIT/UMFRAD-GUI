# SPDX-FileCopyrightText: 2024 - 2025 University of Manchester
#
# SPDX-License-Identifier: apache-2.0

import os 
import sys
import unittest
import warnings

# from PySide6.QtWidgets import QApplication
# from ..widgets.main_widget import MainWidget
from ..models.file import FileModel
from ..utils import validators

# app = QApplication(sys.argv)


class TestValidators(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter('ignore', category=DeprecationWarning)
        current_path = os.path.dirname(os.path.realpath(__file__))
        data_path = os.path.join(current_path, '../../..', 'data/test')
        self.var_info_file = FileModel(os.path.join(data_path, 'valid/01_var_names_and_types.csv'), FileModel.Type.VAR_INFO, FileModel.ValidationStatus.PENDING)
        # FileModel(filename, file_type, FileModel.ValidationStatus.PENDING, var_name)
        # FileModel(filename, var_type, FileModel.ValidationStatus.PENDING)
        # self.widget = MainWidget()

    def test_input_defaults(self):
        print(self.var_info_file.path)
        
        validators.validate_csv(self.var_info_file.path)
        # self.assertRaises()
