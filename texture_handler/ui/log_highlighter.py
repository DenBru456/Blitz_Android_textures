from PyQt5.QtGui import QSyntaxHighlighter, QTextCharFormat, QColor, QFont
from PyQt5.QtCore import QRegularExpression, Qt

class LogHighlighter(QSyntaxHighlighter):
    """
    A syntax highlighter for the log display QTextEdit.
    Colors log lines based on tags like [ERROR], [INFO], etc.
    """
    def __init__(self, parent):
        super().__init__(parent)
        self.rules = []

        # Rule for ERROR
        error_format = QTextCharFormat()
        error_format.setForeground(QColor("red"))
        error_format.setFontWeight(QFont.Bold)
        self.rules.append((QRegularExpression("^\d{2}:\d{2}:\d{2} \| \[ERROR\].*"), error_format))

        # Rule for WARNING
        warning_format = QTextCharFormat()
        warning_format.setForeground(QColor("yellow"))
        self.rules.append((QRegularExpression("^\d{2}:\d{2}:\d{2} \| \[WARNING\].*"), warning_format))
        
        # Rule for SUCCESS/POSITIVE actions
        success_format = QTextCharFormat()
        success_format.setForeground(QColor("#27ae60")) # Green from progress bar
        self.rules.append((QRegularExpression("^\d{2}:\d{2}:\d{2} \| \[(COPY|CLEANUP)\].*"), success_format))
        self.rules.append((QRegularExpression(".*(All tasks completed|Log file saved to).*"), success_format))

        # Rule for COMMAND execution
        command_format = QTextCharFormat()
        command_format.setForeground(QColor("#ff79c6")) # Magenta
        self.rules.append((QRegularExpression("^\d{2}:\d{2}:\d{2} \| Executing:.*"), command_format))

        # Rule for INFO
        info_format = QTextCharFormat()
        info_format.setForeground(Qt.cyan)
        self.rules.append((QRegularExpression("^\d{2}:\d{2}:\d{2} \| \[(INFO|LIB)\].*"), info_format))
        self.rules.append((QRegularExpression("^\d{2}:\d{2}:\d{2} \| ---.*"), info_format))

        # Rule for STDOUT/STDERR to de-emphasize
        output_format = QTextCharFormat()
        output_format.setForeground(Qt.gray)
        self.rules.append((QRegularExpression("^\d{2}:\d{2}:\d{2} \| \[(STDOUT|STDERR)\].*"), output_format))
        
    def highlightBlock(self, text):
        """
        Called by Qt to apply highlighting to a block of text (a line).
        """
        for pattern, fmt in self.rules:
            match_iterator = pattern.globalMatch(text)
            if match_iterator.hasNext():
                # Apply the format to the entire line if the pattern matches
                self.setFormat(0, len(text), fmt)
                # Since a line can only be one color, we stop after the first match
                return