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

from glob import glob
from datetime import datetime
from sklearn import preprocessing
from sklearn.preprocessing import StandardScaler

from PyQt6 import uic
from PyQt6.QtGui import QIcon, QAction
from PyQt6.QtCore import pyqtSlot, Qt, QRect, QRegularExpression, QTimer, QSize
from PyQt6.QtWidgets import QMainWindow, QFileDialog, QPushButton, QLineEdit, QListWidget, QListWidgetItem, QTableWidgetItem, QStyledItemDelegate, QStyleOptionViewItem, QLabel, QToolButton, QHeaderView, QHBoxLayout, QVBoxLayout, QComboBox, QDoubleSpinBox, QSizePolicy

from .dialogs import WarningMessage
from .checkable_combo_box import CheckableComboBox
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

        # Variable names and types file changed
        self.var_name_type_fname.textChanged.connect(self.update_var_info_table)

        # Initialise variable information table
        self.var_info_table.setItemDelegate(RightIconItemDelegate())
        self.var_info_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.var_info_table.cellChanged.connect(lambda row_index, col_index: self.var_info_table_cell_changed(row_index, col_index))

        # Initialise list of csv filename(s) fields and buttons
        csv_filename_field_regex = QRegularExpression("[a-z\\_]+_fname")
        csv_filename_list_regex = QRegularExpression("[a-z\\_]+_fnames")
        self._csv_fields = self.findChildren(QLineEdit, csv_filename_field_regex)
        self._csv_list_widgets = self.findChildren(QListWidget, csv_filename_list_regex)

        # Browse buttons clicked (single file)
        for i, field in enumerate(self._csv_fields):
            btn_name = f"browse_{field.objectName()[:-6]}_btn"
            button = self.findChild(QPushButton, btn_name)
            # Note: Lambda captures the variable and not the value, so will use the final value of the loop variable.
            #       Assigning i to index avoids this.
            button.clicked.connect(lambda checked, index=i: self.browse_and_set_path(index))

            # Enable clear button and replace icon
            field.setClearButtonEnabled(True)
            clear_btn = field.findChild(QToolButton)
            clear_btn.defaultAction().setIcon(qta.icon('fa5s.trash'))
            clear_btn.setEnabled(True) # Enable after changing icon
            clear_btn.clicked.connect((lambda checked, index=i: self.clear_actions(index)))

        # Browse buttons clicked (multiple files and single folder)
        for i, widget in enumerate(self._csv_list_widgets):
            widget.setItemDelegate(RightIconItemDelegate())
            name = widget.objectName()[:-7]
            btn1_name = f"browse_{name}_btn"
            btn2_name = f"browse_dir_{name}_btn"
            button1 = self.findChild(QPushButton, btn1_name)
            button2 = self.findChild(QPushButton, btn2_name)
            # Note: Lambda captures the variable and not the value, so will use the final value of the loop variable.
            #       Assigning i to index avoids this.
            button1.clicked.connect(lambda checked, index=i: self.browse_and_set_multiple_paths(index))
            button2.clicked.connect(lambda checked, index=i: self.browse_and_set_multiple_paths(index, is_folder=True))

            # Delete button behaviours
            del_btn_name = f"delete_{name}_btn"
            del_btn = self.findChild(QPushButton, del_btn_name)
            del_btn.clicked.connect(lambda checked, index=i: self.delete_filename_items(index))
            widget.selectionModel().selectionChanged.connect(lambda new_selection, old_selection, index=i, btn=del_btn: self.filename_item_selection_changed(index, btn)) # new = select, old = deselect

        # Analytical outputs tab
        self.add_output_btn.clicked.connect(self.add_output)
        self.uni_weight_chk.stateChanged.connect(self.output_weight_check_changed)
        self.weight_lbl_1.hide()
        self.weight_spinbox_1.hide()
        self.filenames_list_1.hide()

        # Multi load design test
        self.multi_files_btn_1.hide()
        self.multi_folder_btn_1.hide()
        self.multi_delete_btn_1.hide()
        self.output_type_cmb_1.currentIndexChanged.connect(lambda item_index: self.output_type_cmb_index_changed(0, item_index))
        for file_type in [t for t in FileModel.Type][3:]:
            self.output_type_cmb_1.addItem(file_type.label, file_type)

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
        self.groupBox_2.hide()
        # =================================================================================

        # Initialise variables
        self._current_dialog = None
        self.best_df = None
        self._files = []
        # TODO: Create custom widget for analytical outputs
        self._outputs_widgets = {
            'output_labels': [self.output_lbl_1] + [QLabel('Output n') for i in range(11)],
            'type_cmbs': [self.output_type_cmb_1] + [QComboBox() for i in range(11)],
            'weight_labels': [self.weight_lbl_1] + [QLabel('Weight:') for i in range(11)],
            'weight_spinboxes': [self.weight_spinbox_1] + [QDoubleSpinBox() for i in range(11)],
            'filename_fields': [self.filename_field_1] + [QLineEdit() for i in range(11)],
            'buttons': [self.load_output_btn_1] + [QPushButton('Load file') for i in range(11)],
            'filenames_lists': [self.filenames_list_1] + [QListWidget() for i in range(11)],
            'multi_buttons': [self.multi_buttons_layout_1],
        }

        # Design test
        for i in range(11):
            vbox = QVBoxLayout()
            vbox.addWidget(QPushButton('Load file(s)'))
            vbox.addWidget(QPushButton('Load folder'))
            vbox.addWidget(QPushButton('Delete'))
            vbox.itemAt(2).widget().setEnabled(False)
            self._outputs_widgets['multi_buttons'].append(vbox)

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
    
    def update_validation_status(self, object, status, mock_valid=1):
        if status == 1:
            icon = QIcon(qta.icon('fa5s.dot-circle')) # In progress
        elif status == 2 and mock_valid == 1:
            icon = QIcon(qta.icon('fa5s.check-circle'))
        elif status == 2 and mock_valid == 0:
            icon = QIcon(qta.icon('fa5s.times-circle'))
        
        object.setIcon(icon)
        if status == 1:
            QTimer.singleShot(1000, lambda: self.update_validation_status(object, 2, mock_valid))

    def validate_all_recursive(self, jobs):
        if jobs:
            job = jobs.pop(0)
            # TODO: Validation using job[0] and job[1], input type and filename respectively
            QTimer.singleShot(1000, lambda: self.update_validation_status(job[2], 1, len(jobs) % 2))
            QTimer.singleShot(1000, lambda: self.validate_all_recursive(jobs))
        else:
            WarningMessage(self, "There are errors in the uploaded CSVs", informative_text="<informative text>", detailed_text="<detailed text>").exec()

    @pyqtSlot()
    def validate_all(self):
        jobs = []
        type = 1

        for action in self._csv_fields[0].actions():
            jobs.append((type, self._csv_fields[0].text(), action))

        for widget in self._csv_list_widgets:
            type += 1
            for item_index in range(widget.count()):
                item = widget.item(item_index)
                jobs.append((type, item.text(), item))

        for field in self._csv_fields[1:]:
            type += 1
            for action in field.actions():
                jobs.append((type, field.text(), action))
        
        QTimer.singleShot(0, lambda: self.validate_all_recursive(jobs))

    @pyqtSlot()
    def update_var_info_table(self):
        filename = self.var_name_type_fname.text()
        table = self.var_info_table

        # Reset table
        table.setRowCount(0)
        table.setMinimumSize(QSize(0, 0))

        # Remove old FileModel
        for file in self._files[:]:
            if file.type in [FileModel.Type.VAR_INFO, FileModel.Type.UNI_CAT_INT, FileModel.Type.UNI_CONT]:
                self._files.remove(file)

        # End update as user removed the filename
        if not filename:
            return

        # Read the file and update table
        with open(filename, newline='') as file:
            reader = csv.reader(file, delimiter=',')
            if next(reader) == ['Variable_name', 'Type']:
                for i, row in enumerate(reader):
                    # Validation: 
                    if len(row) != 2 or row[1] not in ['Integer', 'Categorical', 'Continuous']:
                        WarningMessage(self, "Invalid row encountered, variable information not loaded.").exec()
                        table.setRowCount(0)
                        return
                    # Insert the validated row
                    table.insertRow(i)
                    table.setItem(i, 0, QTableWidgetItem(row[0]))
                    table.setItem(i, 1, QTableWidgetItem(row[1]))
                    table.setCellWidget(i, 3, QPushButton("Load file"))
                    table.cellWidget(i, 3).clicked.connect(lambda checked, row=i: self.browse_and_set_cell_path(row))
            else: 
                WarningMessage(self, "Invalid header.").exec()
                return
        
        # Set table size
        h = table.horizontalHeader().height() + 2
        for i in range(table.rowCount()):
            h += table.rowHeight(i)
        table.setMinimumSize(QSize(0, h))

        # Append new FileModel
        self._files.append(FileModel(filename, FileModel.Type.VAR_INFO, FileModel.ValidationStatus.PENDING))

    @pyqtSlot()
    def var_info_table_cell_changed(self, row, col):
        if col == 2:
            filename = self.var_info_table.item(row, col).text()
            var_type = self.var_info_table.item(row, 1).text()

            # Append new FileModel
            if var_type in ['Integer', 'Categorical']:
                self._files.append(FileModel(filename, FileModel.Type.UNI_CAT_INT, FileModel.ValidationStatus.PENDING))
            elif var_type == 'Continuous':
                self._files.append(FileModel(filename, FileModel.Type.UNI_CONT, FileModel.ValidationStatus.PENDING))

    @pyqtSlot()
    def browse_and_set_path(self, index):
        filename = QFileDialog.getOpenFileName(self, "Open File", "", "CSV Files (*.csv)")
        if not filename[0]:
            return
        self._csv_fields[index].setText(filename[0])
        icon = QIcon(qta.icon('fa5s.circle'))
        if self._csv_fields[index].actions():
            self._csv_fields[index].actions()[0].setIcon(icon)
        else:
            self._csv_fields[index].addAction(icon, QLineEdit.ActionPosition.TrailingPosition)
        # TODO: add actions to a list?
        # action.triggered.connect()
    
    @pyqtSlot()
    def browse_and_set_cell_path(self, row):
        filename = QFileDialog.getOpenFileName(self, "Open File", "", "CSV Files (*.csv)")
        if not filename[0]:
            return
        
        icon = QIcon(qta.icon('fa5s.circle'))
        self.var_info_table.setItem(row, 2, QTableWidgetItem(icon, filename[0]))

    @pyqtSlot()
    def browse_and_set_multiple_paths(self, index, is_folder=False):
        if is_folder:
            dir = QFileDialog.getExistingDirectory(self, "Select Folder")
            if not dir:
                return
            filenames = glob(os.path.join(dir, '*.csv'))
        else:
            files = QFileDialog.getOpenFileNames(self, "Open File", "", "CSV Files (*.csv)")
            if not files[0]:
                return
            filenames = files[0]
        icon = QIcon(qta.icon('fa5s.circle'))
        for fn in filenames:
            QListWidgetItem(icon, fn, self._csv_list_widgets[index], 0)
    
    @pyqtSlot()
    def clear_actions(self, index):
        field = self._csv_fields[index]
        icon = QIcon(qta.icon('fa5s.circle'))
        if field.actions():
            field.removeAction(field.actions()[0])

    @pyqtSlot()
    def delete_filename_items(self, index):
        selected_rows = []
        for m_index in self._csv_list_widgets[index].selectionModel().selectedIndexes():
            selected_rows.append(m_index.row())

        selected_rows.sort(reverse=True)
        for row in selected_rows:
            self._csv_list_widgets[index].model().removeRow(row) # Returns true and false, can use for confirmation messages

    @pyqtSlot()
    def filename_item_selection_changed(self, index, del_btn):
        if self._csv_list_widgets[index].selectionModel().hasSelection():
            del_btn.setEnabled(True)
        else:
            del_btn.setEnabled(False)

    @pyqtSlot()
    def add_output(self):
        next_index = self.outputs_layout.count()
        # Remove if design test not used
        if next_index == 12:
            return

        hbox = QHBoxLayout()

        hbox.addWidget(self._outputs_widgets['output_labels'][next_index])
        hbox.addWidget(self._outputs_widgets['type_cmbs'][next_index])
        hbox.addWidget(self._outputs_widgets['weight_labels'][next_index])
        hbox.addWidget(self._outputs_widgets['weight_spinboxes'][next_index])
        hbox.addWidget(self._outputs_widgets['filename_fields'][next_index])
        hbox.addWidget(self._outputs_widgets['buttons'][next_index])
        # Design test
        hbox.addWidget(self._outputs_widgets['filenames_lists'][next_index])
        hbox.addLayout(self._outputs_widgets['multi_buttons'][next_index])

        hbox.itemAt(0).widget().setText("Output " + str(next_index + 1))
        hbox.itemAt(1).widget().addItem("Select type")
        hbox.itemAt(1).widget().setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        for file_type in [t for t in FileModel.Type][3:]:
            hbox.itemAt(1).widget().addItem(file_type.label, file_type)
        hbox.itemAt(1).widget().currentIndexChanged.connect(lambda item_index: self.output_type_cmb_index_changed(next_index, item_index))
        hbox.itemAt(3).widget().setMaximum(1)
        hbox.itemAt(3).widget().setSingleStep(0.1)
        if self.uni_weight_chk.isChecked():
            hbox.itemAt(2).widget().hide()
            hbox.itemAt(3).widget().hide()
        # Design test
        hbox.itemAt(6).widget().hide()
        vbox = hbox.itemAt(7).layout()
        for i in range(vbox.count()):
            vbox.itemAt(i).widget().hide()

        self.outputs_layout.addLayout(hbox)

    @pyqtSlot()
    def output_weight_check_changed(self):
        hboxes = self.outputs_layout.findChildren(QHBoxLayout)

        # Show/Hide output weight spinbox widgets based on checkbox state
        if self.uni_weight_chk.isChecked():
            for hbox in hboxes:
                hbox.itemAt(2).widget().hide()
                hbox.itemAt(3).widget().hide()
        else:
            for hbox in hboxes:
                hbox.itemAt(2).widget().show()
                hbox.itemAt(3).widget().show()

    @pyqtSlot()
    def output_type_cmb_index_changed(self, widget_index, item_index):
        # Design test
        hbox = self.outputs_layout.itemAt(widget_index)
        current_data = hbox.itemAt(1).widget().currentData()
        if type(current_data) == FileModel.Type and current_data.is_multi():
            hbox.itemAt(4).widget().hide()
            hbox.itemAt(5).widget().hide()
            hbox.itemAt(6).widget().show()
            vbox = hbox.itemAt(7).layout()
            for i in range(vbox.count()):
                vbox.itemAt(i).widget().show()
        else:
            hbox.itemAt(4).widget().show()
            hbox.itemAt(5).widget().show()
            hbox.itemAt(6).widget().hide()
            vbox = hbox.itemAt(7).layout()
            for i in range(vbox.count()):
                vbox.itemAt(i).widget().hide()

    def closeEvent(self, event):
        os._exit(00)


class RightIconItemDelegate(QStyledItemDelegate):
    def paint(self, painter, option, index):
        option.decorationPosition = QStyleOptionViewItem.Position.Right
        super().paint(painter, option, index)
