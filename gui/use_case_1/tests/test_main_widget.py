# SPDX-FileCopyrightText: 2024 University of Manchester
#
# SPDX-License-Identifier: apache-2.0

import sys
import warnings
import unittest

from PyQt6.QtWidgets import QApplication
from ..widgets.main_widget import MainWidget

app = QApplication(sys.argv)


class TestInputsTab(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter('ignore', category=DeprecationWarning)
        self.widget = MainWidget()

    def test_input_defaults(self):
        self.assertEqual(self.widget.num_row.value(), 1)
        self.assertEqual(self.widget.num_col.value(), 1)


class TestAdvancedSettingsTab(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter('ignore', category=DeprecationWarning)
        self.widget = MainWidget()

    def test_setting_defaults(self):
        self.assertEqual(self.widget.population_size.value(), 24)
        self.assertEqual(self.widget.generations.value(), 50)
        self.assertEqual(self.widget.job_num_cores.value(), -2)
        self.assertEqual(self.widget.job_max_nbytes.value(), 10)
        self.assertEqual(self.widget.catcols.currentData(), ['AREAP', 'SEX', 'ETHGROUP', 'LTILL', 'TENURE'])
        self.assertEqual(self.widget.numcols.currentData(), [])
        self.assertEqual(self.widget.ref_levels.currentData(), ['AREAP_51','SEX_1','ETHGROUP_1','LTILL_2','TENURE_1'])


class TestMainButtons(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter('ignore', category=DeprecationWarning)
        self.widget = MainWidget()
    
    def test_main_button_defaults(self):
        self.assertFalse(self.widget.save_results.isChecked())
        self.assertTrue(self.widget.run_btn.isEnabled())
        self.assertTrue(self.widget.save_btn.isEnabled())


if __name__ == '__main__':
    unittest.main()