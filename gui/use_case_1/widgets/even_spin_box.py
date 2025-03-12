# SPDX-FileCopyrightText: 2024 - 2025 University of Manchester
#
# SPDX-License-Identifier: apache-2.0

from PyQt6.QtCore import pyqtSlot, pyqtSignal, QSignalBlocker
from PyQt6.QtWidgets import QSpinBox


class EvenSpinBox(QSpinBox):
    even_value_changed = pyqtSignal(int)

    def __init__(self, parent=None, min=0, max=99, value=0):
        super().__init__(parent)

        # Connect
        self.valueChanged.connect(lambda value: self.current_value_changed(value))

        # Disable keyboard tracking so gui doesn't prevent user typing 
        # numbers such as 12 (first numerical character is odd)
        self.setKeyboardTracking(False) 

        # Self
        with QSignalBlocker(self):
            self.setValue(value)
        self.setMinimum(min)
        self.setMaximum(max)
        self.setSingleStep(2)

        # Initialise variable
        self._previous_value = value

    @pyqtSlot()
    def current_value_changed(self, value):
        # If the new value is not even, revert to previous value
        if value % 2 != 0:
            with QSignalBlocker(self):
                self.setValue(self._previous_value)
            return
        
        # Save the new value and emit a signal if the value is different
        if self._previous_value != value:
            self.even_value_changed.emit(value)
            self._previous_value = value
