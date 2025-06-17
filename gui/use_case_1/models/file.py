# SPDX-FileCopyrightText: 2024 - 2025 University of Manchester
#
# SPDX-License-Identifier: apache-2.0

import enum
import qtawesome as qta

from PySide6.QtCore import QObject


class FileModel(QObject):

    class Type(int, enum.Enum):
        VAR_INFO = (1, 'var_name_type', 'Variable names and types')
        UNI_CAT_INT = (2, 'univ_tab', 'Table of univariate categorical or integer')
        UNI_CONT = (3, 'cont_var', 'Univariate continuous mean')
        BI_CAT_INT = (4, 'biv_cat', 'Table of bivariate categorical or integer')
        COND_MEANS = (5, 'univ_mean_tab', 'Table of conditional means')
        COND_MEDIANS = (6, 'univ_med_tab', 'Table of conditional medians')
        BI_COND_MEANS = (7, 'biv_mean_tab', 'Table of bivariate conditional means')
        BI_COND_MEDIANS = (8, 'biv_med_tab', 'Table of bivariate conditional medians')
        BINARY_LOG_REG = (9, 'log_reg', 'Binary logistic regression')
        BINARY_LOG_REG_WITH_CAT_PREDICTORS = (10, 'log_reg_with_cat', 'Binary logistic regression with categorical predictors')
        LINEAR_REG = (11, 'lin_reg', 'Linear regression')
        LINEAR_REG_WITH_CAT_PREDICTORS = (12, 'lin_reg_with_cat', 'Linear regression with categorical predictors')
        CORRELATION_MATRIX = (13, 'corr_mat', 'Correlation matrix')
        PCA = (14, 'pca', 'Principlal component analysis')
        K_MEANS_CLUSTER_ANALYSIS = (15, 'k_means', 'K-means cluster analysis')

        def __new__(cls, value, uid, label):
            obj = int.__new__(cls, value)
            obj._value_ = value
            obj.uid = uid
            obj.label = label
            return obj

        @classmethod
        def from_uid(cls, uid):
            for file_type in cls:
                if file_type.uid == uid:
                    return file_type
            raise ValueError(f"{uid} is not a valid UID of {cls.__qualname__}")

    class ValidationStatus(enum.Enum):
        PENDING = 1
        IN_PROGRESS = 2
        VALID = 3
        INVALID = 4

    def __init__(self, path, type, status=None, var_name=None, icon_object=None):
        super().__init__()
        self._path = path
        self._type = type
        self._validation_status = self.ValidationStatus.PENDING if status is None else status
        self._var_name = var_name
        self._icon_object = icon_object

    @property
    def path(self):
        return self._path

    @path.setter
    def path(self, value):
        self._path = value

    @property
    def type(self):
        return self._type

    @type.setter
    def type(self, value):
        self._type = value

    @property
    def validation_status(self):
        return self._validation_status

    @validation_status.setter
    def validation_status(self, status):
        if self._icon_object is not None:
            self._icon_object.setIcon(self.get_icon(status))
        self._validation_status = status

    @property
    def var_name(self):
        return self._var_name

    @var_name.setter
    def var_name(self, name):
        self._var_name = name

    @property
    def icon_object(self):
        return self._icon_object

    @staticmethod
    def get_icon(status):
        if status == FileModel.ValidationStatus.IN_PROGRESS:
            return qta.icon('fa5s.dot-circle')
        elif status == FileModel.ValidationStatus.VALID:
            return qta.icon('fa5s.check-circle')
        elif status  == FileModel.ValidationStatus.INVALID:
            return qta.icon('fa5s.times-circle')
        else:
            return qta.icon('fa5s.circle')
