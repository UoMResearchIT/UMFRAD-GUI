# SPDX-FileCopyrightText: 2024 - 2025 University of Manchester
#
# SPDX-License-Identifier: apache-2.0

from PySide6.QtWidgets import QDialog, QMessageBox


class WarningMessage(QMessageBox):
    def __init__(self, parent, text, informative_text=None, detailed_text=None):
        super().__init__(QMessageBox.Icon.Warning, "Alert", text, buttons=QMessageBox.StandardButton.Ok, parent=parent)
        self.setInformativeText(informative_text) if informative_text is not None else None
        self.setDetailedText(detailed_text) if detailed_text is not None else None
