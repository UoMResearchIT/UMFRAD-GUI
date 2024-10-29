# SPDX-FileCopyrightText: 2024 University of Manchester
#
# SPDX-License-Identifier: apache-2.0

import sys

from joblib import parallel_backend

from PyQt6.QtWidgets import QApplication
from gui.use_case_1.widgets.main_widget import MainWidget
# from gui.use_case_2.widgets.main_widget import MainWidget

def main():
    # Instantiate the Qt application
    app = QApplication(sys.argv)
    main_widget = MainWidget()
    main_widget.show()
    sys.exit(app.exec())

if __name__ == '__main__':
    if getattr(sys, 'frozen', False):
        parallel_backend("threading")
    main()