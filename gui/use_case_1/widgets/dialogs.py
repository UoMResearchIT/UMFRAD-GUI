# SPDX-FileCopyrightText: 2024 University of Manchester
#
# SPDX-License-Identifier: apache-2.0

from PyQt6 import uic
from PyQt6.QtCore import pyqtSlot
from PyQt6.QtWidgets import QDialog, QMessageBox, QHeaderView, QTableWidgetItem


class ColInfoDialog(QDialog):
    def __init__(self, parent=None, data=[]):
        super().__init__(parent=parent)
        self.data = data
        uic.loadUi('gui/use_case_1/widgets/col_info_dialog.ui', self)
        self.val_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.add_btn.clicked.connect(self.add_val_row)
        self.delete_btn.clicked.connect(self.delete_val_row)
        self.btn_box.accepted.connect(self.accept)

        if data:
            self.name_field.setText(data[0])
            self.type_field.setCurrentText(data[1])

            values = data[2].split(',')
            proportions = data[3].split(',')
            self.val_table.setRowCount(len(values))
            for i in range(len(values)):
                self.val_table.setItem(i, 0, QTableWidgetItem(values[i]))
                self.val_table.setItem(i, 1, QTableWidgetItem(proportions[i]))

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
    
    @pyqtSlot()
    def accept(self):
        self.data = []

        self.data.append(self.name_field.text())
        self.data.append(self.type_field.currentText())

        values = []
        proportions = []
        for row in range(self.val_table.rowCount()):
            if self.val_table.item(row, 0) is not None and self.val_table.item(row, 1) is not None:
                values.append(self.val_table.item(row, 0).data(0))
                proportions.append(self.val_table.item(row, 1).data(0))
        self.data.append(','.join(values))
        self.data.append(','.join(proportions))

        super().accept()


class WarningMessage(QMessageBox):
    def __init__(self, parent, text, informative_text=None, detailed_text=None):
        super().__init__(QMessageBox.Icon.Warning, "Alert", text, buttons=QMessageBox.StandardButton.Ok, parent=parent)
        self.setInformativeText(informative_text) if informative_text is not None else None
        self.setDetailedText(detailed_text) if detailed_text is not None else None
