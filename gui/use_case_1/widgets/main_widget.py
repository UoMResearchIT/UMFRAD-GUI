# SPDX-FileCopyrightText: 2024 - 2025 University of Manchester
#
# SPDX-License-Identifier: apache-2.0

import csv
import os
import random
import sys

import numpy as np
import pandas as pd
import qtawesome as qta

from datetime import datetime
from decimal import Decimal, getcontext
from sklearn import preprocessing
from sklearn.preprocessing import StandardScaler
from jsonschema.exceptions import ValidationError

from PySide6.QtCore import Slot, Signal, Qt, QObject, QTimer, QThread, QSize
from PySide6.QtGui import QAction, QPixmap
from PySide6.QtWidgets import QMainWindow, QFileDialog, QPushButton, QLineEdit, QTableWidgetItem, QStyledItemDelegate, QStyleOptionViewItem, QToolButton, QHeaderView, QMessageBox, QLabel

from .main_widget_ui import Ui_MainWindow
from .dialogs import WarningMessage
from .analytical_output_row_widget import AnalyticalOutputRowWidget
from .checkable_combo_box import CheckableComboBox
from .even_spin_box import EvenSpinBox
from ..models.file import FileModel
from ..utils import validators
from ..utils.exceptions import FileValidationError

sys.path.append(os.path.abspath('UMFRAD/code')) # Remove when submodule use relative imports

import UMFRAD.code.EA_data_input as datin
import UMFRAD.code.EA_functions as ea
import UMFRAD.code.EA_utility_risk_functions as urfuncs


class MainWidget(QMainWindow, Ui_MainWindow):
    def __init__(self):
        super().__init__()
        self.setupUi(self)

        # Status bar
        self.status_bar_validation_lbl = QLabel()
        self.statusBar().addPermanentWidget(self.status_bar_validation_lbl, 1)
        self.show_validation_required()

        # Main buttons clicked
        # self.run_btn.clicked.connect(self.run_ea)
        self.run_btn.clicked.connect(self.run_btn_clicked)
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
        self.var_info_filename_field.textChanged.connect(self.show_validation_required)
        self.var_info_filename_field.textChanged.connect(self.Initialise_var_info_file_model)
        self.var_info_filename_field.textChanged.connect(self.update_var_info_table)
        self.var_info_filename_field.textChanged.connect(self.update_mut_vars)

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
        self.use_crossover_chk.stateChanged.connect(self.crossover_check_changed)
        self.mut_all_chk.stateChanged.connect(self.mutate_all_check_changed)

        # Settings widgets 
        self.population_size = EvenSpinBox(min=4, max=100, value=24)
        self.population_size.setObjectName('population_size')
        self.mut_vars = CheckableComboBox()
        self.mut_vars.setObjectName('mut_vars')
        self.mut_vars.lineEdit().setPlaceholderText('None')
        settings_grid = self.settings_tab.layout().itemAt(0).widget().widget().layout()
        settings_grid.addWidget(self.population_size, 1, 1, 1, 2)
        settings_grid.addWidget(self.mut_vars, 8, 1, 1, 2)
        self.mut_rate.hide()
        self.mut_rate_lbl.hide()
        self.mut_vars.hide()
        self.mut_vars_lbl.hide()
        self.cross_rate.hide()
        self.cross_rate_lbl.hide()
        self.cross_prob.hide()
        self.cross_prob_lbl.hide()
        self.random_seed.setValue(random.randint(0, 1000))

        # Initialise variables
        self._current_dialog = None
        self.best_df = None
        self._var_info_file = None
        self._var_dns_files = []
        self._analytical_outputs_files = []

    
    def resizeEvent(self, event):
        # Initialise logos (initialised here as QPixmap could not be scaled in __init__())
        if not event.oldSize().isValid():
            logo_height =  60

            uom_pixmap = QPixmap("gui/use_case_1/resources/images/uom_logo.png")
            uom_pixmap = uom_pixmap.scaledToHeight(logo_height, Qt.TransformationMode.SmoothTransformation)
            self.uom_logo_lbl.setPixmap(uom_pixmap)
            ukri_pixmap = QPixmap("gui/use_case_1/resources/images/esrc_logo.png")
            ukri_pixmap = ukri_pixmap.scaledToHeight(logo_height, Qt.TransformationMode.SmoothTransformation) 
            self.ukri_logo_lbl.setPixmap(ukri_pixmap)

        return super().resizeEvent(event)

    @property
    def current_dialog(self):
        return self._current_dialog

    @Slot()
    def show_validation_required(self):
        self.run_btn.setEnabled(False)
        self.status_bar_validation_lbl.setText("Status: <font color='orangered'><b>Validation required</b></font>")

    @Slot()
    def show_generic_error_message(self):
        WarningMessage(self, f"EA failed, please see user documentation.").exec()

    @Slot()
    def run_btn_clicked(self):
        # Get directory path if the checkbox is ticked
        results_folder = ''
        if self.save_results_chk.isChecked():
            results_folder = QFileDialog.getExistingDirectory(self, "Select Folder")
            if not results_folder:
                WarningMessage(self, "Please select a location to save the results.").exec()
                return

        # Initialise thread and worker
        self.thread = QThread()
        self.worker = EAWorker(self, results_folder)
        self.worker.moveToThread(self.thread)

        # Connect signals
        self.thread.started.connect(self.worker.run)
        self.worker.finished.connect(self.thread.quit)
        self.worker.finished.connect(self.worker.deleteLater)
        self.thread.finished.connect(self.thread.deleteLater)
        self.worker.errorOccurred.connect(self.show_generic_error_message)
        # self.worker.progress.connect(self.report_progress)

        # Start thread
        self.thread.start()

        # Disable main buttons when the EA is running
        self.validate_all_btn.setEnabled(False)
        self.run_btn.setEnabled(False)
        self.save_btn.setEnabled(False)
        self.thread.finished.connect(lambda: self.validate_all_btn.setEnabled(True))
        self.thread.finished.connect(lambda: self.run_btn.setEnabled(True))

    @Slot()
    def run_ea(self, results_folder=''):
        """
        EA wrapper module.
        """
        # Input validation: number of rows and columns
        if self.num_row.value() is None:
            WarningMessage(self, "Number of rows is required.").exec()
            return

        # Initialise variable lists and variable information list of lists
        categorical_vars = []
        integer_vars = []
        continuous_vars = []
        var_dns = [[],[],[],[],[]]
        var_dns_cont = [[], [], [], [], [], [], [], [], [],]
        var_types = {}

        # Populate variable lists
        for row in range(self.var_info_table.rowCount()):
            var_name = self.var_info_table.item(row, 0).text()
            var_type = self.var_info_table.item(row, 1).text()
            if var_type == 'Categorical':
                categorical_vars.append(var_name)
                var_types[var_name] = 'cat'
            elif var_type == 'Integer':
                integer_vars.append(var_name)
                var_types[var_name] = 'int'
            elif var_type == 'Continuous':
                continuous_vars.append(var_name)
                var_types[var_name] = 'cont'

        # Populate variable information lists
        for file in self._var_dns_files:
            if file.type == FileModel.Type.UNI_CAT_INT:
                var_dns = datin.add_cat_int_to_dist(var_dns, file.path)
            elif file.type == FileModel.Type.UNI_CONT:
                var_dns_cont = datin.add_cont_to_dist(var_dns_cont, file.path)
        var_dns.append(self.num_row.value())

        # Analytical outputs
        outputs = []
        for file in self._analytical_outputs_files:
            if file.type == FileModel.Type.UNI_CAT_INT:
                outputs.append(datin.prepare_univ_prop(file.path))
            elif file.type == FileModel.Type.UNI_CONT:
                outputs.append(datin.prepare_univ_cont(file.path))
            elif file.type == FileModel.Type.BI_CAT_INT:
                outputs.append(datin.prepare_biv_crosstab(file.path))
            elif file.type == FileModel.Type.COND_MEANS:
                outputs.append(datin.prepare_univ_means(file.path))
            elif file.type == FileModel.Type.COND_MEDIANS:
                outputs.append(datin.prepare_univ_means(file.path))
            elif file.type == FileModel.Type.BI_COND_MEANS:
                outputs.append(datin.prepare_biv_means_crosstab(file.path))
            elif file.type == FileModel.Type.BI_COND_MEDIANS:
                outputs.append(datin.prepare_biv_means_crosstab(file.path))
            elif file.type == FileModel.Type.BINARY_LOG_REG:
                outputs.append(datin.prepare_reg(file.path, 'logistic'))
            elif file.type == FileModel.Type.BINARY_LOG_REG_WITH_CAT_PREDICTORS:
                outputs.append(datin.prepare_regcat(file.path, 'logistic', categorical_vars))
            elif file.type == FileModel.Type.LINEAR_REG:
                outputs.append(datin.prepare_reg(file.path, 'linear'))
            elif file.type == FileModel.Type.LINEAR_REG_WITH_CAT_PREDICTORS:
                outputs.append(datin.prepare_regcat(file.path, 'linear', categorical_vars))
            elif file.type == FileModel.Type.CORRELATION_MATRIX:
                outputs.append(datin.prepare_correlation(file.path))
            elif file.type == FileModel.Type.PCA:
                outputs.append(datin.prepare_pca(file.path))
            elif file.type == FileModel.Type.K_MEANS_CLUSTER_ANALYSIS:
                 outputs.append(datin.prepare_kmeans(file.path))

        if self.uni_weight_chk.isChecked():
            output_weights = None # Equal weights
        else:
            output_weights = []
            for i in range(self.outputs_layout.count()):
                output_weights.append(self.outputs_layout.itemAt(i).widget().weight_spinbox.value())

        # Parameters (not settable by user)
        job_num_cores = -2
        job_max_nbytes = '10M'
        le = preprocessing.LabelEncoder()
        scaler = StandardScaler()

        # Parameters and settings (from advanced settings tab)
        weights = self.survey_weights_chk.isChecked()
        generations = self.generations.value()
        population_size = self.population_size.value()
        initial_pop_dn = self.initial_pop_dn.currentText().lower()
        adaptive_mut = self.adaptive_mut_chk.isChecked()
        mut_multiplier = self.mut_multiplier.value()
        mut_rate = self.mut_rate.value()
        mut_dist = self.mut_dist_cmb.currentText().lower()
        mut_vars = self.mut_vars.allItems() if self.mut_all_chk.isChecked() else self.mut_vars.currentData()
        crossover = self.use_crossover_chk.isChecked()
        cross_rate = self.cross_rate.value() if crossover else 0
        cross_prob = self.cross_prob.value() if crossover else None
        error_power = self.error_power.value()
        next_gen = 'best' if self.next_gen_cmb.currentText() == 'Elite' else 'children'
        random_sd = self.random_seed.value()
        diversity_meas = self.diversity_measure_chk.isChecked()
        verbose = self.save_results_chk.isChecked()
        results_filename = None
        filename_div_scores = None
        filename_com_scores = None

        # Save results if the checkbox is ticked
        if verbose and results_folder:
            results_filename = os.path.join(results_folder, 'test_mse.csv')
            if diversity_meas:
                filename_div_scores = os.path.join(results_folder, 'test_div.csv')
                filename_com_scores = os.path.join(results_folder, 'test_com.csv')

        # Initialise EA

        # initialise population, store the scores in initial file
        pop, scores, *other_scores = ea.setup_initial_pop(var_dns, population_size, initial_pop_dn=initial_pop_dn, rand_seed=random_sd,
                                                          filename=results_filename, outputs=outputs, error_power=error_power, initial_run=True,
                                                          le=le,scaler=scaler, source_distribution_dec=var_dns_cont, diversity_meas=diversity_meas,
                                                          weights=weights, output_weights=output_weights, joblib_num_cores=job_num_cores, 
                                                          joblib_max_nbytes=job_max_nbytes, verbose=verbose)

        # Diversity measure variable
        if other_scores:
            div_scores = other_scores[0]
        else:
            div_scores = None

        # initialise variables to store the 'best' dataframe across all generations
        best_score = 100            # best score - choose very high to initialise
        best_df = pop[0]            # dataset with best score
        best_gen = 0                # generation with best score

        # Run EA

        for i in range(generations):
            if adaptive_mut and ((i%50==0) & (i!=0)):
                current_fitness = np.mean(scores)
                mut_rate = mut_multiplier * current_fitness
                print(f'mutation rate is {mut_rate} at generation {i}')

            pop, scores, *other_scores = ea.GA_parallel(pop=pop, scores_pop=scores, pop_size=population_size, 
                                                        source_distribution=var_dns, source_distribution_dec=var_dns_cont, var_types=var_types, 
                                                        filename=results_filename, filename_div_scores=filename_div_scores, filename_com_scores=filename_com_scores,
                                                        outputs=outputs, le=le, scaler=scaler, error_power=error_power,
                                                        joblib_num_cores=job_num_cores, joblib_max_nbytes=job_max_nbytes, 
                                                        cross_rate=cross_rate, cross_prob=cross_prob, mut_rate=mut_rate, mut_dist=mut_dist, mutation_vars=mut_vars,
                                                        next_gen=next_gen, weights=weights, output_weights=output_weights, verbose=verbose, diversity_meas=diversity_meas, com_scores=div_scores)
            
            print(f"Gen {i} at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} min {np.min(scores)}, mean {np.mean(scores)}")   
            
            # Store the current "best" dataframe and the generation
            if min(scores) < best_score:
                best_score = min(scores)
                best_df = pop[scores.index(best_score)]
                best_gen = i
            if min(scores) == 0:
                print('Dataset with minimum score found')
                break
                    
        print(f'minimum score score was {best_score} at generation {best_gen}')
        self.best_score = best_score
        self.best_df = best_df
        self.best_gen = best_gen

        self.save_btn.setEnabled(True)

    @Slot()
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

    @Slot()
    def validate_all(self):
        self.status_bar_validation_lbl.setText("Status: <b>Validation in progress...</b>")

        files = []
        var_names = []

        # Move to Data tab for the following validations
        self.tabWidget.setCurrentWidget(self.data_tab)

        if self._var_info_file is None:
            WarningMessage(self, "Variable names and types file is mandatory.").exec()
            self.status_bar_validation_lbl.setText("Status: <font color='red'><b>Validation failed</b></font>")
            return False

        files.append(self._var_info_file)
        self._var_info_file.validation_status = FileModel.ValidationStatus.PENDING

        error_msg_dict = {
            'Variable information': [],
            'Analytical outputs': []
        }

        for row in range(self.var_info_table.rowCount()):
            var_type = self.var_info_table.item(row, 1).text()
            var_name = self.var_info_table.item(row, 0).text()
            var_names.append(var_name)

            if self.var_info_table.item(row, 2) is None:
                error_msg_dict['Variable information'].append(f"{var_type} file for variable '{var_name}' is required")
                continue

            filename = self.var_info_table.item(row, 2).text()

            if filename and var_type in ['Integer', 'Categorical']:
                file_type = FileModel.Type.UNI_CAT_INT
            elif filename and var_type == 'Continuous':
                file_type = FileModel.Type.UNI_CONT
            files.append(FileModel(filename, file_type, var_name=var_name, icon_object=self.var_info_table.item(row, 2)))
        
        # Files loaded in variable information table
        self._var_dns_files = files[1:]

        # Move to Analytical Outputs tab for the remaining validations
        self.tabWidget.setCurrentWidget(self.outputs_tab)

        outputs_num = self.outputs_layout.count()
        output_weights = 0
        getcontext().prec = 5
        for i in range(outputs_num):
            widget = self.outputs_layout.itemAt(i).widget()
            filename = widget.filename_field.text()
            var_type = widget.output_type_cmb.currentData()

            if filename and var_type is not None:
                action = widget.filename_field.actions()[0]
                files.append(FileModel(filename, var_type, icon_object=action))
            else:
                output_type_text = "type " if var_type is None else ''
                output_filename_text = "file " if not filename else ''
                conjunction = "and " if output_filename_text and output_type_text else ''
                error_msg_dict['Analytical outputs'].append(f"Analytical output {i+1}: Output {output_type_text}{conjunction}{output_filename_text}required")

            if not self.uni_weight_chk.isChecked():
                output_weights += Decimal(widget.weight_spinbox.value())

        # Files loaded in analytical outputs tab
        self._analytical_outputs_files = files[len(self._var_dns_files)+1:]

        if len(self._analytical_outputs_files) == 0:
            error_msg_dict['Analytical outputs'].append("There must be one or more analytical outputs")
        if not self.uni_weight_chk.isChecked() and output_weights != 1:
            error_msg_dict['Analytical outputs'].append("The output weights must add up to 1")

        # Construct error message
        error_messages = []
        error_location_text = []

        for field, msg_list in error_msg_dict.items():
            if len(msg_list) > 1:
                error_messages.append("\n- ".join([f"{field}: "] + msg_list))
            elif len(msg_list) == 1:
                error_messages.append(f"{field}: {msg_list[0]}")
        if error_messages:
            error_location_text.append('the tabs')
        
        try:
            validators.validate_csv(self._var_info_file.path)
            self._var_info_file.validation_status = FileModel.ValidationStatus.VALID
        except FileValidationError as e:
            print(f"======= Errors =======\n{e}\n===== End Errors =====")
            self._var_info_file.validation_status = FileModel.ValidationStatus.INVALID
            error_location_text.append('the variable names and types file')
            error_messages.append(e.message)

        try:
            validators.validate_multiple_files(self._var_dns_files)
        except FileValidationError as e:
            print(f"======= Errors =======\n{e}\n===== End Errors =====")
            error_location_text.append('the variable information file(s)')
            error_messages.append(e.message)

        if var_names:
            try:
                validators.validate_multiple_files(self._analytical_outputs_files, True, var_names)
            except FileValidationError as e:
                print(f"======= Errors =======\n{e}\n===== End Errors =====")
                error_location_text.append('the analytical output file(s)')
                error_messages.append(e.message)

        if error_messages:
            if len(error_location_text) == 1:
                location_text = error_location_text[0]
            else:
                location_text = [', '.join(error_location_text[:-1]), error_location_text[-1]]
                location_text = ' and '.join(location_text)
            detailed_text = '\n'.join(error_messages)
            WarningMessage(self, f"There are invalid data in {location_text}. Click 'Show Details...' to view the error messages.", detailed_text=detailed_text).exec()
            self.status_bar_validation_lbl.setText("Status: <font color='red'><b>Validation failed</b></font>")
            return False

        self.run_btn.setEnabled(True)
        self.status_bar_validation_lbl.setText("Status: <font color='green'><b>Validation successful</b></font>")
        return True

    @Slot()
    def clear_actions(self):
        # Remove validation status action icon
        if self.var_info_filename_field.actions():
            self.var_info_filename_field.removeAction(self.var_info_filename_field.actions()[0])

    @Slot()
    def load_var_info_file(self):
        filename = QFileDialog.getOpenFileName(self, "Open File", "", "CSV Files (*.csv)")
        if not filename[0]:
            return
        self.var_info_filename_field.setText(filename[0])

    @Slot()
    def Initialise_var_info_file_model(self):
        filename = self.var_info_filename_field.text()
        if not filename:
            self._var_info_file = None
            return

        # Initialise or reset validation status icon
        status = FileModel.ValidationStatus.IN_PROGRESS
        if self.var_info_filename_field.actions():
            self._var_info_file.path = filename
            self._var_info_file.validation_status = status
        else:
            self._var_info_file = FileModel(filename, FileModel.Type.VAR_INFO, status=status, icon_object=QAction())
            self.var_info_filename_field.addAction(self._var_info_file.icon_object, QLineEdit.ActionPosition.TrailingPosition)
        # action.triggered.connect() # Could be used to implement pop up info

    @Slot()
    def update_var_info_table(self):
        filename = self.var_info_filename_field.text()
        table = self.var_info_table

        # Reset table
        table.setRowCount(0)
        table.setMinimumSize(QSize(0, 0))

        # End update as user removed the filename
        if not filename:
            return

        try:
            validators.validate_csv(filename)
            # Read the file and update table
            with open(filename, newline='') as file:
                reader = csv.reader(file, delimiter=',')
                next(reader) # Skip header
                for i, row in enumerate(reader):
                    table.insertRow(i)
                    table.setItem(i, 0, QTableWidgetItem(row[0]))
                    table.setItem(i, 1, QTableWidgetItem(row[1]))
                    table.setCellWidget(i, 3, QPushButton("Load file"))
                    # Note: Lambda captures the variable and not the value, so will use the final value of the loop variable.
                    #       Assigning i to row avoids this.
                    table.cellWidget(i, 3).clicked.connect(lambda checked, row=i: self.browse_and_set_cell_path(row))
            self._var_info_file.validation_status = FileModel.ValidationStatus.VALID
        except FileValidationError as e:
            print(f"======= Errors =======\n{e}\n===== End Errors =====")
            self._var_info_file.validation_status = FileModel.ValidationStatus.INVALID
            WarningMessage(self, "There are invalid data in the variable names and types file, variable information not loaded. Click 'Show Details...' to view the error messages.", detailed_text=e.message).exec()

        # Set table size
        h = table.horizontalHeader().height() + 2
        for i in range(table.rowCount()):
            h += table.rowHeight(i)
        table.setMinimumSize(QSize(0, h))

    @Slot()
    def update_mut_vars(self):
        vars = []
        for row in range(self.var_info_table.rowCount()):
            vars.append(self.var_info_table.item(row, 0).text())
        self.mut_vars.clear()
        self.mut_vars.addItems(vars)

    @Slot()
    def browse_and_set_cell_path(self, row):
        filename = QFileDialog.getOpenFileName(self, "Open File", "", "CSV Files (*.csv)")
        if not filename[0]:
            return

        icon = FileModel.get_icon(FileModel.ValidationStatus.PENDING)
        self.var_info_table.setItem(row, 2, QTableWidgetItem(icon, filename[0]))
        self.show_validation_required()

    @Slot()
    def add_output(self):
        outputs_num = self.outputs_layout.count()

        # Show delete button of the first output widget
        if outputs_num == 1:
            self.outputs_layout.itemAt(0).widget().delete_btn.show()

        # Get analytical outputs file types
        file_types = [t for t in FileModel.Type][1:]

        # Add new output widget to layout
        output = AnalyticalOutputRowWidget(outputs_num + 1, self.uni_weight_chk.isChecked(), file_types)
        output.filename_field.textChanged.connect(self.show_validation_required)
        output.output_type_cmb.currentTextChanged.connect(self.show_validation_required)
        output.destroyed.connect(self.output_destroyed)
        self.outputs_layout.addWidget(output)

    @Slot()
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

    @Slot()
    def output_weight_check_changed(self):
        outputs_num = self.outputs_layout.count()
        checked = self.uni_weight_chk.isChecked()

        # Show/Hide output weight spinbox widgets based on checkbox state
        for i in range(outputs_num):
            widget = self.outputs_layout.itemAt(i).widget()
            widget.weight_label.setVisible(not checked)
            widget.weight_spinbox.setVisible(not checked)

    @Slot()
    def reset_settings(self):
        # Restore default settings after confirmation from user
        msg = "Restore default settings and generate a new random seed?"
        response = QMessageBox.information(self, "Alert", msg, QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No)
        if response == QMessageBox.StandardButton.Yes:
            self.generations.setValue(500)
            self.population_size.setValue(24)
            self.initial_pop_dn.setCurrentText("Uniform")
            self.adaptive_mut_chk.setCheckState(Qt.CheckState.Checked)
            self.mut_multiplier.setValue(0.01)
            self.mut_rate.setValue(0.005)
            self.mut_dist_cmb.setCurrentText("Univariate")
            self.mut_all_chk.setCheckState(Qt.CheckState.Checked)
            self.mut_vars.uncheck_all()
            self.use_crossover_chk.setCheckState(Qt.CheckState.Unchecked)
            self.cross_rate.setValue(0.8)
            self.cross_prob.setValue(0.1)
            self.error_power.setValue(2)
            self.next_gen_cmb.setCurrentText("Elite")
            self.random_seed.setValue(random.randint(0, 1000))
            self.diversity_measure_chk.setCheckState(Qt.CheckState.Unchecked)
            self.save_results_chk.setCheckState(Qt.CheckState.Unchecked)

    @Slot()
    def adaptive_mutation_check_changed(self):
        # Checked:    Show mutation multiplier
        # Unchecked:  Show mutation rate
        is_adaptive = self.adaptive_mut_chk.isChecked()
        self.mut_multiplier.setVisible(is_adaptive)
        self.mut_multiplier_lbl.setVisible(is_adaptive)
        self.mut_rate.setVisible(not is_adaptive)
        self.mut_rate_lbl.setVisible(not is_adaptive)

    @Slot()
    def crossover_check_changed(self):
        # Show crossover rate and probability when use crossover is checked
        is_visible = self.use_crossover_chk.isChecked()
        self.cross_rate.setVisible(is_visible)
        self.cross_rate_lbl.setVisible(is_visible)
        self.cross_prob.setVisible(is_visible)
        self.cross_prob_lbl.setVisible(is_visible)

    def mutate_all_check_changed(self):
        # Show variables to mutate when use mutate all variables is not checked
        is_visible = not self.mut_all_chk.isChecked()
        self.mut_vars.setVisible(is_visible)
        self.mut_vars_lbl.setVisible(is_visible)

    def closeEvent(self, event):
        os._exit(00)


class RightIconItemDelegate(QStyledItemDelegate):
    def paint(self, painter, option, index):
        option.decorationPosition = QStyleOptionViewItem.Position.Right
        super().paint(painter, option, index)


class EAWorker(QObject):
    finished = Signal()
    errorOccurred = Signal()
    progress = Signal(int)

    def __init__(self, parent, results_folder):
        super().__init__()
        self.parent = parent
        self.results_folder = results_folder

    def run(self):
        try:
            self.parent.run_ea(self.results_folder)
        except Exception as e:
            self.errorOccurred.emit()
            print("======= Error =======")
            print(e)
            print("===== End Error =====")
        self.finished.emit()
