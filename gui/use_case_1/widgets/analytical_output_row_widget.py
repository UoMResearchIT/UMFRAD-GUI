# SPDX-FileCopyrightText: 2024 University of Manchester
#
# SPDX-License-Identifier: apache-2.0

import qtawesome as qta

from PyQt6.QtCore import pyqtSlot
from PyQt6.QtWidgets import QWidget, QLabel, QComboBox, QDoubleSpinBox, QLineEdit, QPushButton, QToolButton, QSizePolicy, QHBoxLayout, QFileDialog

from ..models.file import FileModel


class AnalyticalOutputRowWidget(QWidget):
    def __init__(self, index, uniform_weight):
        super().__init__()

        # Output label
        self.output_label = QLabel('Output ' + str(index))

        # Ouput type combobox
        self.output_type_cmb = QComboBox()
        self.output_type_cmb.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.output_type_cmb.addItem('Select type')
        for file_type in [t for t in FileModel.Type][3:]:
            self.output_type_cmb.addItem(file_type.label, file_type)

        # Output weight label and spinbox
        self.weight_label = QLabel('Weight:')
        self.weight_spinbox = QDoubleSpinBox()
        self.weight_spinbox.setMaximum(1)
        self.weight_spinbox.setSingleStep(0.1)

        # Hide weight label and spinbox if user want to weight each output equally
        if uniform_weight:
            self.weight_label.hide()
            self.weight_spinbox.hide()

        # Filename field
        self.filename_field = QLineEdit()
        self.filename_field.setObjectName('filename_field')
        self.filename_field.setReadOnly(True)
        self.filename_field.setClearButtonEnabled(True)
        clear_btn = self.filename_field.findChild(QToolButton)
        clear_btn.defaultAction().setIcon(qta.icon('fa5s.trash'))
        clear_btn.setEnabled(True) # Enable after changing icon
        clear_btn.clicked.connect(self.clear_actions)

        # Load button
        self.load_btn = QPushButton('Load file')
        self.load_btn.clicked.connect(self.load_file)

        # Delete button
        self.delete_btn = QToolButton()
        self.delete_btn.setIcon(qta.icon('fa5s.minus'))
        self.delete_btn.hide() if index == 1 else None
        self.delete_btn.clicked.connect(self.delete_row)

        # Layout
        hbox = QHBoxLayout()
        hbox.addWidget(self.output_label)
        hbox.addWidget(self.output_type_cmb)
        hbox.addWidget(self.weight_label)
        hbox.addWidget(self.weight_spinbox)
        hbox.addWidget(self.filename_field)
        hbox.addWidget(self.load_btn)
        hbox.addWidget(self.delete_btn)

        # Self
        self.setLayout(hbox)
        self.layout().setContentsMargins(0,0,0,0)

    @pyqtSlot()
    def clear_actions(self):
        # Remove validation status action icon
        if self.filename_field.actions():
            self.filename_field.removeAction(self.filename_field.actions()[0])

    @pyqtSlot()
    def load_file(self):
        filename = QFileDialog.getOpenFileName(self, "Open File", "", "CSV Files (*.csv)")
        if not filename[0]:
            return
        self.filename_field.setText(filename[0])

        # Initialise or reset validation status icon
        icon = qta.icon('fa5s.circle')
        if self.filename_field.actions():
            self.filename_field.actions()[0].setIcon(icon)
        else:
            self.filename_field.addAction(icon, QLineEdit.ActionPosition.TrailingPosition)

    @pyqtSlot()
    def delete_row(self):
        self.deleteLater()
