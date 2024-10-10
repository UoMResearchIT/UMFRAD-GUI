# SPDX-FileCopyrightText: 2024 University of Manchester
#
# SPDX-License-Identifier: apache-2.0

import sys
import time
import warnings
import unittest
import copy

from unittest.mock import patch
from PyQt6.QtCore import Qt, QTimer, QItemSelectionModel
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QDialogButtonBox, QTableWidgetItem
from ..widgets.main_widget import MainWidget
from ..widgets.dialogs import ColInfoDialog

app = QApplication(sys.argv)


class TestInputsTab(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter('ignore', category=DeprecationWarning)
        self.widget = MainWidget()

    def test_input_defaults(self):
        self.assertEqual(self.widget.num_row.value(), 1)
        self.assertEqual(self.widget.num_col.value(), 1)
        self.assertEqual(self.widget.col_info_table_view.model().rowCount(), 1)
        self.assertEqual(self.widget.col_info_table_view.model().columnCount(), 4)
        self.assertTrue(self.widget.col_info_add_btn.isEnabled())
        self.assertFalse(self.widget.col_info_edit_btn.isEnabled())
        self.assertFalse(self.widget.col_info_delete_btn.isEnabled())
    
    def test_edit_btn_enabled_when_cell_selected(self):
        btn = self.widget.col_info_edit_btn
        selection_flag = QItemSelectionModel.SelectionFlag.ClearAndSelect
        selection_model = self.widget.col_info_table_view.selectionModel()
        table_model = self.widget.col_info_table_view.model()

        self.assertFalse(btn.isEnabled())
        for i in range(4):
            selection_model.select(table_model.index(0, i), selection_flag)
            self.assertTrue(btn.isEnabled())

    def test_edit_btn_enabled_when_cells_in_single_row_selected(self):
        btn = self.widget.col_info_edit_btn
        self.select_cells_in_row_and_test_btn(btn)

    def test_edit_btn_disabled_when_cells_in_multiple_rows_selected(self):
        selection_model = self.widget.col_info_table_view.selectionModel()
        table_model = self.widget.col_info_table_view.model()

        self.widget.col_info_table_view.model().insertRows(['', 'Categorical', '', ''], -1, 1)

        selection_model.select(table_model.index(0, 0), QItemSelectionModel.SelectionFlag.Select)
        selection_model.select(table_model.index(1, 0), QItemSelectionModel.SelectionFlag.Select)

        self.assertFalse(self.widget.col_info_edit_btn.isEnabled())

    def test_delete_btn_enabled_when_cell_selected(self):
        btn = self.widget.col_info_delete_btn
        selection_flag = QItemSelectionModel.SelectionFlag.ClearAndSelect
        selection_model = self.widget.col_info_table_view.selectionModel()
        table_model = self.widget.col_info_table_view.model()

        self.assertFalse(btn.isEnabled())
        for i in range(4):
            selection_model.select(table_model.index(0, i), selection_flag)
            self.assertTrue(btn.isEnabled())

    def test_delete_btn_enabled_when_cells_in_single_row_selected(self):
        btn = self.widget.col_info_delete_btn
        self.select_cells_in_row_and_test_btn(btn)

    def test_delete_btn_enabled_when_cells_in_multiple_rows_selected(self):
        selection_model = self.widget.col_info_table_view.selectionModel()
        table_model = self.widget.col_info_table_view.model()

        self.widget.col_info_table_view.model().insertRows(['', 'Categorical', '', ''], -1, 1)

        selection_model.select(table_model.index(0, 0), QItemSelectionModel.SelectionFlag.Select)
        selection_model.select(table_model.index(0, 1), QItemSelectionModel.SelectionFlag.Select)
        selection_model.select(table_model.index(1, 0), QItemSelectionModel.SelectionFlag.Select)

        self.assertTrue(self.widget.col_info_delete_btn.isEnabled())

    def test_delete_variable_details(self):
        num_vars = self.widget.col_info_table_view.model().rowCount()
        selection_model = self.widget.col_info_table_view.selectionModel()
        table_model = self.widget.col_info_table_view.model()

        selection_model.select(table_model.index(0, 0), QItemSelectionModel.SelectionFlag.Select)
        QTest.mouseClick(self.widget.col_info_delete_btn, Qt.MouseButton.LeftButton)

        self.assertEqual(self.widget.col_info_table_view.model().rowCount(), num_vars - 1)

    # Integration tests

    def test_add_empty_variable_details(self):
        num_vars = self.widget.col_info_table_view.model().rowCount()

        def accept_dlg():
            self.assertIsNotNone(self.widget.current_dialog)
            if self.widget.current_dialog is not None:
                self.widget.current_dialog.accept()

        timer = QTimer(None)
        timer.timeout.connect(accept_dlg)
        timer.start(10)

        QTest.mouseClick(self.widget.col_info_add_btn, Qt.MouseButton.LeftButton)
        
        self.assertEqual(self.widget.col_info_table_view.model().rowCount(), num_vars + 1)

    def test_edit_variable_details(self):
        table_view = self.widget.col_info_table_view
        table_model = table_view.model()

        num_vars = table_model.rowCount()
        data = copy.deepcopy(table_model.getData())

        table_view.selectionModel().select(table_model.index(0, 1), QItemSelectionModel.SelectionFlag.ClearAndSelect)

        self.assertTrue(table_view.selectionModel().hasSelection())
        self.assertTrue(self.widget.col_info_edit_btn.isEnabled())

        def edit_and_accept_dlg():
            dlg = self.widget.current_dialog
            self.assertIsNotNone(dlg)
            if dlg is not None:
                dlg.name_field.setText('CARS')
                dlg.type_field.setCurrentText('Integer')
                dlg.val_table.setItem(0, 0, QTableWidgetItem('1'))
                dlg.val_table.setItem(0, 1, QTableWidgetItem('0.5274397814750434'))
                dlg.val_table.insertRow(1)
                dlg.val_table.setItem(1, 0, QTableWidgetItem('0'))
                dlg.val_table.setItem(1, 1, QTableWidgetItem('0.47256021852495655'))
                dlg.accept()

        timer = QTimer(None)
        timer.timeout.connect(edit_and_accept_dlg)
        timer.start(10)

        QTest.mouseClick(self.widget.col_info_edit_btn, Qt.MouseButton.LeftButton)
        
        self.assertEqual(table_model.rowCount(), num_vars)
        self.assertNotEqual(table_model.getData(), data)
        self.assertEqual(table_model.getData()[0], ['CARS', 'Integer', '1,0', '0.5274397814750434,0.47256021852495655'])

    # Helper functions

    def select_cells_in_row_and_test_btn(self, btn):
        selection_model = self.widget.col_info_table_view.selectionModel()
        table_model = self.widget.col_info_table_view.model()

        bool_lists = []
        for i in range(3, 16, 1):
            bool_lists.append([bool(i & (1 << n)) for n in range(4)])
        bool_lists.pop(5)
        bool_lists.pop(1)

        for selections in bool_lists:
            num_true = 0
            for i in range(len(selections)):
                if selections.pop():
                    num_true += 1
                    selection_model.select(table_model.index(0, i), QItemSelectionModel.SelectionFlag.Select)
                else:
                    selection_model.select(table_model.index(0, i), QItemSelectionModel.SelectionFlag.Deselect)
            self.assertTrue(len(selection_model.selectedIndexes()) > 1)
            self.assertEqual(len(selection_model.selectedIndexes()), num_true)
            self.assertTrue(btn.isEnabled())


class TestStatisticsTab(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter('ignore', category=DeprecationWarning)
        self.widget = MainWidget()
    
    def test_stat_defaults(self):
        self.assertTrue(self.widget.add_stat_btn.isEnabled())
        self.assertEqual(self.widget.stat_option.currentText(), 'Select Type of Statistics')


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
        self.assertTrue(self.widget.load_inputs_btn.isEnabled())
        self.assertFalse(self.widget.save_inputs_btn.isEnabled())
        self.assertTrue(self.widget.run_btn.isEnabled())
        self.assertFalse(self.widget.view_btn.isEnabled())
        self.assertFalse(self.widget.save_inputs_btn.isEnabled())


if __name__ == '__main__':
    unittest.main()