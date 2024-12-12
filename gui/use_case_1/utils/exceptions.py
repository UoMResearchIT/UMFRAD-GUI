# SPDX-FileCopyrightText: 2024 University of Manchester
#
# SPDX-License-Identifier: apache-2.0


class ValidationError(Exception):
    def __init__(self, message):
        super().__init__(message)

        if isinstance(message, dict):
            self.error_dict = message
            # for field, messages in message.items():
                # messages = ValidationError(messages)
                # self.error_dict[field] = messages.error_list

    @property
    def message_dict(self):
        return dict(self)
    
    @property
    def messages(self):
        all_messages = []
        for messages in dict(self).values():
            all_messages += messages
        return all_messages

    def __str__(self):
        return repr(dict(self))
    
    def __repr__(self):
        return "ValidationError(%s)" % self

