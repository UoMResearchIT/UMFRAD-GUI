# SPDX-FileCopyrightText: 2024 University of Manchester
#
# SPDX-License-Identifier: apache-2.0

from PyQt6 import uic
from PyQt6.QtCore import pyqtSlot
from PyQt6.QtWidgets import QDialog, QHeaderView


class ColInfoDialog(QDialog):
    def __init__(self):
        super().__init__()
        uic.loadUi('gui/use_case_1/widgets/col_info_dialog.ui', self)
        self.val_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.add_btn.clicked.connect(self.add_val_row)
        self.delete_btn.clicked.connect(self.delete_val_row)

    @pyqtSlot()
    def add_val_row(self):
        self.val_table.insertRow(self.val_table.rowCount())

    @pyqtSlot()
    def delete_val_row(self):
        selected_rows = []
        for m_index in self.val_table.selectionModel().selectedIndexes():
            selected_rows.append(m_index.row()) if m_index.row() not in selected_rows else 0
        for i in selected_rows:
            self.val_table.removeRow(i)


class WarningDialog(QDialog):
    def __init__(self):
        super().__init__()
        uic.loadUi('gui/use_case_1/widgets/warning_dialog.ui', self)
