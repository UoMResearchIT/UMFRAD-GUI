# SPDX-FileCopyrightText: 2024 University of Manchester
#
# SPDX-License-Identifier: apache-2.0

from PyQt6 import uic
from PyQt6.QtCore import pyqtSlot, QRegularExpression
from PyQt6.QtWidgets import QDialog, QFileDialog, QMessageBox, QPushButton, QLineEdit


class LoadConfigDialog(QDialog):
    """
    Variables:

    var_name_type_fname

    uni_cat_int_fnames
    uni_continuous_fnames
    bi_cat_int_fnames

    cond_means_fnames
    cond_medians_fnames
    bi_cond_means_fnames
    bi_cond_medians_fnames

    binary_log_reg_fnames
    binary_log_reg_with_cat_predictors_fnames

    linear_reg_fnames
    linear_reg_with_cat_predictors_fnames

    correlation_matrix_fnames
    pca_fnames
    k_means_cluster_analysis_fnames
    """

    def __init__(self, parent=None, data=[]):
        super().__init__(parent=parent)
        uic.loadUi('gui/use_case_1/widgets/load_config_dialog.ui', self)
        self.btn_box.accepted.connect(self.accept)

        browse_btn_regex = QRegularExpression("browse_[a-z\\_]+_btn")
        self._browse_btns = self.findChildren(QPushButton, browse_btn_regex)
        self._filenames = []

        for i, button in enumerate(self._browse_btns):
            name = button.objectName()[7:-4]
            name += "_fname" if name == "var_name_type" else "_fnames"
            self._filenames.append(self.findChild(QLineEdit, name))
            # Note: Lambda captures the variable and not the value, so will use the final value of the loop variable.
            #       Assigning i to index avoids this.
            button.clicked.connect(lambda checked, index=i: self.browse_files(index)) 

    @pyqtSlot()
    def browse_files(self, index):
        filename = QFileDialog.getOpenFileName(self, "Open File", "", "CSV Files (*.csv)")
        if not filename[0]:
            return
        self._filenames[index].setText(filename[0])

    @pyqtSlot()
    def accept(self):
        self.data = []

        for filenames in self._filenames:
            self.data.append(filenames.text())

        super().accept()


class WarningMessage(QMessageBox):
    def __init__(self, parent, text, informative_text=None, detailed_text=None):
        super().__init__(QMessageBox.Icon.Warning, "Alert", text, buttons=QMessageBox.StandardButton.Ok, parent=parent)
        self.setInformativeText(informative_text) if informative_text is not None else None
        self.setDetailedText(detailed_text) if detailed_text is not None else None
