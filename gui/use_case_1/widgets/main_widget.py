# SPDX-FileCopyrightText: 2024 University of Manchester
#
# SPDX-License-Identifier: apache-2.0

import json
import os
import sys

import numpy as np
import pandas as pd

from datetime import datetime
from sklearn import preprocessing
from sklearn.preprocessing import StandardScaler

from PyQt6 import uic
from PyQt6.QtCore import QModelIndex, pyqtSlot, QAbstractTableModel, Qt, QRect
from PyQt6.QtWidgets import QMainWindow, QFileDialog, QComboBox, QLabel, QTabWidget, QScrollArea, QAbstractScrollArea, QHeaderView, QTableView, QAbstractItemView, QStyledItemDelegate, QAbstractItemDelegate, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout

from .dialogs import ColInfoDialog, LoadConfigDialog, WarningMessage
from .checkable_combo_box import CheckableComboBox

sys.path.append(os.path.abspath('UMFRAD/code'))

import EA_functions as ea
import EA_utility_risk_functions as urfuncs


class MainWidget(QMainWindow):
    def __init__(self):
        super().__init__()
        uic.loadUi('gui/use_case_1/widgets/main_widget.ui', self)

        # Main buttons clicked
        self.run_btn.clicked.connect(self.run_ea)
        self.load_inputs_btn.clicked.connect(self.open_load_dialog)
        self.save_btn.clicked.connect(self.open_save_dialog)

        # Add statistics button clicked
        self.add_stat_btn.clicked.connect(self.add_stat)

        # Initialise and populate column info table view 
        self.col_info_table_view.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

        self.col_info_table_view.setModel(ColInfoTableModel([['', 'Categorical', '', ''],]))
        self.col_info_table_view.doubleClicked.connect(self.edit_col_info)
        self.col_info_add_btn.clicked.connect(self.add_col_info)
        self.col_info_edit_btn.clicked.connect(self.edit_col_info)
        self.col_info_delete_btn.clicked.connect(self.delete_col_info)
        self.col_info_table_view.selectionModel().selectionChanged.connect(self.col_info_selection_changed)
        self.col_info_table_view.model().rowsInserted.connect(self.update_num_col)
        self.col_info_table_view.model().rowsRemoved.connect(self.update_num_col)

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

        # Initialise variables
        self._current_dialog = None
        self.best_df = None

    @property
    def current_dialog(self):
        return self._current_dialog

    @pyqtSlot()
    def run_ea(self):
        # Input validation: number of rows and columns
        if self.num_row.value() is None:
            self.display_warning("Number of rows is required")
            return
        if self.num_col.value() is None:
            self.display_warning("Number of columns is required")
            return

        var_dns = [[], [], [], [], self.num_row.value()]
        col_info_data = self.col_info_table_view.model().getData()

        for i, col_info_row in enumerate(col_info_data):
            # Input validation: check for empty cells
            for cell in col_info_row:
                if not cell:
                    WarningMessage(self, "Please fill in the table", detailed_text="There should not be empty cells in the table. If the row is not required, please delete the row before running the Evolutionary Algorithm.").exec()
                    return

            # String manipulation
            str_values = col_info_row[2].split(',')
            str_proportions = col_info_row[3].split(',')

            # Input validation: check data type of values
            if col_info_row[1] == "Categorical" or col_info_row[1] == "Integer":
                try:
                    values = [int(v) for v in str_values]
                except:
                    WarningMessage(self, f"Values of type '{col_info_row[1]}' must be integers", detailed_text=f"Error in row {str(i)}, variable name '{col_info_row[0]}'").exec()
                    return
            elif col_info_row[1] == "Continuous":
                try:
                    values = [float(v) for v in str_values]
                except:
                    WarningMessage(self, f"Values of type '{col_info_row[1]}' must be float", detailed_text=f"Error in row {str(i)}, variable name '{col_info_row[0]}'").exec()
                    return

            # Input validation: check data type of proportions
            try:
                proportions = [float(p) for p in str_proportions]
            except:
                WarningMessage(self, f"Proportions must be of the type float", detailed_text=f"Error in row {str(i)}, variable name '{col_info_row[0]}'").exec()
                return

            # Input validation: check propotions add to 1
            if np.sum(proportions) != 1:
                WarningMessage(self, "The proportions does not add up to 1", detailed_text=f"Error in row {str(i)}, variable name '{col_info_row[0]}'").exec()
                return

            # Get user inputs
            var_dns[0].append(values)
            var_dns[1].append(proportions)
            var_dns[2].append([1 / len(proportions)] * len(proportions))
            var_dns[3].append(col_info_row[0])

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

        if self.save_results.isChecked():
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
                                        target='CARS', reflevels=ref_levels, le=le, scaler=scaler, errortype='mse',
                                        diversity_meas=False,joblib_num_cores=job_num_cores,
                                        joblib_max_nbytes=job_max_nbytes, verbose=verbose)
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
                                        filename=results_filename, filename_ch=results_filename_ch,output1=outp1,
                                        catvars=catcols, numvars=numcols,target='CARS', reflevels=ref_levels, le=le, scaler=scaler, 
                                        errortype='mse',joblib_num_cores=-2, joblib_max_nbytes='10M', 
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
        df = urfuncs.preprocess_cols(pop[0], catcols, numcols, le, scaler, drop_orig_col=True)
        df = df.drop(ref_levels, axis=1)
        df_coeffs = urfuncs.run_logreg(df, 'CARS')
        pd.concat([outp1, df_coeffs], axis=0)

        print(scores)

        # Check final scores are better than initial scores and smaller range
        # Raise error if condition not met (GUI: in the form of an alert?)
        assert np.max(scores) < 2.5
        assert np.std(scores) < 0.05, np.std(scores)

    @pyqtSlot()
    def open_load_dialog(self):
        # Export vars_dns as json file
        # with open(os.path.join('data', 'config_files', 'var_dns.json'), 'w') as fp:
        #     json.dump(var_dns, fp)

        self._current_dialog = LoadConfigDialog(self)
        if self._current_dialog.exec():
            print("'Ok' clicked")
            print(self._current_dialog.data)
        self._current_dialog = None

        # Import json file
        with open(os.path.join('data', 'config_files', 'var_dns.json'), 'r') as fp:
            var_dns = json.load(fp)

        # Process data to be displayed in col_info table
        # TODO: Use model to save data instead of list
        self.num_row.setValue(var_dns[4])
        self.num_col.setValue(len(var_dns[3]))
        col_info_data = []
        for i, var_name in enumerate(var_dns[3]):
            col_info_row_val = []
            col_info_row_pp = []
            for j in range(len(var_dns[0][i])):
                col_info_row_val.append(str(var_dns[0][i][j]))
                col_info_row_pp.append(str(var_dns[1][i][j]))
                # var_dns[2][i][j] # Probability of uniform distribution
            col_info_data.append([var_name, 'Categorical', ','.join(col_info_row_val), ','.join(col_info_row_pp)])

        # Populate table
        self.col_info_table_view.model().resetModel(col_info_data)

    @pyqtSlot()
    def open_save_dialog(self):
        if self.best_df is not None:
            # Save file dialog
            filename = QFileDialog.getSaveFileName(self, "Save File", "best_dataset.csv", "CSV Files (*.csv)")
            path = filename[0] if filename[0].endswith('.csv') else filename[0] + '.csv'
            self.best_df.to_csv(path, encoding='utf-8', index=False, header=True)
        else:
            WarningMessage(self, "Please generate the output before saving.").exec()

    @pyqtSlot()
    def add_stat(self):
        # TODO: Store stats tabs in a list and check that the tab does not exist before adding. (originally: self.stats_list_contents.findChild(QTableView, name='freq_table_view') is None) 
        if self.stat_option.currentText() == 'Frequency Table (one-way)':
            # Add frequency tab
            # TODO: add a function to add do this for all stats tabs
            self.stats_tab_1 = QWidget()
            self.stats_tab_1.setObjectName("stats_tab_1")

            # self.stats_tab_1_grid = QGridLayout(self.stats_tab_1)
            # self.stats_tab_1_grid.setObjectName("stats_tab_1_grid")
            self.stats_tab_1.setLayout(QGridLayout())

            self.stats_list = QScrollArea(parent=self.stats_tab_1)
            self.stats_list.setWidgetResizable(True)
            self.stats_list.setObjectName("stats_list")
            self.stats_list_contents = QWidget()
            self.stats_list_contents.setObjectName("stats_list_contents")
            self.stats_list.setWidget(self.stats_list_contents)

            # self.stats_tab_1_grid.addWidget(self.stats_list, 0, 0, 1, 1)
            self.stats_tab_1.layout().addWidget(self.stats_list, 0, 0, 1, 1)

            self.stats_tabs.addTab(self.stats_tab_1, "Frequency")
        
            # Set scroll area's layout as vertical
            self.stats_list_contents.setLayout(QVBoxLayout())

            vbox = self.stats_list_contents.layout()

            # # Set label
            # self.freq_table_label = QLabel(parent=self.stats_list_contents)
            # self.freq_table_label.setObjectName('freq_table_label')
            # self.freq_table_label.setText("List of column values and their frequency")
            # vbox.addWidget(self.freq_table_label)

            # # Initialise frequency table view
            # self.freq_table_view = QTableView(parent=self.stats_list_contents)
            # self.freq_table_view.setObjectName('freq_table_view')
            # self.freq_table_view.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
            # vbox.addWidget(self.freq_table_view)

            # # Populate table
            # freq_data = []
            # col_info_data = self.col_info_table_view.model().getData()
            # for col_info_row in col_info_data:
            #     values = col_info_row[2].split(',')
            #     proportions = col_info_row[3].split(',')
            #     for i, value in enumerate(values):
            #         freq_data.append([col_info_row[0], value, proportions[i]])
            # self.freq_table_view.setModel(FreqTableModel(freq_data))

            # Populate table
            self.freq_table_labels = []
            self.freq_table_views = []
            col_info_data = self.col_info_table_view.model().getData()
            for i, col_info_row in enumerate(col_info_data):
                label = QLabel(parent=self.stats_list_contents)
                label.setObjectName('freq_table_label' + str(i))
                label.setText(col_info_row[0] if col_info_row[0] else "<variable name>")
                vbox.addWidget(label)
                self.freq_table_labels.append(label)

                freq_table_view = QTableView(parent=self.stats_list_contents)
                freq_table_view.setObjectName('freq_table_view' + str(i))
                freq_table_view.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
                # freq_table_view.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
                freq_table_view.setSizeAdjustPolicy(QAbstractScrollArea.SizeAdjustPolicy.AdjustToContents)
                vbox.addWidget(freq_table_view)
                self.freq_table_views.append(freq_table_view)

                values = col_info_row[2].split(',')
                proportions = col_info_row[3].split(',')
                freq_data = []
                for j, value in enumerate(values):
                    freq_data.append([value, proportions[j], ''])

                freq_table_view.setModel(FreqTableModel(freq_data, col_info_row[0]))

    @pyqtSlot()
    def add_col_info(self):
        self._current_dialog = ColInfoDialog(self)
        if self._current_dialog.exec():
            self.col_info_table_view.model().insertRows([self._current_dialog.data], -1, 1)
        self._current_dialog = None

    @pyqtSlot()
    def edit_col_info(self):
        for m_index in self.col_info_table_view.selectionModel().selectedIndexes():
            if self.sender() == self.col_info_edit_btn or (self.sender() == self.col_info_table_view and m_index.column() != 0):
                # Populate dialog with selected row's data
                row = []
                table_model = self.col_info_table_view.model()
                for i in range(table_model.columnCount()):
                    row.append(table_model.index(m_index.row(), i).data(0))

                self._current_dialog = ColInfoDialog(self, row)
                if self._current_dialog.exec():
                    for i in range(4):
                        table_model.setData(table_model.index(m_index.row(), i), self._current_dialog.data[i], Qt.ItemDataRole.EditRole)
                self._current_dialog = None
    
    @pyqtSlot()
    def delete_col_info(self):
        selected_rows = []
        for m_index in self.col_info_table_view.selectionModel().selectedIndexes():
            selected_rows.append(m_index.row()) if m_index.row() not in selected_rows else 0
        self.col_info_table_view.model().removeRows(selected_rows)
    
    @pyqtSlot()
    def col_info_selection_changed(self):
        selected_rows = []
        for m_index in self.col_info_table_view.selectionModel().selectedIndexes():
            selected_rows.append(m_index.row()) if m_index.row() not in selected_rows else 0

        if len(selected_rows) > 1:
            self.col_info_edit_btn.setEnabled(False)
            self.col_info_delete_btn.setEnabled(True)
        elif len(selected_rows) == 1:
            self.col_info_edit_btn.setEnabled(True)
            self.col_info_delete_btn.setEnabled(True)
        else:
            self.col_info_edit_btn.setEnabled(False)
            self.col_info_delete_btn.setEnabled(False)

    @pyqtSlot()
    def update_num_col(self):
        self.num_col.setValue(self.col_info_table_view.model().rowCount())

    def closeEvent(self, event):
        os._exit(00)


class FreqTableModel(QAbstractTableModel):
    def __init__(self, data, var_name):
        super().__init__()
        self._data = data
        self._var_name = var_name

    def headerData(self, section, orientation, role):
        if (role == Qt.ItemDataRole.DisplayRole or role == Qt.ItemDataRole.EditRole) and orientation == Qt.Orientation.Horizontal:
            header = [self._var_name if self._var_name else '<variable name>', 'Proportion', 'Missing']
            return header[section]
        else: 
            return super().headerData(section, orientation, role)
    
    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if index.isValid():
            if role == Qt.ItemDataRole.DisplayRole or role == Qt.ItemDataRole.EditRole:
                value = self._data[index.row()][index.column()]
                return str(value)
            
    def setData(self, index, value, role):
        if role == Qt.ItemDataRole.EditRole:
            self._data[index.row()][index.column()] = value
            return True
        return False
    
    def flags(self, index):
        return Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsEditable
    
    def rowCount(self, index):
        return len(self._data)
    
    def columnCount(self, index):
        return 0 if len(self._data) == 0 else len(self._data[0])
    

class ColInfoTableModel(QAbstractTableModel):
    def __init__(self, data):
        super().__init__()
        self._data = data
        self._headers = ['Name', 'Data Type', 'Possible Values', 'Proportions']

    def headerData(self, section, orientation, role):
        if (role == Qt.ItemDataRole.DisplayRole or role == Qt.ItemDataRole.EditRole) and orientation == Qt.Orientation.Horizontal:
            return self._headers[section]
        return super().headerData(section, orientation, role)
    
    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if index.isValid():
            if role == Qt.ItemDataRole.DisplayRole or role == Qt.ItemDataRole.EditRole:
                value = self._data[index.row()][index.column()]
                return value
            
    def setData(self, index, value, role):
        if role == Qt.ItemDataRole.EditRole:
            self._data[index.row()][index.column()] = value
            return True
        return False
    
    def getData(self):
        return self._data
    
    def flags(self, index):
        flg = super().flags(index)
        if index.column() == 0:
             flg |= Qt.ItemFlag.ItemIsEditable
        return flg
    
    def rowCount(self, index=QModelIndex()):
        return 0 if index.isValid() else len(self._data)
    
    def columnCount(self, index=QModelIndex()):
        return 0 if len(self._data) == 0 else len(self._data[0])
    
    def insertRows(self, new_rows, position, rows, parent=QModelIndex()):
        position = (position + self.rowCount()) if position < 0 else position
        start = position
        end = position + rows - 1

        self.beginInsertRows(parent, start, end)
        self._data.extend(new_rows)
        self.endInsertRows()
        return True
        
    def removeRows(self, row_indexes, parent=QModelIndex()):
        row_indexes.sort(reverse=True)
        for row_index in row_indexes:
            self.beginRemoveRows(parent, row_index, row_index)
            del self._data[row_index]
            self.endRemoveRows()
        return True
    
    def resetModel(self, data):
        self.beginResetModel()
        self._data = data
        self.endResetModel()
        return True
