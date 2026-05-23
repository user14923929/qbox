"""
Диалог создания / редактирования виртуальной машины.
"""

import os
import subprocess

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLineEdit, QSpinBox, QComboBox, QCheckBox,
    QPushButton, QFileDialog, QLabel, QGroupBox,
    QTabWidget, QWidget, QTextEdit, QDialogButtonBox,
    QMessageBox, QProgressDialog
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QFont

from .vm_model import VMConfig


class DiskCreateThread(QThread):
    """Фоновое создание qcow2 диска."""
    finished = pyqtSignal(bool, str)

    def __init__(self, path: str, size_gb: int):
        super().__init__()
        self.path = path
        self.size_gb = size_gb

    def run(self):
        try:
            result = subprocess.run(
                ["qemu-img", "create", "-f", "qcow2", self.path, f"{self.size_gb}G"],
                capture_output=True, text=True
            )
            if result.returncode == 0:
                self.finished.emit(True, self.path)
            else:
                self.finished.emit(False, result.stderr)
        except FileNotFoundError:
            self.finished.emit(False, "qemu-img не найден. Установите QEMU.")
        except Exception as e:
            self.finished.emit(False, str(e))


class VMCreateDialog(QDialog):
    """Диалог создания новой VM."""

    def __init__(self, parent=None, config: VMConfig = None):
        super().__init__(parent)
        self.edit_mode = config is not None
        self.config = config or VMConfig(name="Новая VM")
        self._disk_thread = None

        self.setWindowTitle("Редактировать VM" if self.edit_mode else "Создать VM")
        self.setMinimumWidth(520)
        self.setModal(True)

        self._build_ui()
        self._populate_fields()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        # Заголовок
        title = QLabel("🖥️  " + ("Редактировать VM" if self.edit_mode else "Новая виртуальная машина"))
        title.setFont(QFont("Ubuntu", 14, QFont.Weight.Bold))
        title.setStyleSheet("color: #e94560; margin-bottom: 4px;")
        layout.addWidget(title)

        # Табы
        tabs = QTabWidget()
        tabs.addTab(self._build_general_tab(), "⚙️  Основное")
        tabs.addTab(self._build_storage_tab(), "💾  Диск & ISO")
        tabs.addTab(self._build_display_tab(), "🖥️  Дисплей")
        tabs.addTab(self._build_advanced_tab(), "🔧  Расширенно")
        layout.addWidget(tabs)

        # Кнопки
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("✅  Сохранить")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Отмена")
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _build_general_tab(self) -> QWidget:
        w = QWidget()
        form = QFormLayout(w)
        form.setSpacing(10)
        form.setContentsMargins(12, 12, 12, 12)

        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("Например: Ubuntu 24.04")
        form.addRow("Название:", self.name_edit)

        self.arch_combo = QComboBox()
        self.arch_combo.addItems(["x86_64", "aarch64", "i386"])
        form.addRow("Архитектура:", self.arch_combo)

        self.cpu_combo = QComboBox()
        self.cpu_combo.addItems(["host", "max", "qemu64", "kvm64", "Nehalem", "Broadwell"])
        self.cpu_combo.setEditable(True)
        form.addRow("CPU модель:", self.cpu_combo)

        self.cpu_cores = QSpinBox()
        self.cpu_cores.setRange(1, 64)
        self.cpu_cores.setValue(2)
        form.addRow("Ядра CPU:", self.cpu_cores)

        self.ram_spin = QSpinBox()
        self.ram_spin.setRange(128, 65536)
        self.ram_spin.setSingleStep(512)
        self.ram_spin.setSuffix(" МБ")
        self.ram_spin.setValue(2048)
        form.addRow("RAM:", self.ram_spin)

        self.kvm_check = QCheckBox("Включить KVM (рекомендуется)")
        self.kvm_check.setChecked(True)
        form.addRow("", self.kvm_check)

        return w

    def _build_storage_tab(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        # Диск
        disk_group = QGroupBox("Виртуальный диск")
        disk_layout = QVBoxLayout(disk_group)

        disk_path_layout = QHBoxLayout()
        self.disk_edit = QLineEdit()
        self.disk_edit.setPlaceholderText("/path/to/disk.qcow2")
        disk_path_layout.addWidget(self.disk_edit)
        browse_disk = QPushButton("📁")
        browse_disk.setFixedWidth(36)
        browse_disk.setToolTip("Выбрать существующий диск")
        browse_disk.clicked.connect(self._browse_disk)
        disk_path_layout.addWidget(browse_disk)
        disk_layout.addLayout(disk_path_layout)

        create_disk_layout = QHBoxLayout()
        self.disk_size_spin = QSpinBox()
        self.disk_size_spin.setRange(1, 2000)
        self.disk_size_spin.setValue(20)
        self.disk_size_spin.setSuffix(" ГБ")
        create_disk_layout.addWidget(QLabel("Размер нового диска:"))
        create_disk_layout.addWidget(self.disk_size_spin)
        create_disk_btn = QPushButton("➕ Создать диск")
        create_disk_btn.clicked.connect(self._create_disk)
        create_disk_layout.addWidget(create_disk_btn)
        disk_layout.addLayout(create_disk_layout)
        layout.addWidget(disk_group)

        # ISO
        iso_group = QGroupBox("ISO образ (для установки)")
        iso_layout = QHBoxLayout(iso_group)
        self.iso_edit = QLineEdit()
        self.iso_edit.setPlaceholderText("/path/to/image.iso")
        iso_layout.addWidget(self.iso_edit)
        browse_iso = QPushButton("📁")
        browse_iso.setFixedWidth(36)
        browse_iso.clicked.connect(self._browse_iso)
        iso_layout.addWidget(browse_iso)
        layout.addWidget(iso_group)

        self.boot_iso_check = QCheckBox("Загружаться с ISO (при первой установке)")
        layout.addWidget(self.boot_iso_check)

        layout.addStretch()
        return w

    def _build_display_tab(self) -> QWidget:
        w = QWidget()
        form = QFormLayout(w)
        form.setSpacing(10)
        form.setContentsMargins(12, 12, 12, 12)

        self.display_combo = QComboBox()
        self.display_combo.addItems(["vnc", "gtk", "sdl"])
        form.addRow("Дисплей:", self.display_combo)

        self.vnc_port_spin = QSpinBox()
        self.vnc_port_spin.setRange(5900, 5999)
        self.vnc_port_spin.setValue(5900)
        form.addRow("VNC порт:", self.vnc_port_spin)

        self.usb_tablet_check = QCheckBox("USB Tablet (корректная мышь в VNC)")
        self.usb_tablet_check.setChecked(True)
        form.addRow("", self.usb_tablet_check)

        info = QLabel("💡 VNC: используй VNC-клиент (например TigerVNC) для подключения к VM.\n"
                      "GTK/SDL: открывает окно прямо на рабочем столе.")
        info.setStyleSheet("color: #888; font-size: 11px;")
        info.setWordWrap(True)
        form.addRow("", info)

        return w

    def _build_advanced_tab(self) -> QWidget:
        w = QWidget()
        form = QFormLayout(w)
        form.setSpacing(10)
        form.setContentsMargins(12, 12, 12, 12)

        self.net_combo = QComboBox()
        self.net_combo.addItems(["user (NAT)", "none"])
        form.addRow("Сеть:", self.net_combo)

        self.extra_args_edit = QTextEdit()
        self.extra_args_edit.setMaximumHeight(80)
        self.extra_args_edit.setPlaceholderText("-device ... -object ...")
        form.addRow("Доп. аргументы:", self.extra_args_edit)

        return w

    def _populate_fields(self):
        c = self.config
        self.name_edit.setText(c.name)
        idx = self.arch_combo.findText(c.arch)
        if idx >= 0:
            self.arch_combo.setCurrentIndex(idx)
        cpu_idx = self.cpu_combo.findText(c.cpu_model)
        if cpu_idx >= 0:
            self.cpu_combo.setCurrentIndex(cpu_idx)
        else:
            self.cpu_combo.setCurrentText(c.cpu_model)
        self.cpu_cores.setValue(c.cpu_cores)
        self.ram_spin.setValue(c.ram_mb)
        self.kvm_check.setChecked(c.enable_kvm)
        self.disk_edit.setText(c.disk_path)
        self.disk_size_spin.setValue(c.disk_size_gb)
        self.iso_edit.setText(c.iso_path)
        self.boot_iso_check.setChecked(c.boot_from_iso)
        disp_idx = self.display_combo.findText(c.display)
        if disp_idx >= 0:
            self.display_combo.setCurrentIndex(disp_idx)
        self.vnc_port_spin.setValue(c.vnc_port)
        self.usb_tablet_check.setChecked(c.usb_tablet)
        net_text = "user (NAT)" if c.net_type == "user" else c.net_type
        net_idx = self.net_combo.findText(net_text)
        if net_idx >= 0:
            self.net_combo.setCurrentIndex(net_idx)
        self.extra_args_edit.setPlainText(c.extra_args)

    def _browse_disk(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Выбрать образ диска", "",
            "Disk Images (*.qcow2 *.img *.raw);;All Files (*)"
        )
        if path:
            self.disk_edit.setText(path)

    def _browse_iso(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Выбрать ISO образ", "",
            "ISO Images (*.iso);;All Files (*)"
        )
        if path:
            self.iso_edit.setText(path)

    def _create_disk(self):
        name = self.name_edit.text().strip() or "disk"
        safe_name = "".join(c for c in name if c.isalnum() or c in "._- ").replace(" ", "_")
        default_path = os.path.expanduser(f"~/qbox_vms/{safe_name}.qcow2")

        path, _ = QFileDialog.getSaveFileName(
            self, "Сохранить образ диска", default_path,
            "QCOW2 Images (*.qcow2)"
        )
        if not path:
            return

        os.makedirs(os.path.dirname(path), exist_ok=True)
        size = self.disk_size_spin.value()

        progress = QProgressDialog("Создание диска...", None, 0, 0, self)
        progress.setWindowModality(Qt.WindowModality.WindowModal)
        progress.show()

        self._disk_thread = DiskCreateThread(path, size)
        self._disk_thread.finished.connect(lambda ok, msg: self._on_disk_created(ok, msg, path, progress))
        self._disk_thread.start()

    def _on_disk_created(self, ok: bool, msg: str, path: str, progress):
        progress.close()
        if ok:
            self.disk_edit.setText(path)
            QMessageBox.information(self, "Готово", f"Диск создан:\n{path}")
        else:
            QMessageBox.critical(self, "Ошибка", f"Не удалось создать диск:\n{msg}")

    def _on_accept(self):
        name = self.name_edit.text().strip()
        if not name:
            QMessageBox.warning(self, "Ошибка", "Введите название VM")
            return

        c = self.config
        c.name = name
        c.arch = self.arch_combo.currentText()
        c.cpu_model = self.cpu_combo.currentText()
        c.cpu_cores = self.cpu_cores.value()
        c.ram_mb = self.ram_spin.value()
        c.enable_kvm = self.kvm_check.isChecked()
        c.disk_path = self.disk_edit.text().strip()
        c.disk_size_gb = self.disk_size_spin.value()
        c.iso_path = self.iso_edit.text().strip()
        c.boot_from_iso = self.boot_iso_check.isChecked()
        c.display = self.display_combo.currentText()
        c.vnc_port = self.vnc_port_spin.value()
        c.usb_tablet = self.usb_tablet_check.isChecked()
        net_raw = self.net_combo.currentText()
        c.net_type = "user" if "user" in net_raw else net_raw
        c.extra_args = self.extra_args_edit.toPlainText().strip()

        self.accept()

    def get_config(self) -> VMConfig:
        return self.config
