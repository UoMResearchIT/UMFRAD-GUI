# SPDX-FileCopyrightText: 2024 - 2026 University of Manchester
#
# SPDX-License-Identifier: apache-2.0

class FileValidationError(Exception):
    def __init__(self, message):
        if isinstance(message, dict):
            self.error_dict = message
            field_msg_list = []
            for field, msg in message.items():
                if isinstance(msg, list):
                    field_msg_list.append("\n- ".join([f"{field}: "] + msg))
                else: 
                    field_msg_list.append(f"{field}: {msg}")
            self.message = "\n".join(field_msg_list)
        elif isinstance(message, list):
            self.error_list = message
            self.message = "\n".join(message)
        else:
            self.message = message

        super().__init__(message)

    @property
    def message_dict(self):
        if hasattr(self, "error_dict"):
            return self.error_dict

    @property
    def messages(self):
        if hasattr(self, "error_dict"):
            return sum(self.error_dict.values(), [])
        elif hasattr(self, "error_list"):
            return self.error_list
        return [self.message]

    def __str__(self):
        return self.message
