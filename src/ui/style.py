"""Qt stylesheet (QSS) for a modern dark theme."""

DARK_QSS = """
* {
    font-family: "Segoe UI", "Inter", sans-serif;
    font-size: 14px;
    color: #e6e8ee;
}
QWidget#Root {
    background: #15171e;
}
QLabel#Title {
    font-size: 22px;
    font-weight: 700;
    color: #ffffff;
}
QLabel#Subtitle {
    color: #9aa0ad;
    font-size: 13px;
}
QLabel#SectionLabel {
    color: #9aa0ad;
    font-size: 12px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 1px;
}

/* Clip list / drop zone */
QListWidget {
    background: #1c1f29;
    border: 2px dashed #2e323f;
    border-radius: 12px;
    padding: 8px;
}
QListWidget:focus { border-color: #4c8bf5; }
QListWidget::item {
    background: #232735;
    border-radius: 8px;
    padding: 10px 12px;
    margin: 4px 2px;
    color: #e6e8ee;
}
QListWidget::item:selected {
    background: #2f3a55;
    border: 1px solid #4c8bf5;
}

/* Buttons */
QPushButton {
    background: #2a2e3b;
    border: 1px solid #353a49;
    border-radius: 8px;
    padding: 8px 14px;
    color: #e6e8ee;
}
QPushButton:hover { background: #333848; }
QPushButton:pressed { background: #272b37; }
QPushButton:disabled { color: #5b6072; background: #20232d; border-color: #272b37; }

QPushButton#Primary {
    background: #4c8bf5;
    border: none;
    color: #ffffff;
    font-weight: 700;
    font-size: 15px;
    padding: 12px 20px;
    border-radius: 10px;
}
QPushButton#Primary:hover { background: #5d97f6; }
QPushButton#Primary:pressed { background: #3f7ce0; }
QPushButton#Primary:disabled { background: #2c3550; color: #7e8499; }

/* Inputs */
QLineEdit, QComboBox {
    background: #1c1f29;
    border: 1px solid #2e323f;
    border-radius: 8px;
    padding: 8px 10px;
    selection-background-color: #4c8bf5;
}
QLineEdit:focus, QComboBox:focus { border-color: #4c8bf5; }
QComboBox::drop-down { border: none; width: 24px; }
QComboBox QAbstractItemView {
    background: #1c1f29;
    border: 1px solid #2e323f;
    selection-background-color: #2f3a55;
}

QCheckBox { color: #c7ccd6; spacing: 8px; }

/* Progress */
QProgressBar {
    background: #1c1f29;
    border: 1px solid #2e323f;
    border-radius: 8px;
    height: 22px;
    text-align: center;
    color: #e6e8ee;
}
QProgressBar::chunk {
    background: #4c8bf5;
    border-radius: 7px;
}

QLabel#Status { color: #9aa0ad; font-size: 12px; }
"""
