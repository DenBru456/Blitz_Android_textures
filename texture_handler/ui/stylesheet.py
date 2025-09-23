# Central location for the application's stylesheet.
STYLE = """
QWidget { 
    background-color: #2c3e50; 
    color: #ecf0f1; 
    font-size: 10pt; 
} 
QLineEdit, QTextEdit, QComboBox { 
    background-color: #34495e; 
    border: 1px solid #566573; 
    border-radius: 4px; 
    padding: 5px; 
} 

/* Style for the SpinBox (Jobs Stepper) */
QSpinBox {
    background-color: #34495e; 
    border: 1px solid #566573; 
    border-radius: 4px; 
    padding: 5px; 
}
/* When disabled, make it look like a static label */
QSpinBox:disabled {
    background-color: #2c3e50; /* Match window background */
    border: 1px solid #2c3e50;
    color: #95a5a6; /* A slightly dimmer color */
}


/* --- START: FINAL CORRECTED STYLES FOR BUTTONS --- */
/* Base style for regular push buttons like 'Stop' */
QPushButton {
    background-color: #3498db;
    color: white;
    border: none;
    border-radius: 4px;
    padding: 8px 16px;
}
QPushButton:hover {
    background-color: #2980b9;
}
QPushButton:disabled {
    background-color: #566573;
} 

/* Specific, separate style for the Start QToolButton */
QToolButton {
    background-color: #3498db;
    color: white;
    border: none;
    text-align: center;
    
    /* Apply the border-radius to the ENTIRE button */
    border-radius: 4px;

    /* Adjust padding to create space for the menu overlay, centering the text in the main area */
    padding: 8px;
    padding-right: 25px; /* width of menu-button + spacing */
}
QToolButton:hover {
    background-color: #2980b9;
}
QToolButton:disabled {
    background-color: #566573;
}

/* This is the sub-control for the clickable menu area, drawn ON TOP of the main button */
QToolButton::menu-button {
    /* Use a darker shade for the menu area */
    background-color: #2980b9;
    
    /* Round the right corners to match the parent button */
    border-top-right-radius: 4px;
    border-bottom-right-radius: 4px;

    /* Make left corners sharp to create the dividing line */
    border-top-left-radius: 0px;
    border-bottom-left-radius: 0px;
    
    border: none;
    width: 20px; /* Thinner arrow area */
}
QToolButton::menu-button:hover {
    background-color: #2471a3;
}

/* This is the arrow glyph */
QToolButton::menu-indicator {
    image: url('data:image/svg+xml;utf8,<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 16 16"><polyline points="4 6 8 10 12 6" stroke="white" stroke-width="2" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>');
}

/* Use a different SVG when the menu is open (arrow pointing up) */
QToolButton::menu-indicator:open {
    image: url('data:image/svg+xml;utf8,<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 16 16"><polyline points="4 10 8 6 12 10" stroke="white" stroke-width="2" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>');
}
/* --- END: FINAL CORRECTED STYLES --- */

QGroupBox { 
    border: 1px solid #566573; 
    border-radius: 4px; 
    margin-top: 10px; 
    font-weight: bold; 
} 
QGroupBox::title { 
    subcontrol-origin: margin; 
    left: 10px; 
    padding: 0 3px 0 3px; 
} 
QPushButton#settingsButton { 
    background-color: #566573; 
} 
QPushButton#settingsButton:hover { 
    background-color: #7f8c8d; 
}

QPushButton#menuActionButton {
    text-align: center;
    padding-left: 15px;
    padding-right: 15px;
}

QLabel#menuActionLabel {
    padding: 4px 10px 4px 10px;
    border-radius: 3px;
}
QLabel#menuActionLabel:hover {
    background-color: #3498db;
}

QProgressBar { 
    border: 1px solid #566573; 
    border-radius: 4px; 
    text-align: center; 
    color: white; 
} 
QProgressBar::chunk { 
    background-color: #27ae60; 
    border-radius: 3px; 
}
"""