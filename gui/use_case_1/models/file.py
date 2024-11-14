# SPDX-FileCopyrightText: 2024 University of Manchester
#
# SPDX-License-Identifier: apache-2.0

import enum

from PyQt6.QtCore import QObject


class FileModel(QObject):

    class Type(int, enum.Enum):
        VAR_INFO = (1, 'var_name_type')
        UNI_CAT_INT = (2, 'uni_cat_int')
        UNI_CONT = (3, 'uni_continuous')
        BI_CAT_INT = (4, 'bi_cat_int')
        COND_MEANS = (5, 'cond_means')
        COND_MEDIANS = (6, 'cond_medians')
        BI_COND_MEANS = (7, 'bi_cond_means')
        BI_COND_MEDIANS = (8, 'bi_cond_medians')
        BINARY_LOG_REG = (9, 'binary_log_reg')
        BINARY_LOG_REG_WITH_CAT_PREDICTORS = (10, 'binary_log_reg_with_cat_predictors')
        LINEAR_REG = (11, 'linear_reg')
        LINEAR_REG_WITH_CAT_PREDICTORS = (12, 'linear_reg_with_cat_predictors')
        CORRELATION_MATRIX = (13, 'correlation_matrix')
        PCA = (14, 'pca')
        K_MEANS_CLUSTER_ANALYSIS = (15, 'k_means_cluster_analysis')

        def __new__(cls, value, label):
            obj = int.__new__(cls, value)
            obj._value_ = value
            obj.label = label
            return obj

        @classmethod
        def from_str(cls, label):
            for file_type in cls:
                if file_type.label == label:
                    return type
            raise ValueError(f"{label} is not a valid label of {cls.__qualname__}")

        @classmethod
        def to_str(cls, file_type):
            return file_type.label
        
        def is_multi(self):
            if self > 1 and self <= 8:
                return True
            return False

    class ValidationStatus(enum.Enum):
        PENDING = 1
        IN_PROGRESS = 2
        VALID = 3
        INVALID = 4

    def __init__(self, path, type, status):
        super().__init__()
        self._path = path
        self._type = type
        self._validation_status = status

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
