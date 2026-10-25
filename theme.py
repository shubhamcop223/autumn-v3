"""Autumn light interface: legible even when Windows uses dark mode."""
STYLE='''
QWidget {background:#f7f8fb;color:#263247;font-family:'Segoe UI';font-size:12px;}
QMainWindow {background:#f7f8fb;}
QLabel {background:transparent;color:#28364a;}
QLabel#Brand {font-size:27px;font-weight:750;letter-spacing:1px;color:#253a56;}
QLabel#Title {font-size:22px;font-weight:700;color:#1f2e43;}
QLabel#Section {font-size:14px;font-weight:650;color:#304862;}
QLabel#Muted {color:#65758a;font-size:11px;}
QLabel#Count {font-size:26px;font-weight:750;color:#254461;}
QFrame#Card, QGroupBox {background:#fff;border:1px solid #e1e7ef;border-radius:12px;}
QGroupBox {padding:22px 14px 14px 14px;margin-top:13px;font-size:12px;font-weight:700;color:#35516e;}
QGroupBox::title {subcontrol-origin:margin;subcontrol-position:top left;left:13px;top:4px;padding:1px 4px;background:#fff;}
QLineEdit,QTextEdit,QPlainTextEdit,QSpinBox,QComboBox,QDateEdit,QTextBrowser {background:#fff;color:#213149;border:1px solid #ccd7e4;border-radius:8px;padding:8px;selection-background-color:#dbe8fa;selection-color:#1e324d;}
QLineEdit:focus,QTextEdit:focus,QComboBox:focus,QSpinBox:focus {border:1.5px solid #b27745;}
QLineEdit[readOnly="true"] {background:#f2f5f9;}
QPushButton {background:#315776;color:#fff;border:1px solid #315776;border-radius:8px;padding:9px 13px;font-weight:650;}
QPushButton:hover {background:#254968;}
QPushButton:disabled {background:#e8eef5;color:#99a4b4;border-color:#d8e1ea;}
QPushButton[secondary="true"] {background:#fff;color:#2e506d;border:1px solid #c7d4e0;}
QPushButton[secondary="true"]:hover {background:#edf3f8;}
QPushButton[danger="true"] {background:#fff;color:#9b513e;border:1px solid #dfb9ae;}
QListWidget#Sidebar {background:#223449;border:none;border-radius:0px;outline:none;color:#e9eef5;font-size:13px;}
QListWidget#Sidebar::item {color:#d8e4f0;background:transparent;padding:14px 16px;margin:3px 10px;border-radius:9px;}
QListWidget#Sidebar::item:selected {background:#405870;color:#fff;}
QListWidget#Sidebar::item:hover:!selected {background:#2f455e;}
QTableWidget {background:#fff;color:#28364a;border:1px solid #dfe7ef;border-radius:9px;alternate-background-color:#f8fafc;gridline-color:#edf0f5;selection-background-color:#dae7f3;selection-color:#18324a;}
QHeaderView::section {background:#eaf0f6;color:#3b4e65;border:0px;border-right:1px solid #dbe4ed;padding:10px;font-weight:650;}
QTabWidget::pane {border:none;} QTabBar::tab {background:#edf2f7;color:#42556a;border-radius:7px;padding:10px 16px;margin:2px;}QTabBar::tab:selected{background:#315776;color:#fff;}
QCheckBox {background:transparent;spacing:8px;}
QCheckBox::indicator {width:17px;height:17px;}
QScrollArea {border:0px;background:transparent;}
QSplitter::handle {background:#e3e9ef;width:8px;}
QStatusBar {background:#edf2f7;color:#52657b;}
'''
