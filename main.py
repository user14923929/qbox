#!/usr/bin/env python3
"""
QBox — QEMU Virtual Machine Manager
Entry point
"""

import sys
import os

# Добавляем корень проекта в путь
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QIcon
from qbox.main_window import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("QBox")
    app.setApplicationVersion("0.1.0")
    app.setOrganizationName("QBox Project")

    # Тёмная тема через stylesheet
    app.setStyle("Fusion")
    apply_dark_theme(app)

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


def apply_dark_theme(app: QApplication):
    """Применяет тёмную тему ко всему приложению."""
    app.setStyleSheet("""
        QMainWindow, QWidget {
            background-color: #1a1a2e;
            color: #e0e0e0;
            font-family: 'Ubuntu', 'Segoe UI', sans-serif;
            font-size: 13px;
        }

        QListWidget {
            background-color: #16213e;
            border: 1px solid #0f3460;
            border-radius: 8px;
            padding: 4px;
            outline: none;
        }

        QListWidget::item {
            padding: 10px 14px;
            border-radius: 6px;
            margin: 2px 4px;
        }

        QListWidget::item:selected {
            background-color: #0f3460;
            color: #e94560;
        }

        QListWidget::item:hover {
            background-color: #1a3a5c;
        }

        QPushButton {
            background-color: #0f3460;
            color: #e0e0e0;
            border: none;
            border-radius: 6px;
            padding: 8px 18px;
            font-weight: bold;
        }

        QPushButton:hover {
            background-color: #e94560;
            color: #fff;
        }

        QPushButton:pressed {
            background-color: #c73652;
        }

        QPushButton:disabled {
            background-color: #2a2a3e;
            color: #555;
        }

        QLineEdit, QSpinBox, QComboBox {
            background-color: #16213e;
            border: 1px solid #0f3460;
            border-radius: 6px;
            padding: 6px 10px;
            color: #e0e0e0;
        }

        QLineEdit:focus, QSpinBox:focus, QComboBox:focus {
            border: 1px solid #e94560;
        }

        QComboBox::drop-down {
            border: none;
            padding-right: 8px;
        }

        QComboBox QAbstractItemView {
            background-color: #16213e;
            border: 1px solid #0f3460;
            selection-background-color: #0f3460;
        }

        QLabel {
            color: #e0e0e0;
        }

        QGroupBox {
            border: 1px solid #0f3460;
            border-radius: 8px;
            margin-top: 12px;
            padding-top: 8px;
            font-weight: bold;
            color: #e94560;
        }

        QGroupBox::title {
            subcontrol-origin: margin;
            left: 12px;
            padding: 0 4px;
        }

        QScrollBar:vertical {
            background: #16213e;
            width: 8px;
            border-radius: 4px;
        }

        QScrollBar::handle:vertical {
            background: #0f3460;
            border-radius: 4px;
            min-height: 20px;
        }

        QScrollBar::handle:vertical:hover {
            background: #e94560;
        }

        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
            height: 0px;
        }

        QSplitter::handle {
            background-color: #0f3460;
            width: 2px;
        }

        QStatusBar {
            background-color: #0f3460;
            color: #aaa;
            border-top: 1px solid #1a3a5c;
        }

        QMenuBar {
            background-color: #16213e;
            border-bottom: 1px solid #0f3460;
        }

        QMenuBar::item:selected {
            background-color: #0f3460;
        }

        QMenu {
            background-color: #16213e;
            border: 1px solid #0f3460;
            border-radius: 6px;
        }

        QMenu::item:selected {
            background-color: #0f3460;
            color: #e94560;
        }

        QDialog {
            background-color: #1a1a2e;
        }

        QTabWidget::pane {
            border: 1px solid #0f3460;
            border-radius: 6px;
        }

        QTabBar::tab {
            background-color: #16213e;
            color: #aaa;
            padding: 8px 16px;
            border-top-left-radius: 6px;
            border-top-right-radius: 6px;
            margin-right: 2px;
        }

        QTabBar::tab:selected {
            background-color: #0f3460;
            color: #e94560;
        }

        QCheckBox::indicator {
            width: 16px;
            height: 16px;
            border: 1px solid #0f3460;
            border-radius: 3px;
            background-color: #16213e;
        }

        QCheckBox::indicator:checked {
            background-color: #e94560;
            border-color: #e94560;
        }
    """)


if __name__ == "__main__":
    main()
