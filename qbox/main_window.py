"""
Главное окно QBox.
"""

import os

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QListWidget, QListWidgetItem, QLabel, QPushButton,
    QSplitter, QGroupBox, QFormLayout, QTextEdit,
    QToolBar, QStatusBar, QMessageBox, QFrame
)
from PyQt6.QtCore import Qt, QSize
from PyQt6.QtGui import QFont, QAction, QIcon, QColor

from .vm_model import VMConfig, VMConfigManager, VMStatus
from .vm_runner import VMRunner
from .vm_dialog import VMCreateDialog


STATUS_COLORS = {
    VMStatus.STOPPED.value: "#aaa",
    VMStatus.RUNNING.value: "#4caf50",
    VMStatus.PAUSED.value:  "#ff9800",
    VMStatus.ERROR.value:   "#e94560",
}

STATUS_ICONS = {
    VMStatus.STOPPED.value: "⬛",
    VMStatus.RUNNING.value: "🟢",
    VMStatus.PAUSED.value:  "🟡",
    VMStatus.ERROR.value:   "🔴",
}


class VMListItem(QListWidgetItem):
    def __init__(self, config: VMConfig, status: str = VMStatus.STOPPED.value):
        super().__init__()
        self.vm_id = config.vm_id
        self.update_display(config, status)

    def update_display(self, config: VMConfig, status: str):
        icon = STATUS_ICONS.get(status, "⬛")
        self.setText(f"{icon}  {config.name}\n     {config.ram_mb} МБ RAM · {config.cpu_cores} ядра · {config.arch}")
        self.setForeground(QColor(STATUS_COLORS.get(status, "#aaa")))


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.manager = VMConfigManager()
        self.runner = VMRunner()
        self.runner.status_changed.connect(self._on_vm_status_changed)
        self.runner.log_message.connect(self._append_log)

        self._configs: dict[str, VMConfig] = {}
        self._statuses: dict[str, str] = {}

        self.setWindowTitle("QBox — QEMU Virtual Machine Manager")
        self.setMinimumSize(900, 580)

        self._build_menu()
        self._build_ui()
        self._build_statusbar()
        self._load_vms()

    # ─────────────────────────── UI Build ────────────────────────────

    def _build_menu(self):
        menubar = self.menuBar()

        file_menu = menubar.addMenu("Файл")
        new_act = QAction("➕  Создать VM", self)
        new_act.setShortcut("Ctrl+N")
        new_act.triggered.connect(self._create_vm)
        file_menu.addAction(new_act)
        file_menu.addSeparator()
        quit_act = QAction("Выход", self)
        quit_act.setShortcut("Ctrl+Q")
        quit_act.triggered.connect(self.close)
        file_menu.addAction(quit_act)

        vm_menu = menubar.addMenu("VM")
        start_act = QAction("▶️  Запустить", self)
        start_act.triggered.connect(self._start_vm)
        vm_menu.addAction(start_act)
        stop_act = QAction("⏹️  Остановить", self)
        stop_act.triggered.connect(self._stop_vm)
        vm_menu.addAction(stop_act)

        help_menu = menubar.addMenu("Помощь")
        about_act = QAction("О программе", self)
        about_act.triggered.connect(self._show_about)
        help_menu.addAction(about_act)

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        # ── Левая панель (список VM) ──
        left = QWidget()
        left.setMinimumWidth(260)
        left.setMaximumWidth(320)
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(12, 12, 8, 12)
        left_layout.setSpacing(8)

        header = QLabel("🖥️  Виртуальные машины")
        header.setFont(QFont("Ubuntu", 11, QFont.Weight.Bold))
        header.setStyleSheet("color: #e94560;")
        left_layout.addWidget(header)

        self.vm_list = QListWidget()
        self.vm_list.setIconSize(QSize(32, 32))
        self.vm_list.currentItemChanged.connect(self._on_vm_selected)
        left_layout.addWidget(self.vm_list)

        btn_new = QPushButton("➕  Создать VM")
        btn_new.clicked.connect(self._create_vm)
        left_layout.addWidget(btn_new)

        splitter.addWidget(left)

        # ── Правая панель (детали + лог) ──
        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(8, 12, 12, 12)
        right_layout.setSpacing(10)

        # Карточка VM
        self.detail_group = QGroupBox("Выберите VM")
        self.detail_group.setMinimumHeight(180)
        detail_form = QFormLayout(self.detail_group)
        detail_form.setSpacing(8)

        def make_val(text="—"):
            lbl = QLabel(text)
            lbl.setStyleSheet("color: #ccc;")
            return lbl

        self.lbl_name    = make_val()
        self.lbl_arch    = make_val()
        self.lbl_cpu     = make_val()
        self.lbl_ram     = make_val()
        self.lbl_disk    = make_val()
        self.lbl_status  = make_val()
        self.lbl_cmd     = make_val()
        self.lbl_cmd.setWordWrap(True)
        self.lbl_cmd.setStyleSheet("color: #666; font-size: 10px; font-family: monospace;")

        detail_form.addRow("Название:",   self.lbl_name)
        detail_form.addRow("Статус:",     self.lbl_status)
        detail_form.addRow("Арх.:",       self.lbl_arch)
        detail_form.addRow("CPU:",        self.lbl_cpu)
        detail_form.addRow("RAM:",        self.lbl_ram)
        detail_form.addRow("Диск:",       self.lbl_disk)
        detail_form.addRow("Команда:",    self.lbl_cmd)
        right_layout.addWidget(self.detail_group)

        # Кнопки управления
        controls = QHBoxLayout()
        self.btn_start  = QPushButton("▶  Запустить")
        self.btn_stop   = QPushButton("⏹  Стоп")
        self.btn_pause  = QPushButton("⏸  Пауза")
        self.btn_edit   = QPushButton("✏️  Изменить")
        self.btn_delete = QPushButton("🗑  Удалить")

        self.btn_start.setStyleSheet("background-color: #1a5e20; color: #fff;")
        self.btn_stop.setStyleSheet("background-color: #7f0000; color: #fff;")
        self.btn_delete.setStyleSheet("background-color: #4a0000; color: #fff;")

        self.btn_start.clicked.connect(self._start_vm)
        self.btn_stop.clicked.connect(self._stop_vm)
        self.btn_pause.clicked.connect(self._pause_vm)
        self.btn_edit.clicked.connect(self._edit_vm)
        self.btn_delete.clicked.connect(self._delete_vm)

        for btn in (self.btn_start, self.btn_stop, self.btn_pause, self.btn_edit, self.btn_delete):
            controls.addWidget(btn)
            btn.setEnabled(False)

        right_layout.addLayout(controls)

        # Лог
        log_group = QGroupBox("Лог")
        log_layout = QVBoxLayout(log_group)
        self.log_view = QTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setMaximumHeight(140)
        self.log_view.setStyleSheet(
            "background-color: #0d1117; color: #7ee787; font-family: monospace; font-size: 11px;"
        )
        log_layout.addWidget(self.log_view)
        right_layout.addWidget(log_group)

        splitter.addWidget(right)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)

        root.addWidget(splitter)

    def _build_statusbar(self):
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("QBox готов к работе")

    # ─────────────────────────── VM Actions ───────────────────────────

    def _load_vms(self):
        configs = self.manager.load_all()
        for c in configs:
            self._configs[c.vm_id] = c
            self._statuses[c.vm_id] = VMStatus.STOPPED.value
            item = VMListItem(c, VMStatus.STOPPED.value)
            self.vm_list.addItem(item)
        self._append_log(f"[QBox] Загружено VM: {len(configs)}")

    def _create_vm(self):
        dlg = VMCreateDialog(self)
        if dlg.exec():
            config = dlg.get_config()
            self.manager.save(config)
            self._configs[config.vm_id] = config
            self._statuses[config.vm_id] = VMStatus.STOPPED.value
            item = VMListItem(config, VMStatus.STOPPED.value)
            self.vm_list.addItem(item)
            self.vm_list.setCurrentItem(item)
            self._append_log(f"[QBox] Создана VM: {config.name}")
            self.status_bar.showMessage(f"VM '{config.name}' создана")

    def _edit_vm(self):
        config = self._selected_config()
        if not config:
            return
        dlg = VMCreateDialog(self, config)
        if dlg.exec():
            updated = dlg.get_config()
            self.manager.save(updated)
            self._configs[updated.vm_id] = updated
            self._refresh_list_item(updated.vm_id)
            self._show_vm_details(updated)
            self._append_log(f"[QBox] VM обновлена: {updated.name}")

    def _delete_vm(self):
        config = self._selected_config()
        if not config:
            return
        reply = QMessageBox.question(
            self, "Удалить VM",
            f"Удалить VM '{config.name}'?\nФайлы диска удалены не будут.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            status = self._statuses.get(config.vm_id, VMStatus.STOPPED.value)
            if status == VMStatus.RUNNING.value:
                self.runner.stop_vm(config.vm_id, force=True)
            self.manager.delete(config.vm_id)
            del self._configs[config.vm_id]
            del self._statuses[config.vm_id]
            row = self.vm_list.currentRow()
            self.vm_list.takeItem(row)
            self._clear_details()
            self._append_log(f"[QBox] VM удалена: {config.name}")

    def _start_vm(self):
        config = self._selected_config()
        if not config:
            return
        ok, msg = self.runner.start_vm(config)
        self._append_log(f"[QBox] {msg}")
        if ok:
            self._update_status(config.vm_id, VMStatus.RUNNING.value)
            self.status_bar.showMessage(f"VM '{config.name}' запущена")
            cmd = " ".join(config.build_qemu_command())
            self.lbl_cmd.setText(cmd[:120] + ("..." if len(cmd) > 120 else ""))
        else:
            QMessageBox.warning(self, "Ошибка запуска", msg)

    def _stop_vm(self):
        config = self._selected_config()
        if not config:
            return
        ok, msg = self.runner.stop_vm(config.vm_id)
        self._append_log(f"[QBox] {msg}")
        if ok:
            self.status_bar.showMessage(f"VM '{config.name}' останавливается...")

    def _pause_vm(self):
        config = self._selected_config()
        if not config:
            return
        status = self._statuses.get(config.vm_id, VMStatus.STOPPED.value)
        if status == VMStatus.RUNNING.value:
            ok, msg = self.runner.pause_vm(config.vm_id)
        else:
            ok, msg = self.runner.resume_vm(config.vm_id)
        self._append_log(f"[QBox] {msg}")

    # ─────────────────────────── Helpers ─────────────────────────────

    def _selected_config(self) -> VMConfig | None:
        item = self.vm_list.currentItem()
        if not item:
            return None
        return self._configs.get(item.vm_id)

    def _on_vm_selected(self, current, previous):
        if not current:
            self._clear_details()
            return
        vm_id = current.vm_id
        config = self._configs.get(vm_id)
        if config:
            self._show_vm_details(config)
            self._update_buttons(vm_id)

    def _show_vm_details(self, config: VMConfig):
        status = self._statuses.get(config.vm_id, VMStatus.STOPPED.value)
        self.detail_group.setTitle(f"  {config.name}")
        self.lbl_name.setText(config.name)
        color = STATUS_COLORS.get(status, "#aaa")
        icon = STATUS_ICONS.get(status, "⬛")
        self.lbl_status.setText(f"<span style='color:{color}'>{icon} {status}</span>")
        self.lbl_arch.setText(config.arch)
        self.lbl_cpu.setText(f"{config.cpu_model} × {config.cpu_cores}")
        self.lbl_ram.setText(f"{config.ram_mb} МБ")
        disk = config.disk_path or "(не задан)"
        self.lbl_disk.setText(disk if len(disk) < 50 else "..." + disk[-47:])
        cmd = " ".join(config.build_qemu_command())
        self.lbl_cmd.setText(cmd[:120] + ("..." if len(cmd) > 120 else ""))

    def _clear_details(self):
        self.detail_group.setTitle("Выберите VM")
        for lbl in (self.lbl_name, self.lbl_arch, self.lbl_cpu,
                    self.lbl_ram, self.lbl_disk, self.lbl_status, self.lbl_cmd):
            lbl.setText("—")
        for btn in (self.btn_start, self.btn_stop, self.btn_pause,
                    self.btn_edit, self.btn_delete):
            btn.setEnabled(False)

    def _update_buttons(self, vm_id: str):
        status = self._statuses.get(vm_id, VMStatus.STOPPED.value)
        running = status == VMStatus.RUNNING.value
        paused = status == VMStatus.PAUSED.value
        stopped = status == VMStatus.STOPPED.value or status == VMStatus.ERROR.value

        self.btn_start.setEnabled(stopped)
        self.btn_stop.setEnabled(running or paused)
        self.btn_pause.setEnabled(running or paused)
        self.btn_pause.setText("▶  Продолжить" if paused else "⏸  Пауза")
        self.btn_edit.setEnabled(stopped)
        self.btn_delete.setEnabled(True)

    def _update_status(self, vm_id: str, status: str):
        self._statuses[vm_id] = status
        self._refresh_list_item(vm_id)
        config = self._configs.get(vm_id)
        if config:
            selected = self._selected_config()
            if selected and selected.vm_id == vm_id:
                self._show_vm_details(config)
                self._update_buttons(vm_id)

    def _refresh_list_item(self, vm_id: str):
        config = self._configs.get(vm_id)
        status = self._statuses.get(vm_id, VMStatus.STOPPED.value)
        if not config:
            return
        for i in range(self.vm_list.count()):
            item = self.vm_list.item(i)
            if isinstance(item, VMListItem) and item.vm_id == vm_id:
                item.update_display(config, status)
                break

    def _on_vm_status_changed(self, vm_id: str, status: str):
        self._update_status(vm_id, status)
        config = self._configs.get(vm_id)
        name = config.name if config else vm_id
        self.status_bar.showMessage(f"VM '{name}' → {status}")

    def _append_log(self, msg: str):
        self.log_view.append(msg)
        self.log_view.verticalScrollBar().setValue(
            self.log_view.verticalScrollBar().maximum()
        )

    def _show_about(self):
        QMessageBox.about(
            self, "О программе QBox",
            "<h2 style='color:#e94560'>QBox</h2>"
            "<p>QEMU Virtual Machine Manager</p>"
            "<p>Версия 0.1.0</p>"
            "<p>Простой GUI-фронтенд для QEMU.<br>"
            "Открытый исходный код — MIT License.</p>"
            "<p><a href='https://github.com/user14923929/qbox' style='color:#e94560'>"
            "github.com/user14923929/qbox</a></p>"
        )

    def closeEvent(self, event):
        running = [
            self._configs[vm_id].name
            for vm_id, status in self._statuses.items()
            if status == VMStatus.RUNNING.value and vm_id in self._configs
        ]
        if running:
            reply = QMessageBox.question(
                self, "Выход",
                f"Запущены VM: {', '.join(running)}\nОстановить все и выйти?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.No:
                event.ignore()
                return
        self.runner.shutdown_all()
        event.accept()
