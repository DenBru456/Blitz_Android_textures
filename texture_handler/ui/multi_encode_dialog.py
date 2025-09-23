from typing import Dict
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QGridLayout, QLabel, QComboBox, QDialogButtonBox
)

class MultiEncodeDialog(QDialog):
    def __init__(self, current_formats: Dict[str, str], parent=None):
        super().__init__(parent)
        self.setWindowTitle("Multi-Encode Block Size Configuration")
        self.setMinimumWidth(350)
        layout = QVBoxLayout(self)
        grid = QGridLayout()
        grid.setSpacing(10)
        
        self.astc_formats = ["4x4", "5x4", "5x5", "6x5", "6x6", "8x5", "8x6", "10x5", "10x6", "8x8", "10x8", "10x10", "12x10", "12x12"]
        self.combos: Dict[str, QComboBox] = {}
        self.tex_types = {
            'data': 'Data (PBR)',
            'camo': 'Camo',
            'data_old': 'Data (old)',
            'linear': 'Color (Linear)',
            'srgb': 'Color (sRGB)'
        }

        for i, (key, label_text) in enumerate(self.tex_types.items()):
            label = QLabel(f"{label_text}:")
            combo = QComboBox()
            combo.addItems(self.astc_formats)
            combo.setCurrentText(current_formats.get(key, "8x8"))
            grid.addWidget(label, i, 0)
            grid.addWidget(combo, i, 1)
            self.combos[key] = combo
            
        layout.addLayout(grid)
        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)

    def get_values(self) -> Dict[str, str]:
        return {key: combo.currentText() for key, combo in self.combos.items()}