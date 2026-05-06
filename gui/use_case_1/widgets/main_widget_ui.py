# SPDX-FileCopyrightText: 2025 - 2026 University of Manchester
#
# SPDX-License-Identifier: apache-2.0

# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'main_widget.ui'
##
## Created by: Qt User Interface Compiler version 6.8.3
##
## WARNING! All changes made in this file will be lost when recompiling UI file!
################################################################################

from PySide6.QtCore import (QCoreApplication, QDate, QDateTime, QLocale,
    QMetaObject, QObject, QPoint, QRect,
    QSize, QTime, QUrl, Qt)
from PySide6.QtGui import (QBrush, QColor, QConicalGradient, QCursor,
    QFont, QFontDatabase, QGradient, QIcon,
    QImage, QKeySequence, QLinearGradient, QPainter,
    QPalette, QPixmap, QRadialGradient, QTransform)
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QCheckBox, QComboBox,
    QDoubleSpinBox, QGridLayout, QGroupBox, QHBoxLayout,
    QHeaderView, QLabel, QLineEdit, QMainWindow,
    QPushButton, QScrollArea, QSizePolicy, QSpacerItem,
    QSpinBox, QStatusBar, QTabWidget, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QWidget)

class Ui_MainWindow(object):
    def setupUi(self, MainWindow):
        if not MainWindow.objectName():
            MainWindow.setObjectName(u"MainWindow")
        MainWindow.resize(751, 491)
        MainWindow.setMinimumSize(QSize(751, 0))
        MainWindow.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
        self.centralwidget = QWidget(MainWindow)
        self.centralwidget.setObjectName(u"centralwidget")
        self.gridLayout = QGridLayout(self.centralwidget)
        self.gridLayout.setSpacing(9)
        self.gridLayout.setObjectName(u"gridLayout")
        self.gridLayout.setContentsMargins(10, 10, 10, 10)
        self.save_btn = QPushButton(self.centralwidget)
        self.save_btn.setObjectName(u"save_btn")
        self.save_btn.setEnabled(False)
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.save_btn.sizePolicy().hasHeightForWidth())
        self.save_btn.setSizePolicy(sizePolicy)
        self.save_btn.setMinimumSize(QSize(91, 31))

        self.gridLayout.addWidget(self.save_btn, 2, 7, 1, 1)

        self.horizontalSpacer_4 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.gridLayout.addItem(self.horizontalSpacer_4, 2, 4, 1, 1)

        self.horizontalSpacer_2 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.gridLayout.addItem(self.horizontalSpacer_2, 2, 2, 1, 1)

        self.horizontalSpacer_3 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.gridLayout.addItem(self.horizontalSpacer_3, 2, 3, 1, 1)

        self.tabWidget = QTabWidget(self.centralwidget)
        self.tabWidget.setObjectName(u"tabWidget")
        self.data_tab = QWidget()
        self.data_tab.setObjectName(u"data_tab")
        self.gridLayout_2 = QGridLayout(self.data_tab)
        self.gridLayout_2.setObjectName(u"gridLayout_2")
        self.gridLayout_2.setHorizontalSpacing(9)
        self.gridLayout_2.setContentsMargins(10, 10, 10, 10)
        self.scrollArea = QScrollArea(self.data_tab)
        self.scrollArea.setObjectName(u"scrollArea")
        self.scrollArea.setWidgetResizable(True)
        self.scrollAreaWidgetContents_2 = QWidget()
        self.scrollAreaWidgetContents_2.setObjectName(u"scrollAreaWidgetContents_2")
        self.scrollAreaWidgetContents_2.setGeometry(QRect(0, 0, 705, 334))
        self.gridLayout_5 = QGridLayout(self.scrollAreaWidgetContents_2)
        self.gridLayout_5.setObjectName(u"gridLayout_5")
        self.var_info_group = QGroupBox(self.scrollAreaWidgetContents_2)
        self.var_info_group.setObjectName(u"var_info_group")
        self.gridLayout_11 = QGridLayout(self.var_info_group)
        self.gridLayout_11.setObjectName(u"gridLayout_11")
        self.var_info_table = QTableWidget(self.var_info_group)
        if (self.var_info_table.columnCount() < 4):
            self.var_info_table.setColumnCount(4)
        __qtablewidgetitem = QTableWidgetItem()
        self.var_info_table.setHorizontalHeaderItem(0, __qtablewidgetitem)
        __qtablewidgetitem1 = QTableWidgetItem()
        self.var_info_table.setHorizontalHeaderItem(1, __qtablewidgetitem1)
        __qtablewidgetitem2 = QTableWidgetItem()
        self.var_info_table.setHorizontalHeaderItem(2, __qtablewidgetitem2)
        __qtablewidgetitem3 = QTableWidgetItem()
        self.var_info_table.setHorizontalHeaderItem(3, __qtablewidgetitem3)
        self.var_info_table.setObjectName(u"var_info_table")
        self.var_info_table.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.var_info_table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.var_info_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.var_info_table.setTextElideMode(Qt.TextElideMode.ElideLeft)
        self.var_info_table.setWordWrap(False)
        self.var_info_table.verticalHeader().setVisible(False)

        self.gridLayout_11.addWidget(self.var_info_table, 0, 0, 1, 1)


        self.gridLayout_5.addWidget(self.var_info_group, 1, 0, 1, 1)

        self.data_info_group = QGroupBox(self.scrollAreaWidgetContents_2)
        self.data_info_group.setObjectName(u"data_info_group")
        self.gridLayout_3 = QGridLayout(self.data_info_group)
        self.gridLayout_3.setObjectName(u"gridLayout_3")
        self.label_3 = QLabel(self.data_info_group)
        self.label_3.setObjectName(u"label_3")

        self.gridLayout_3.addWidget(self.label_3, 1, 0, 1, 1)

        self.load_var_info_btn = QPushButton(self.data_info_group)
        self.load_var_info_btn.setObjectName(u"load_var_info_btn")

        self.gridLayout_3.addWidget(self.load_var_info_btn, 1, 3, 1, 1)

        self.label = QLabel(self.data_info_group)
        self.label.setObjectName(u"label")

        self.gridLayout_3.addWidget(self.label, 0, 0, 1, 2)

        self.var_info_filename_field = QLineEdit(self.data_info_group)
        self.var_info_filename_field.setObjectName(u"var_info_filename_field")
        self.var_info_filename_field.setReadOnly(True)

        self.gridLayout_3.addWidget(self.var_info_filename_field, 1, 2, 1, 1)

        self.num_row = QSpinBox(self.data_info_group)
        self.num_row.setObjectName(u"num_row")
        self.num_row.setMinimum(1)
        self.num_row.setMaximum(2147483647)
        self.num_row.setValue(1000)
        self.num_row.setDisplayIntegerBase(10)

        self.gridLayout_3.addWidget(self.num_row, 0, 2, 1, 2)

        self.survey_weights_chk = QCheckBox(self.data_info_group)
        self.survey_weights_chk.setObjectName(u"survey_weights_chk")

        self.gridLayout_3.addWidget(self.survey_weights_chk, 2, 2, 1, 1)

        self.label_21 = QLabel(self.data_info_group)
        self.label_21.setObjectName(u"label_21")

        self.gridLayout_3.addWidget(self.label_21, 2, 0, 1, 1)


        self.gridLayout_5.addWidget(self.data_info_group, 0, 0, 1, 1)

        self.scrollArea.setWidget(self.scrollAreaWidgetContents_2)

        self.gridLayout_2.addWidget(self.scrollArea, 0, 0, 1, 1)

        self.tabWidget.addTab(self.data_tab, "")
        self.outputs_tab = QWidget()
        self.outputs_tab.setObjectName(u"outputs_tab")
        self.gridLayout_4 = QGridLayout(self.outputs_tab)
        self.gridLayout_4.setObjectName(u"gridLayout_4")
        self.scrollArea_2 = QScrollArea(self.outputs_tab)
        self.scrollArea_2.setObjectName(u"scrollArea_2")
        self.scrollArea_2.setWidgetResizable(True)
        self.scrollAreaWidgetContents = QWidget()
        self.scrollAreaWidgetContents.setObjectName(u"scrollAreaWidgetContents")
        self.scrollAreaWidgetContents.setGeometry(QRect(0, 0, 348, 162))
        self.gridLayout_9 = QGridLayout(self.scrollAreaWidgetContents)
        self.gridLayout_9.setObjectName(u"gridLayout_9")
        self.groupBox = QGroupBox(self.scrollAreaWidgetContents)
        self.groupBox.setObjectName(u"groupBox")
        self.gridLayout_12 = QGridLayout(self.groupBox)
        self.gridLayout_12.setObjectName(u"gridLayout_12")
        self.uni_weight_chk = QCheckBox(self.groupBox)
        self.uni_weight_chk.setObjectName(u"uni_weight_chk")
        self.uni_weight_chk.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.uni_weight_chk.setChecked(True)

        self.gridLayout_12.addWidget(self.uni_weight_chk, 0, 0, 1, 1)

        self.horizontalSpacer_9 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.gridLayout_12.addItem(self.horizontalSpacer_9, 0, 1, 1, 1)


        self.gridLayout_9.addWidget(self.groupBox, 0, 0, 1, 1)

        self.outputs_group = QGroupBox(self.scrollAreaWidgetContents)
        self.outputs_group.setObjectName(u"outputs_group")
        self.gridLayout_10 = QGridLayout(self.outputs_group)
        self.gridLayout_10.setObjectName(u"gridLayout_10")
        self.horizontalSpacer_8 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.gridLayout_10.addItem(self.horizontalSpacer_8, 1, 1, 1, 1)

        self.add_output_btn = QPushButton(self.outputs_group)
        self.add_output_btn.setObjectName(u"add_output_btn")

        self.gridLayout_10.addWidget(self.add_output_btn, 1, 0, 1, 1)

        self.verticalSpacer_13 = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.gridLayout_10.addItem(self.verticalSpacer_13, 2, 0, 1, 1)

        self.outputs_layout = QVBoxLayout()
        self.outputs_layout.setObjectName(u"outputs_layout")

        self.gridLayout_10.addLayout(self.outputs_layout, 0, 0, 1, 2)


        self.gridLayout_9.addWidget(self.outputs_group, 1, 0, 1, 1)

        self.scrollArea_2.setWidget(self.scrollAreaWidgetContents)

        self.gridLayout_4.addWidget(self.scrollArea_2, 0, 0, 1, 1)

        self.tabWidget.addTab(self.outputs_tab, "")
        self.settings_tab = QWidget()
        self.settings_tab.setObjectName(u"settings_tab")
        self.gridLayout_7 = QGridLayout(self.settings_tab)
        self.gridLayout_7.setObjectName(u"gridLayout_7")
        self.scrollArea_3 = QScrollArea(self.settings_tab)
        self.scrollArea_3.setObjectName(u"scrollArea_3")
        self.scrollArea_3.setWidgetResizable(True)
        self.scrollAreaWidgetContents_3 = QWidget()
        self.scrollAreaWidgetContents_3.setObjectName(u"scrollAreaWidgetContents_3")
        self.scrollAreaWidgetContents_3.setGeometry(QRect(0, 0, 416, 483))
        self.gridLayout_8 = QGridLayout(self.scrollAreaWidgetContents_3)
        self.gridLayout_8.setObjectName(u"gridLayout_8")
        self.label_7 = QLabel(self.scrollAreaWidgetContents_3)
        self.label_7.setObjectName(u"label_7")

        self.gridLayout_8.addWidget(self.label_7, 14, 0, 1, 1)

        self.horizontalSpacer_7 = QSpacerItem(40, 20, QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Minimum)

        self.gridLayout_8.addItem(self.horizontalSpacer_7, 22, 3, 1, 2)

        self.mut_multiplier_lbl = QLabel(self.scrollAreaWidgetContents_3)
        self.mut_multiplier_lbl.setObjectName(u"mut_multiplier_lbl")

        self.gridLayout_8.addWidget(self.mut_multiplier_lbl, 4, 0, 1, 1)

        self.cross_rate_lbl = QLabel(self.scrollAreaWidgetContents_3)
        self.cross_rate_lbl.setObjectName(u"cross_rate_lbl")

        self.gridLayout_8.addWidget(self.cross_rate_lbl, 10, 0, 1, 1)

        self.horizontalSpacer_12 = QSpacerItem(40, 1, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.gridLayout_8.addItem(self.horizontalSpacer_12, 19, 2, 1, 1)

        self.label_5 = QLabel(self.scrollAreaWidgetContents_3)
        self.label_5.setObjectName(u"label_5")

        self.gridLayout_8.addWidget(self.label_5, 0, 0, 1, 1)

        self.label_18 = QLabel(self.scrollAreaWidgetContents_3)
        self.label_18.setObjectName(u"label_18")

        self.gridLayout_8.addWidget(self.label_18, 9, 0, 1, 1)

        self.initial_pop_dn = QComboBox(self.scrollAreaWidgetContents_3)
        self.initial_pop_dn.addItem("")
        self.initial_pop_dn.addItem("")
        self.initial_pop_dn.setObjectName(u"initial_pop_dn")

        self.gridLayout_8.addWidget(self.initial_pop_dn, 2, 1, 1, 2)

        self.mut_vars_lbl = QLabel(self.scrollAreaWidgetContents_3)
        self.mut_vars_lbl.setObjectName(u"mut_vars_lbl")

        self.gridLayout_8.addWidget(self.mut_vars_lbl, 8, 0, 1, 1)

        self.label_12 = QLabel(self.scrollAreaWidgetContents_3)
        self.label_12.setObjectName(u"label_12")

        self.gridLayout_8.addWidget(self.label_12, 19, 0, 1, 1)

        self.label_10 = QLabel(self.scrollAreaWidgetContents_3)
        self.label_10.setObjectName(u"label_10")

        self.gridLayout_8.addWidget(self.label_10, 17, 0, 1, 1)

        self.label_6 = QLabel(self.scrollAreaWidgetContents_3)
        self.label_6.setObjectName(u"label_6")

        self.gridLayout_8.addWidget(self.label_6, 3, 0, 1, 1)

        self.horizontalSpacer_11 = QSpacerItem(40, 1, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.gridLayout_8.addItem(self.horizontalSpacer_11, 17, 2, 1, 1)

        self.error_power = QSpinBox(self.scrollAreaWidgetContents_3)
        self.error_power.setObjectName(u"error_power")
        self.error_power.setMinimum(1)
        self.error_power.setMaximum(10)
        self.error_power.setValue(2)

        self.gridLayout_8.addWidget(self.error_power, 12, 1, 1, 2)

        self.generations = QSpinBox(self.scrollAreaWidgetContents_3)
        self.generations.setObjectName(u"generations")
        self.generations.setMinimum(1)
        self.generations.setMaximum(100000)
        self.generations.setValue(500)
        self.generations.setDisplayIntegerBase(10)

        self.gridLayout_8.addWidget(self.generations, 0, 1, 1, 2)

        self.use_crossover_chk = QCheckBox(self.scrollAreaWidgetContents_3)
        self.use_crossover_chk.setObjectName(u"use_crossover_chk")
        sizePolicy1 = QSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        sizePolicy1.setHorizontalStretch(0)
        sizePolicy1.setVerticalStretch(0)
        sizePolicy1.setHeightForWidth(self.use_crossover_chk.sizePolicy().hasHeightForWidth())
        self.use_crossover_chk.setSizePolicy(sizePolicy1)

        self.gridLayout_8.addWidget(self.use_crossover_chk, 9, 1, 1, 1)

        self.label_2 = QLabel(self.scrollAreaWidgetContents_3)
        self.label_2.setObjectName(u"label_2")

        self.gridLayout_8.addWidget(self.label_2, 7, 0, 1, 1)

        self.horizontalSpacer_10 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.gridLayout_8.addItem(self.horizontalSpacer_10, 19, 5, 1, 1)

        self.label_4 = QLabel(self.scrollAreaWidgetContents_3)
        self.label_4.setObjectName(u"label_4")

        self.gridLayout_8.addWidget(self.label_4, 1, 0, 1, 1)

        self.cross_rate = QDoubleSpinBox(self.scrollAreaWidgetContents_3)
        self.cross_rate.setObjectName(u"cross_rate")
        self.cross_rate.setMaximum(1.000000000000000)
        self.cross_rate.setSingleStep(0.100000000000000)
        self.cross_rate.setValue(0.800000000000000)

        self.gridLayout_8.addWidget(self.cross_rate, 10, 1, 1, 2)

        self.diversity_measure_chk = QCheckBox(self.scrollAreaWidgetContents_3)
        self.diversity_measure_chk.setObjectName(u"diversity_measure_chk")

        self.gridLayout_8.addWidget(self.diversity_measure_chk, 17, 1, 1, 1)

        self.verticalSpacer_14 = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.gridLayout_8.addItem(self.verticalSpacer_14, 20, 0, 1, 1)

        self.label_8 = QLabel(self.scrollAreaWidgetContents_3)
        self.label_8.setObjectName(u"label_8")

        self.gridLayout_8.addWidget(self.label_8, 2, 0, 1, 1)

        self.cross_prob = QDoubleSpinBox(self.scrollAreaWidgetContents_3)
        self.cross_prob.setObjectName(u"cross_prob")
        self.cross_prob.setMaximum(1.000000000000000)
        self.cross_prob.setSingleStep(0.100000000000000)
        self.cross_prob.setValue(0.100000000000000)

        self.gridLayout_8.addWidget(self.cross_prob, 11, 1, 1, 2)

        self.mut_rate = QDoubleSpinBox(self.scrollAreaWidgetContents_3)
        self.mut_rate.setObjectName(u"mut_rate")
        self.mut_rate.setDecimals(6)
        self.mut_rate.setMaximum(1.000000000000000)
        self.mut_rate.setSingleStep(0.100000000000000)
        self.mut_rate.setValue(0.005000000000000)

        self.gridLayout_8.addWidget(self.mut_rate, 5, 1, 1, 2)

        self.mut_dist_cmb = QComboBox(self.scrollAreaWidgetContents_3)
        self.mut_dist_cmb.addItem("")
        self.mut_dist_cmb.addItem("")
        self.mut_dist_cmb.setObjectName(u"mut_dist_cmb")

        self.gridLayout_8.addWidget(self.mut_dist_cmb, 6, 1, 1, 2)

        self.reset_settings_btn = QPushButton(self.scrollAreaWidgetContents_3)
        self.reset_settings_btn.setObjectName(u"reset_settings_btn")

        self.gridLayout_8.addWidget(self.reset_settings_btn, 22, 5, 1, 1)

        self.next_gen_cmb = QComboBox(self.scrollAreaWidgetContents_3)
        self.next_gen_cmb.addItem("")
        self.next_gen_cmb.addItem("")
        self.next_gen_cmb.setObjectName(u"next_gen_cmb")

        self.gridLayout_8.addWidget(self.next_gen_cmb, 13, 1, 1, 2)

        self.mut_rate_lbl = QLabel(self.scrollAreaWidgetContents_3)
        self.mut_rate_lbl.setObjectName(u"mut_rate_lbl")

        self.gridLayout_8.addWidget(self.mut_rate_lbl, 5, 0, 1, 1)

        self.mut_all_chk = QCheckBox(self.scrollAreaWidgetContents_3)
        self.mut_all_chk.setObjectName(u"mut_all_chk")
        self.mut_all_chk.setChecked(True)

        self.gridLayout_8.addWidget(self.mut_all_chk, 7, 1, 1, 1)

        self.label_17 = QLabel(self.scrollAreaWidgetContents_3)
        self.label_17.setObjectName(u"label_17")

        self.gridLayout_8.addWidget(self.label_17, 6, 0, 1, 1)

        self.save_results_chk = QCheckBox(self.scrollAreaWidgetContents_3)
        self.save_results_chk.setObjectName(u"save_results_chk")

        self.gridLayout_8.addWidget(self.save_results_chk, 19, 1, 1, 1)

        self.cross_prob_lbl = QLabel(self.scrollAreaWidgetContents_3)
        self.cross_prob_lbl.setObjectName(u"cross_prob_lbl")

        self.gridLayout_8.addWidget(self.cross_prob_lbl, 11, 0, 1, 1)

        self.adaptive_mut_chk = QCheckBox(self.scrollAreaWidgetContents_3)
        self.adaptive_mut_chk.setObjectName(u"adaptive_mut_chk")
        self.adaptive_mut_chk.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.adaptive_mut_chk.setChecked(True)

        self.gridLayout_8.addWidget(self.adaptive_mut_chk, 3, 1, 1, 1)

        self.label_20 = QLabel(self.scrollAreaWidgetContents_3)
        self.label_20.setObjectName(u"label_20")

        self.gridLayout_8.addWidget(self.label_20, 13, 0, 1, 1)

        self.label_11 = QLabel(self.scrollAreaWidgetContents_3)
        self.label_11.setObjectName(u"label_11")

        self.gridLayout_8.addWidget(self.label_11, 12, 0, 1, 1)

        self.horizontalSpacer_6 = QSpacerItem(40, 1, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.gridLayout_8.addItem(self.horizontalSpacer_6, 9, 2, 1, 1)

        self.random_seed = QSpinBox(self.scrollAreaWidgetContents_3)
        self.random_seed.setObjectName(u"random_seed")
        self.random_seed.setMaximum(1000)
        self.random_seed.setValue(123)

        self.gridLayout_8.addWidget(self.random_seed, 14, 1, 1, 2)

        self.mut_multiplier = QDoubleSpinBox(self.scrollAreaWidgetContents_3)
        self.mut_multiplier.setObjectName(u"mut_multiplier")
        self.mut_multiplier.setDecimals(3)
        self.mut_multiplier.setMaximum(1.000000000000000)
        self.mut_multiplier.setSingleStep(0.100000000000000)
        self.mut_multiplier.setValue(0.010000000000000)

        self.gridLayout_8.addWidget(self.mut_multiplier, 4, 1, 1, 2)

        self.scrollArea_3.setWidget(self.scrollAreaWidgetContents_3)

        self.gridLayout_7.addWidget(self.scrollArea_3, 6, 0, 1, 3)

        self.tabWidget.addTab(self.settings_tab, "")

        self.gridLayout.addWidget(self.tabWidget, 1, 0, 1, 8)

        self.validate_all_btn = QPushButton(self.centralwidget)
        self.validate_all_btn.setObjectName(u"validate_all_btn")
        sizePolicy.setHeightForWidth(self.validate_all_btn.sizePolicy().hasHeightForWidth())
        self.validate_all_btn.setSizePolicy(sizePolicy)
        self.validate_all_btn.setMinimumSize(QSize(91, 31))

        self.gridLayout.addWidget(self.validate_all_btn, 2, 0, 1, 1)

        self.horizontalSpacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.gridLayout.addItem(self.horizontalSpacer, 2, 1, 1, 1)

        self.horizontalSpacer_5 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.gridLayout.addItem(self.horizontalSpacer_5, 2, 5, 1, 1)

        self.run_btn = QPushButton(self.centralwidget)
        self.run_btn.setObjectName(u"run_btn")
        self.run_btn.setEnabled(False)
        sizePolicy.setHeightForWidth(self.run_btn.sizePolicy().hasHeightForWidth())
        self.run_btn.setSizePolicy(sizePolicy)
        self.run_btn.setMinimumSize(QSize(91, 31))

        self.gridLayout.addWidget(self.run_btn, 2, 6, 1, 1)

        self.logo_layout = QHBoxLayout()
        self.logo_layout.setObjectName(u"logo_layout")
        self.uom_logo_lbl = QLabel(self.centralwidget)
        self.uom_logo_lbl.setObjectName(u"uom_logo_lbl")
        sizePolicy2 = QSizePolicy(QSizePolicy.Policy.MinimumExpanding, QSizePolicy.Policy.MinimumExpanding)
        sizePolicy2.setHorizontalStretch(0)
        sizePolicy2.setVerticalStretch(0)
        sizePolicy2.setHeightForWidth(self.uom_logo_lbl.sizePolicy().hasHeightForWidth())
        self.uom_logo_lbl.setSizePolicy(sizePolicy2)
        self.uom_logo_lbl.setMinimumSize(QSize(1, 1))

        self.logo_layout.addWidget(self.uom_logo_lbl)

        self.ukri_logo_lbl = QLabel(self.centralwidget)
        self.ukri_logo_lbl.setObjectName(u"ukri_logo_lbl")
        sizePolicy2.setHeightForWidth(self.ukri_logo_lbl.sizePolicy().hasHeightForWidth())
        self.ukri_logo_lbl.setSizePolicy(sizePolicy2)
        self.ukri_logo_lbl.setMinimumSize(QSize(1, 1))
        self.ukri_logo_lbl.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignTrailing|Qt.AlignmentFlag.AlignVCenter)

        self.logo_layout.addWidget(self.ukri_logo_lbl)


        self.gridLayout.addLayout(self.logo_layout, 0, 0, 1, 8)

        self.gridLayout.setRowStretch(1, 8)
        MainWindow.setCentralWidget(self.centralwidget)
        self.status_bar = QStatusBar(MainWindow)
        self.status_bar.setObjectName(u"status_bar")
        font = QFont()
        font.setPointSize(10)
        self.status_bar.setFont(font)
        MainWindow.setStatusBar(self.status_bar)

        self.retranslateUi(MainWindow)

        self.tabWidget.setCurrentIndex(0)


        QMetaObject.connectSlotsByName(MainWindow)
    # setupUi

    def retranslateUi(self, MainWindow):
        MainWindow.setWindowTitle(QCoreApplication.translate("MainWindow", u"MainWindow", None))
        self.save_btn.setText(QCoreApplication.translate("MainWindow", u"Save Output", None))
        self.var_info_group.setTitle(QCoreApplication.translate("MainWindow", u"Variable information", None))
        ___qtablewidgetitem = self.var_info_table.horizontalHeaderItem(0)
        ___qtablewidgetitem.setText(QCoreApplication.translate("MainWindow", u"Variable name", None));
        ___qtablewidgetitem1 = self.var_info_table.horizontalHeaderItem(1)
        ___qtablewidgetitem1.setText(QCoreApplication.translate("MainWindow", u"Variable type", None));
        ___qtablewidgetitem2 = self.var_info_table.horizontalHeaderItem(2)
        ___qtablewidgetitem2.setText(QCoreApplication.translate("MainWindow", u"File path", None));
        ___qtablewidgetitem3 = self.var_info_table.horizontalHeaderItem(3)
        ___qtablewidgetitem3.setText(QCoreApplication.translate("MainWindow", u"Action", None));
        self.data_info_group.setTitle(QCoreApplication.translate("MainWindow", u"Please provide information about the data:", None))
        self.label_3.setText(QCoreApplication.translate("MainWindow", u"Variable names and types file:", None))
        self.load_var_info_btn.setText(QCoreApplication.translate("MainWindow", u"Load file", None))
        self.label.setText(QCoreApplication.translate("MainWindow", u"Number of rows", None))
        self.survey_weights_chk.setText("")
        self.label_21.setText(QCoreApplication.translate("MainWindow", u"Are survey weights required?", None))
        self.tabWidget.setTabText(self.tabWidget.indexOf(self.data_tab), QCoreApplication.translate("MainWindow", u"Data", None))
        self.groupBox.setTitle(QCoreApplication.translate("MainWindow", u"Output weights", None))
        self.uni_weight_chk.setText(QCoreApplication.translate("MainWindow", u"Weight each output equally? (Recommended)", None))
        self.outputs_group.setTitle(QCoreApplication.translate("MainWindow", u"Add one or more analytical outputs:", None))
        self.add_output_btn.setText(QCoreApplication.translate("MainWindow", u"+ Add new output", None))
        self.tabWidget.setTabText(self.tabWidget.indexOf(self.outputs_tab), QCoreApplication.translate("MainWindow", u"Analytical Outputs", None))
        self.label_7.setText(QCoreApplication.translate("MainWindow", u"Random seed", None))
        self.mut_multiplier_lbl.setText(QCoreApplication.translate("MainWindow", u"Mutation multiplier", None))
        self.cross_rate_lbl.setText(QCoreApplication.translate("MainWindow", u"Crossover rate", None))
        self.label_5.setText(QCoreApplication.translate("MainWindow", u"Number of generations", None))
        self.label_18.setText(QCoreApplication.translate("MainWindow", u"Use crossover", None))
        self.initial_pop_dn.setItemText(0, QCoreApplication.translate("MainWindow", u"Uniform", None))
        self.initial_pop_dn.setItemText(1, QCoreApplication.translate("MainWindow", u"Univariate", None))

        self.mut_vars_lbl.setText(QCoreApplication.translate("MainWindow", u"Variables to mutate", None))
        self.label_12.setText(QCoreApplication.translate("MainWindow", u"Save scores to file", None))
        self.label_10.setText(QCoreApplication.translate("MainWindow", u"Diversity measure", None))
        self.label_6.setText(QCoreApplication.translate("MainWindow", u"Adaptive mutation", None))
        self.use_crossover_chk.setText("")
        self.label_2.setText(QCoreApplication.translate("MainWindow", u"Mutate all variables", None))
        self.label_4.setText(QCoreApplication.translate("MainWindow", u"Population size", None))
        self.diversity_measure_chk.setText("")
        self.label_8.setText(QCoreApplication.translate("MainWindow", u"Initial population distribution", None))
        self.mut_dist_cmb.setItemText(0, QCoreApplication.translate("MainWindow", u"Univariate", None))
        self.mut_dist_cmb.setItemText(1, QCoreApplication.translate("MainWindow", u"Uniform", None))

        self.reset_settings_btn.setText(QCoreApplication.translate("MainWindow", u"Reset to defaults", None))
        self.next_gen_cmb.setItemText(0, QCoreApplication.translate("MainWindow", u"Elite", None))
        self.next_gen_cmb.setItemText(1, QCoreApplication.translate("MainWindow", u"Children", None))

        self.mut_rate_lbl.setText(QCoreApplication.translate("MainWindow", u"Mutation rate", None))
        self.mut_all_chk.setText("")
        self.label_17.setText(QCoreApplication.translate("MainWindow", u"Mutation distribution", None))
        self.save_results_chk.setText("")
        self.cross_prob_lbl.setText(QCoreApplication.translate("MainWindow", u"Crossover probability", None))
        self.adaptive_mut_chk.setText("")
        self.label_20.setText(QCoreApplication.translate("MainWindow", u"Next generation", None))
        self.label_11.setText(QCoreApplication.translate("MainWindow", u"Error power", None))
        self.tabWidget.setTabText(self.tabWidget.indexOf(self.settings_tab), QCoreApplication.translate("MainWindow", u"Advanced Settings", None))
        self.validate_all_btn.setText(QCoreApplication.translate("MainWindow", u"Validate All", None))
        self.run_btn.setText(QCoreApplication.translate("MainWindow", u"Run", None))
        self.uom_logo_lbl.setText("")
        self.ukri_logo_lbl.setText("")
    # retranslateUi

