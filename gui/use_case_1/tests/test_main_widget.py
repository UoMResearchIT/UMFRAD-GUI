# SPDX-FileCopyrightText: 2024 - 2025 University of Manchester
#
# SPDX-License-Identifier: apache-2.0

import os
import sys
import warnings
import unittest

from unittest.mock import patch

from PySide6.QtCore import Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFileDialog

from ..widgets.dialogs import WarningMessage
from ..widgets.main_widget import MainWidget

app = QApplication(sys.argv)


class TestDataTab(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter('ignore', category=DeprecationWarning)
        self.widget = MainWidget()
        current_path = os.path.dirname(os.path.realpath(__file__))
        self.valid_data_path = os.path.join(current_path, '../../..', 'data/test/valid')
        self.invalid_data_path = os.path.join(current_path, '../../..', 'data/test/invalid')

    def test_data_tab_defaults(self):
        self.assertEqual(self.widget.num_row.value(), 1000)
        self.assertFalse(self.widget.survey_weights_chk.isChecked())
        self.assertTrue(self.widget.load_var_info_btn.isEnabled())
        self.assertEqual(self.widget.var_info_table.model().rowCount(), 0)
        self.assertEqual(self.widget.var_info_table.model().columnCount(), 4)

    def test_load_var_info(self):
        filename = os.path.join(self.valid_data_path, '01_var_names_and_types.csv')
        value = (filename, 'CSV Files (*.csv)')
        with patch.object(QFileDialog, 'getOpenFileName', return_value=value) as mock_method:
            QTest.mouseClick(self.widget.load_var_info_btn, Qt.MouseButton.LeftButton)
        self.assertEqual(self.widget.var_info_filename_field.text(), filename)
        self.assertGreater(self.widget.var_info_table.model().rowCount(), 0)

    def test_load_invalid_var_info(self):
        def dismiss_warning():
            warning_exists = False
            for wid in app.topLevelWidgets():
                if wid.__class__ == WarningMessage:
                    warning_exists = True
                    wid.accept()
            self.assertTrue(warning_exists)

        timer = QTimer(None)
        timer.timeout.connect(dismiss_warning)
        timer.start(20)

        filename = os.path.join(self.invalid_data_path, '01_invalid_data.csv')
        value = (filename, 'CSV Files (*.csv)')
        with patch.object(QFileDialog, 'getOpenFileName', return_value=value) as mock_method:
            QTest.mouseClick(self.widget.load_var_info_btn, Qt.MouseButton.LeftButton)
        self.assertEqual(self.widget.var_info_filename_field.text(), filename)
        self.assertEqual(self.widget.var_info_table.model().rowCount(), 0)


class TestAnalyticalOutputsTab(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter('ignore', category=DeprecationWarning)
        self.widget = MainWidget()

    def test_analytical_outputs_tab_defaults(self):
        self.assertTrue(self.widget.uni_weight_chk.isChecked())
        self.assertEqual(self.widget.outputs_layout.count(), 1)
        self.assertTrue(self.widget.add_output_btn.isEnabled())

    def test_add_output(self):
        self.assertTrue(self.widget.outputs_layout.itemAt(0).widget().delete_btn.isHidden())
        QTest.mouseClick(self.widget.add_output_btn, Qt.MouseButton.LeftButton)
        self.assertEqual(self.widget.outputs_layout.count(), 2)
        self.assertFalse(self.widget.outputs_layout.itemAt(0).widget().delete_btn.isHidden())

    def test_add_and_delete_output(self):
        QTest.mouseClick(self.widget.add_output_btn, Qt.MouseButton.LeftButton)
        del_btn = self.widget.outputs_layout.itemAt(0).widget().delete_btn
        self.assertFalse(del_btn.isHidden())
        QTest.mouseClick(del_btn, Qt.MouseButton.LeftButton)

        # Wait for signal to be processed
        QTest.qWait(100)
        # Replace with the commented out lines in PySide6
        # loop = QEventLoop()
        # QTimer.singleShot(0, loop.quit)
        # loop.exec_()

        self.assertEqual(self.widget.outputs_layout.count(), 1)
        self.assertTrue(self.widget.outputs_layout.itemAt(0).widget().delete_btn.isHidden())


class TestAdvancedSettingsTab(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter('ignore', category=DeprecationWarning)
        self.widget = MainWidget()

    def test_setting_defaults(self):
        self.assertEqual(self.widget.generations.value(), 500)
        self.assertEqual(self.widget.population_size.value(), 24)
        self.assertEqual(self.widget.initial_pop_dn.currentText(), "Uniform")
        self.assertEqual(self.widget.mut_rate.value(), 0.005)
        self.assertFalse(self.widget.mut_rate.isEnabled())
        self.assertTrue(self.widget.adaptive_mut_chk.isChecked())
        self.assertEqual(self.widget.mut_dist_cmb.currentText(), "Univariate")
        self.assertEqual(self.widget.mut_vars.currentText(), "")
        self.assertFalse(self.widget.use_crossover_chk.isChecked())
        self.assertEqual(self.widget.cross_rate.value(), 0.8)
        self.assertEqual(self.widget.cross_prob.value(), 0.1)
        self.assertEqual(self.widget.error_type_cmb.currentText(), "Mean Squared Error (MSE)")
        self.assertEqual(self.widget.error_power.value(), 2)
        self.assertEqual(self.widget.next_gen_cmb.currentText(), "Elite")
        self.assertGreaterEqual(self.widget.random_seed.value(), 0)
        self.assertLessEqual(self.widget.random_seed.value(), 1000)
        self.assertFalse(self.widget.diversity_measure_chk.isChecked())
        self.assertFalse(self.widget.save_results_chk.isChecked())

    def test_disable_adaptive_mutation(self):
        self.assertFalse(self.widget.mut_rate.isEnabled())
        self.assertTrue(self.widget.adaptive_mut_chk.isChecked())
        QTest.mouseClick(self.widget.adaptive_mut_chk, Qt.MouseButton.LeftButton)
        self.assertTrue(self.widget.mut_rate.isEnabled())
        self.assertFalse(self.widget.adaptive_mut_chk.isChecked())

    def test_disable_and_enable_adaptive_mutation(self):
        QTest.mouseClick(self.widget.adaptive_mut_chk, Qt.MouseButton.LeftButton)
        QTest.mouseClick(self.widget.adaptive_mut_chk, Qt.MouseButton.LeftButton)
        self.assertFalse(self.widget.mut_rate.isEnabled())
        self.assertTrue(self.widget.adaptive_mut_chk.isChecked())

    def test_enable_crossover(self):
        self.assertFalse(self.widget.use_crossover_chk.isChecked())
        self.assertTrue(self.widget.cross_rate.isHidden())
        self.assertTrue(self.widget.cross_prob.isHidden())
        QTest.mouseClick(self.widget.use_crossover_chk, Qt.MouseButton.LeftButton)
        self.assertTrue(self.widget.use_crossover_chk.isChecked())
        self.assertFalse(self.widget.cross_rate.isHidden())
        self.assertFalse(self.widget.cross_prob.isHidden())

    def test_enable_and_disable_crossover(self):
        QTest.mouseClick(self.widget.use_crossover_chk, Qt.MouseButton.LeftButton)
        QTest.mouseClick(self.widget.use_crossover_chk, Qt.MouseButton.LeftButton)
        self.assertFalse(self.widget.use_crossover_chk.isChecked())
        self.assertTrue(self.widget.cross_rate.isHidden())
        self.assertTrue(self.widget.cross_prob.isHidden())


class TestMainButtons(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter('ignore', category=DeprecationWarning)
        self.widget = MainWidget()

    def test_main_button_defaults(self):
        self.assertTrue(self.widget.validate_all_btn.isEnabled())
        self.assertTrue(self.widget.run_btn.isEnabled())
        self.assertTrue(self.widget.save_btn.isEnabled())


if __name__ == '__main__':
    unittest.main()