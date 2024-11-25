# SPDX-FileCopyrightText: 2024 University of Manchester
#
# SPDX-License-Identifier: apache-2.0

import csv
import json
import os
import sys

import numpy as np
import pandas as pd
import qtawesome as qta

from datetime import datetime
from sklearn import preprocessing
from sklearn.preprocessing import StandardScaler

from PyQt6 import uic
from PyQt6.QtCore import pyqtSlot, Qt, QRect, QTimer, QSize
from PyQt6.QtWidgets import QMainWindow, QFileDialog, QPushButton, QLineEdit, QTableWidgetItem, QStyledItemDelegate, QStyleOptionViewItem, QToolButton, QHeaderView, QMessageBox

from .dialogs import WarningMessage
from .checkable_combo_box import CheckableComboBox
from .analytical_output_row_widget import AnalyticalOutputRowWidget
from ..models.file import FileModel

sys.path.append(os.path.abspath('UMFRAD/code'))

import EA_functions as ea
import EA_utility_risk_functions as urfuncs


class MainWidget(QMainWindow):
    def __init__(self):
        super().__init__()
        uic.loadUi('gui/use_case_1/widgets/main_widget.ui', self)

        # Main buttons clicked
        self.run_btn.clicked.connect(self.run_ea)
        self.save_btn.clicked.connect(self.open_save_dialog)
        self.validate_all_btn.clicked.connect(self.validate_all)

        # Enable filename field clear button and replace icon
        self.var_info_filename_field.setClearButtonEnabled(True)
        clear_btn = self.var_info_filename_field.findChild(QToolButton)
        clear_btn.defaultAction().setIcon(qta.icon('fa5s.trash'))
        clear_btn.setEnabled(True) # Enable after changing icon
        clear_btn.clicked.connect(self.clear_actions)

        # Load names and types file button clicked
        self.load_var_info_btn.clicked.connect(self.load_var_info_file)

        # Variable names and types file changed
        self.var_info_filename_field.textChanged.connect(self.Initialise_var_info_file_model)
        self.var_info_filename_field.textChanged.connect(self.update_var_info_table)

        # Initialise variable information table
        self.var_info_table.setItemDelegate(RightIconItemDelegate())
        self.var_info_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)

        # Analytical outputs tab
        self.add_output_btn.clicked.connect(self.add_output)
        self.uni_weight_chk.stateChanged.connect(self.output_weight_check_changed)
        self.add_output()

        # Advanced settings tab
        self.reset_settings_btn.clicked.connect(self.reset_settings)
        self.adaptive_mut_chk.stateChanged.connect(self.adaptive_mutation_check_changed)

        # =================================================================================
        # TODO: Remove

        # Initialise CheckableComboBoxes in advanced settings tab
        self.catcols = CheckableComboBox(parent=self.settings_tab)
        self.catcols.setGeometry(QRect(190, 180, 251, 22))
        self.catcols.setObjectName('catcols')
        self.catcols.addItems(['AREAP', 'SEX', 'ETHGROUP', 'LTILL', 'TENURE'])
        for i in range(5):
            self.catcols.model().item(i).setCheckState(Qt.CheckState.Checked)

        self.numcols = CheckableComboBox(parent=self.settings_tab)
        self.numcols.setGeometry(QRect(190, 220, 251, 22))
        self.numcols.setObjectName('numcols')

        self.ref_levels = CheckableComboBox(parent=self.settings_tab)
        self.ref_levels.setGeometry(QRect(190, 260, 251, 22))
        self.ref_levels.setObjectName('ref_levels')
        self.ref_levels.addItems(['AREAP_51','SEX_1','ETHGROUP_1','LTILL_2','TENURE_1'])
        for i in range(5):
            self.ref_levels.model().item(i).setCheckState(Qt.CheckState.Checked)

        self.job_num_cores.hide()
        self.job_max_nbytes.hide()
        self.catcols.hide()
        self.numcols.hide()
        self.ref_levels.hide()
        # =================================================================================

        # Initialise variables
        self._current_dialog = None
        self.best_df = None
        self._var_info_file = None

    @property
    def current_dialog(self):
        return self._current_dialog

    @pyqtSlot()
    def run_ea(self):
        # Input validation: number of rows and columns
        if self.num_row.value() is None:
            self.display_warning("Number of rows is required")
            return

        # Import json file
        with open(os.path.join('data', 'config_files', 'var_dns.json'), 'r') as fp:
            var_dns = json.load(fp)
        var_dns_dec = [['PAY','HEIGHT'], [5, 1.24], [100.00, 1.89], [31.45, None], [10.44, None], [0,2], [True, False], [[-99],[]], [[0.1],[]],[0,4]]
        var_types = {'AREAP':'cat','AGE':'int','SEX':'cat','ETHGROUP':'cat','LTILL':'cat','TENURE':'cat','CARS':'cat','PAY':'float','HEIGHT':'float'}

        # TODO: Input validation of statistics
        # Load logistic regression, which is an output of some function, an input of EA
        outp1 = pd.read_csv('data/output1_logreg.csv', index_col=0)
        outp1.index.name = 'features'
        print(outp1)

        # Initialise parameters and variables
        population_size = self.population_size.value()
        job_num_cores = self.job_num_cores.value()
        job_max_nbytes = str(self.job_max_nbytes.value()) + 'M'
        catcols = self.catcols.currentData()
        numcols = self.numcols.currentData()
        predictors = ['AREAP', 'AGE', 'SEX', 'ETHGROUP', 'LTILL', 'TENURE']
        target = 'CARS'
        ref_levels = self.ref_levels.currentData()
        le = preprocessing.LabelEncoder()
        scaler = StandardScaler()
        generations = self.generations.value()

        # ====================================================
        # ======================== EA ========================
        # ====================================================

        # Initialise EA 

        results_filename = None
        results_filename_ch = None
        # results_filename_diversity = None
        # results_filename_diversity_coeffs = None
        verbose = False

        if self.save_results_chk.isChecked():
            # Save files to directory
            results_folder = QFileDialog.getExistingDirectory(self, "Select Folder")
            if not results_folder:
                return

            results_filename = os.path.join(results_folder, 'test_mse.csv')
            results_filename_ch = os.path.join(results_folder, 'test_mse_ch.csv')
            # results_filename_diversity = os.path.join(results_folder, 'test_mse_diversity.csv')
            # results_filename_diversity_coeffs = os.path.join(results_folder, 'test_mse_diversity_coeffs.csv')
            verbose = True

        random_sd = 123  # random seed

        # initialise population, store the scores in initial file
        pop,scores = ea.setup_initial_pop(var_dns,population_size, initial_pop_dn='uniform',rand_seed=random_sd,
                                        filename=results_filename,output1=outp1,catvars=catcols, numvars=numcols,
                                        target=target,predictors=predictors,reflevels=ref_levels, le=le, scaler=scaler,
                                        errortype='mse',source_distribution_dec=var_dns_dec,diversity_meas=False,
                                        joblib_num_cores=job_num_cores,joblib_max_nbytes=job_max_nbytes, verbose=verbose)
        # print Population initialised using {initial_pop_dn} distribution
        # print Scores calculated

        # initialise variables to store the 'best' dataframe across all generations
        best_score = 100            # best score - choose very high to initialise
        best_df = pop[0]            # dataset with best score
        best_gen = 0                # generation with best score

        # Prints
        # print(pop[0].head())
        # print(scores)

        # Raise error if condition not met (GUI: in the form of an alert?)
        assert np.max(scores) > 4
        assert np.std(scores) < 0.3, np.std(scores)

        # Run EA
        for i in range(generations):
            m_rate=0.01   # constant mutation rate
            pop, scores = ea.GA_parallel(pop=pop, scores_pop=scores, pop_size=population_size, source_distribution=var_dns,
                                        source_distribution_dec=var_dns_dec,var_types=var_types,filename=results_filename,filename_ch=results_filename_ch,
                                        output1=outp1,catvars=catcols, numvars=numcols,target=target,predictors=predictors,reflevels=ref_levels, 
                                        le=le, scaler=scaler, errortype='mse',joblib_num_cores=-2, joblib_max_nbytes='10M', 
                                        cross_rate=0, cross_prob=None, mut_rate=m_rate, mut_dist='univariate',
                                        next_gen='best',verbose=verbose)  
            
            print(f"Gen {i} at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} min {np.min(scores)}, mean {np.mean(scores)}")
            
            # Store the current "best" dataframe and the generation
            if min(scores) < best_score:
                best_score = min(scores)
                best_df = pop[scores.index(best_score)]
                best_gen = i
            
            # Dataset with minimum score found
            if min(scores) == 0:
                break

        print(f'minimum score score was {best_score} at generation {best_gen}')
        self.best_score = best_score
        self.best_df = best_df
        self.best_gen = best_gen

        # Compare the regression coefficients for the optimal synthetic dataset with the original coefficients
        df = pop[0][predictors + [target]]
        df = urfuncs.preprocess_cols(df, catcols, numcols, le, scaler, drop_orig_col=True)
        df = df.drop(ref_levels, axis=1)
        df_coeffs = urfuncs.run_logreg(df, 'CARS')
        pd.concat([outp1, df_coeffs], axis=0)

        print(scores)

        # Check final scores are better than initial scores and smaller range
        # Raise error if condition not met (GUI: in the form of an alert?)
        assert np.max(scores) < 2.5
        assert np.std(scores) < 0.05, np.std(scores)

    @pyqtSlot()
    def open_save_dialog(self):
        if self.best_df is not None:
            # Save file dialog
            filename = QFileDialog.getSaveFileName(self, "Save File", "best_dataset.csv", "CSV Files (*.csv)")
            if not filename[0]:
                return
            path = filename[0] if filename[0].endswith('.csv') else filename[0] + '.csv'
            self.best_df.to_csv(path, encoding='utf-8', index=False, header=True)
        else:
            WarningMessage(self, "Please generate the output before saving.").exec()

    def validate_all_recursive(self, files, icon_objects):
        data_tab_types = [FileModel.Type.VAR_INFO, FileModel.Type.UNI_CAT_INT, FileModel.Type.UNI_CONT]

        if files:
            file = files[0]
            icon_object = icon_objects[0]

            # Show relevant tab
            if file.type in data_tab_types and self.tabWidget.currentWidget() != self.data_tab:
                self.tabWidget.setCurrentWidget(self.data_tab)
            if file.type not in data_tab_types and self.tabWidget.currentWidget() != self.outputs_tab:
                self.tabWidget.setCurrentWidget(self.outputs_tab)

            # Update validation status and icon, 
            # or remove file and icon_object from list if no further updates
            if file.validation_status == FileModel.ValidationStatus.PENDING:
                self.set_validation_status_and_icon(file, FileModel.ValidationStatus(2), icon_object)
            elif file.validation_status == FileModel.ValidationStatus.IN_PROGRESS:
                self.set_validation_status_and_icon(file, FileModel.ValidationStatus(len(files) % 2 + 3), icon_object)
            else:
                files.pop(0)
                icon_objects.pop(0)

            QTimer.singleShot(1000, lambda: self.validate_all_recursive(files, icon_objects))
        else:
            QTimer.singleShot(1000, lambda: WarningMessage(self, "There are errors in the uploaded CSVs", informative_text="<informative text>", detailed_text="<detailed text>").exec())

    @pyqtSlot()
    def validate_all(self):
        # TODO: Validation using path and type of FilemModels, remove mock validation
        files = []
        icon_objects = []

        # Move to Data tab for the following validations
        self.tabWidget.setCurrentWidget(self.data_tab)

        if self._var_info_file is None:
            WarningMessage(self, "Variable names and types file is mandatory.").exec()
            return

        files.append(self._var_info_file)
        for action in self.var_info_filename_field.actions():
            icon_objects.append(action)
        self.set_validation_status_and_icon(files[0], FileModel.ValidationStatus.PENDING, icon_objects[0])

        for row in range(self.var_info_table.rowCount()):
            if self.var_info_table.item(row, 2) is None:
                # TODO: Check if there should be a warning here for missing data 
                continue

            filename = self.var_info_table.item(row, 2).text()
            var_type = self.var_info_table.item(row, 1).text()

            if filename and var_type in ['Integer', 'Categorical']:
                files.append(FileModel(filename, FileModel.Type.UNI_CAT_INT, FileModel.ValidationStatus.PENDING))
            elif filename and var_type == 'Continuous':
                files.append(FileModel(filename, FileModel.Type.UNI_CONT, FileModel.ValidationStatus.PENDING))
            icon_objects.append(self.var_info_table.item(row, 2))

        # Move to Analytical Outputs tab for the remaining validations
        self.tabWidget.setCurrentWidget(self.outputs_tab)

        outputs_num = self.outputs_layout.count()
        for i in range(outputs_num):
            widget = self.outputs_layout.itemAt(i).widget()
            filename = widget.filename_field.text()
            var_type = widget.output_type_cmb.currentData()

            # TODO: Validation message for more than one invalid analytical outputs
            if not filename and var_type is None and outputs_num == 1:
                WarningMessage(self, "There must be one or more analytical outputs.").exec()
                return
            if not filename and var_type is None:
                WarningMessage(self, f"Please fill in analytical output {i + 1}.").exec()
                return
            if not filename:
                WarningMessage(self, f"Please load analytical output {i + 1}.").exec()
                return
            if var_type is None:
                WarningMessage(self, f"Please select the type of analytical output {i + 1}.").exec()
                return

            files.append(FileModel(filename, var_type, FileModel.ValidationStatus.PENDING))
            for action in widget.filename_field.actions():
                icon_objects.append(action)

        # Mock validation
        QTimer.singleShot(0, lambda: self.validate_all_recursive(files, icon_objects))

    @pyqtSlot()
    def clear_actions(self):
        # Remove validation status action icon
        if self.var_info_filename_field.actions():
            self.var_info_filename_field.removeAction(self.var_info_filename_field.actions()[0])

    @pyqtSlot()
    def load_var_info_file(self):
        filename = QFileDialog.getOpenFileName(self, "Open File", "", "CSV Files (*.csv)")
        if not filename[0]:
            return
        self.var_info_filename_field.setText(filename[0])

    @pyqtSlot()
    def Initialise_var_info_file_model(self):
        filename = self.var_info_filename_field.text()
        if not filename:
            self._var_info_file = None
            return

        # Initialise or reset validation status icon
        status = FileModel.ValidationStatus.IN_PROGRESS
        if self.var_info_filename_field.actions():
            self._var_info_file.path = filename
            self.set_validation_status_and_icon(self._var_info_file, status, self.var_info_filename_field.actions()[0])
        else:
            self._var_info_file = FileModel(filename, FileModel.Type.VAR_INFO, status)
            self.var_info_filename_field.addAction(self.get_icon(status), QLineEdit.ActionPosition.TrailingPosition)
        # action.triggered.connect()

    @pyqtSlot()
    def update_var_info_table(self):
        filename = self.var_info_filename_field.text()
        table = self.var_info_table

        # Reset table
        table.setRowCount(0)
        table.setMinimumSize(QSize(0, 0))

        # End update as user removed the filename
        if not filename:
            return

        actions = [a for a in self.var_info_filename_field.actions()]

        # Read the file and update table
        with open(filename, newline='') as file:
            reader = csv.reader(file, delimiter=',')
            if next(reader) == ['Variable_name', 'Type']:
                for i, row in enumerate(reader):
                    # Validation: 
                    if len(row) != 2 or row[1] not in ['Integer', 'Categorical', 'Continuous']:
                        WarningMessage(self, "Invalid row encountered, variable information not loaded.").exec()
                        table.setRowCount(0)
                        self.set_validation_status_and_icon(self._var_info_file, FileModel.ValidationStatus.INVALID, actions[0])
                        return
                    # Insert the validated row
                    table.insertRow(i)
                    table.setItem(i, 0, QTableWidgetItem(row[0]))
                    table.setItem(i, 1, QTableWidgetItem(row[1]))
                    table.setCellWidget(i, 3, QPushButton("Load file"))
                    # Note: Lambda captures the variable and not the value, so will use the final value of the loop variable.
                    #       Assigning i to row avoids this.
                    table.cellWidget(i, 3).clicked.connect(lambda checked, row=i: self.browse_and_set_cell_path(row))
            else: 
                WarningMessage(self, "Invalid header.").exec()
                self.set_validation_status_and_icon(self._var_info_file, FileModel.ValidationStatus.INVALID, actions[0])
                return

        self.set_validation_status_and_icon(self._var_info_file, FileModel.ValidationStatus.VALID, actions[0])

        # Set table size
        h = table.horizontalHeader().height() + 2
        for i in range(table.rowCount()):
            h += table.rowHeight(i)
        table.setMinimumSize(QSize(0, h))

    @pyqtSlot()
    def browse_and_set_cell_path(self, row):
        filename = QFileDialog.getOpenFileName(self, "Open File", "", "CSV Files (*.csv)")
        if not filename[0]:
            return

        icon = self.get_icon(FileModel.ValidationStatus.PENDING)
        self.var_info_table.setItem(row, 2, QTableWidgetItem(icon, filename[0]))

    @pyqtSlot()
    def add_output(self):
        outputs_num = self.outputs_layout.count()

        # Show delete button of the first output widget
        if outputs_num == 1:
            self.outputs_layout.itemAt(0).widget().delete_btn.show()

        # Get analytical outputs file types and the currently selected file types 
        file_types = [t for t in FileModel.Type][3:]
        selected_types = []
        for i in range(outputs_num):
            cmb_data = self.outputs_layout.itemAt(i).widget().output_type_cmb.currentData() 
            if isinstance(cmb_data, FileModel.Type):
                selected_types.append(cmb_data)

        # Add new output widget to layout
        output = AnalyticalOutputRowWidget(outputs_num + 1, self.uni_weight_chk.isChecked(), file_types, selected_types)
        output.current_output_type_changed.connect(lambda index, prev_idx: self.output_cmb_index_changed(index, prev_idx, output.output_type_cmb))
        output.destroyed.connect(self.output_destroyed)
        self.outputs_layout.addWidget(output)

    @pyqtSlot()
    def output_cmb_index_changed(self, index, prev_idx, output_type_cmb):
        comboboxes = [self.outputs_layout.itemAt(i).widget().output_type_cmb for i in range(self.outputs_layout.count())]

        # Enable the previously selected output type in combobox
        # if the previous type is disabled (single load types)
        if prev_idx > 0 and not output_type_cmb.itemData(prev_idx).is_multi():
            for cmb in comboboxes:
                cmb.model().item(prev_idx).setEnabled(True)

        # Disable the current output type in other comboboxes 
        # if the selected type is a single load type 
        if index > 0 and not output_type_cmb.currentData().is_multi():
            for cmb in comboboxes:
                if cmb != output_type_cmb:
                    cmb.model().item(index).setEnabled(False)

    @pyqtSlot()
    def output_destroyed(self):
        outputs_num = self.outputs_layout.count()
        widgets = [self.outputs_layout.itemAt(i).widget() for i in range(outputs_num)]

        # If number of outputs after deletion (not destroyed yet so outputs_num == 2) is 1,
        # hide the delete button of the remaining widget and re-write index if required
        if outputs_num == 2:
            if isinstance(widgets[0], AnalyticalOutputRowWidget):
                widgets[0].delete_btn.hide()
            else:
                widgets[1].output_label.setText('Output 1')
                widgets[1].delete_btn.hide()
            return

        # Re-write indexes for widgets which will remain after deletion
        index = 1
        for widget in widgets:
            if isinstance(widget, AnalyticalOutputRowWidget):
                widget.output_label.setText('Output ' + str(index))
                index += 1

    @pyqtSlot()
    def output_weight_check_changed(self):
        outputs_num = self.outputs_layout.count()
        checked = self.uni_weight_chk.isChecked()

        # Show/Hide output weight spinbox widgets based on checkbox state
        for i in range(outputs_num):
            widget = self.outputs_layout.itemAt(i).widget()
            widget.weight_label.setVisible(not checked)
            widget.weight_spinbox.setVisible(not checked)

    @pyqtSlot()
    def reset_settings(self):
        response = QMessageBox.information(self, "Alert", "Are you sure you want to restore default settings?", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No)
        if response == QMessageBox.StandardButton.Yes:
            self.generations.setValue(50)
            self.population_size.setValue(24)
            self.mut_rate.setValue(0)
            self.adaptive_mut_chk.setCheckState(Qt.CheckState.Unchecked)
            self.mut_dist_cmb.setCurrentText("Univariate")
            self.use_crossover_chk.setCheckState(Qt.CheckState.Unchecked)
            self.error_type_cmb.setCurrentText("Mean Squared Error (MSE)")
            self.next_gen_cmb.setCurrentText("Elite")


    @pyqtSlot()
    def adaptive_mutation_check_changed(self):
        self.mut_rate.setEnabled(not self.adaptive_mut_chk.isChecked())

    def set_validation_status_and_icon(self, file, status, object):
        file.validation_status = status
        object.setIcon(self.get_icon(status))

    def get_icon(self, status):
        if status == FileModel.ValidationStatus.IN_PROGRESS:
            return qta.icon('fa5s.dot-circle')
        elif status == FileModel.ValidationStatus.VALID:
            return qta.icon('fa5s.check-circle')
        elif status  == FileModel.ValidationStatus.INVALID:
            return qta.icon('fa5s.times-circle')
        else:
            return qta.icon('fa5s.circle')

    def closeEvent(self, event):
        os._exit(00)


class RightIconItemDelegate(QStyledItemDelegate):
    def paint(self, painter, option, index):
        option.decorationPosition = QStyleOptionViewItem.Position.Right
        super().paint(painter, option, index)
