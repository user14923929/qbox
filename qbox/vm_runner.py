"""
VM Runner — запуск, остановка и мониторинг QEMU процессов.
"""

import subprocess
import socket
import os
import signal
import time
from typing import Optional

from PyQt6.QtCore import QObject, QThread, pyqtSignal

from .vm_model import VMConfig, VMStatus


class VMMonitor(QThread):
    """Фоновый поток — следит за живостью процесса VM."""
    status_changed = pyqtSignal(str, str)   # vm_id, status

    def __init__(self, vm_id: str, process: subprocess.Popen):
        super().__init__()
        self.vm_id = vm_id
        self.process = process
        self._running = True

    def run(self):
        while self._running:
            ret = self.process.poll()
            if ret is not None:
                if ret == 0:
                    self.status_changed.emit(self.vm_id, VMStatus.STOPPED.value)
                else:
                    self.status_changed.emit(self.vm_id, VMStatus.ERROR.value)
                self._running = False
            time.sleep(1)

    def stop(self):
        self._running = False


class VMRunner(QObject):
    """Управляет запуском и остановкой QEMU процессов."""

    status_changed = pyqtSignal(str, str)   # vm_id, status
    log_message = pyqtSignal(str)           # лог строка

    def __init__(self):
        super().__init__()
        self._processes: dict[str, subprocess.Popen] = {}
        self._monitors: dict[str, VMMonitor] = {}

    def start_vm(self, config: VMConfig) -> tuple[bool, str]:
        """
        Запускает VM. Возвращает (успех, сообщение).
        """
        if config.vm_id in self._processes:
            proc = self._processes[config.vm_id]
            if proc.poll() is None:
                return False, "VM уже запущена"

        cmd = config.build_qemu_command()
        self.log_message.emit(f"[QBox] Запуск: {' '.join(cmd)}")

        try:
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
        except FileNotFoundError:
            binary = f"qemu-system-{config.arch}"
            return False, f"Не найден {binary}. Установите QEMU:\n  sudo apt install qemu-system-x86"
        except PermissionError as e:
            return False, f"Нет прав на запуск: {e}"
        except Exception as e:
            return False, f"Ошибка запуска: {e}"

        self._processes[config.vm_id] = proc

        # Запускаем монитор процесса
        monitor = VMMonitor(config.vm_id, proc)
        monitor.status_changed.connect(self._on_vm_status_changed)
        monitor.start()
        self._monitors[config.vm_id] = monitor

        self.status_changed.emit(config.vm_id, VMStatus.RUNNING.value)
        return True, "VM запущена"

    def stop_vm(self, vm_id: str, force: bool = False) -> tuple[bool, str]:
        """Останавливает VM через QEMU monitor или SIGTERM."""
        proc = self._processes.get(vm_id)
        if not proc or proc.poll() is not None:
            return False, "VM не запущена"

        if not force:
            # Сначала пробуем через QEMU monitor (мягкое выключение)
            sent = self._send_monitor_command(vm_id, "system_powerdown")
            if sent:
                self.log_message.emit(f"[QBox] Отправлен system_powerdown → {vm_id}")
                return True, "Отправлен сигнал выключения"

        # Принудительно
        try:
            proc.terminate()
            self.log_message.emit(f"[QBox] SIGTERM → {vm_id}")
        except Exception as e:
            return False, f"Ошибка остановки: {e}"

        return True, "VM останавливается"

    def pause_vm(self, vm_id: str) -> tuple[bool, str]:
        sent = self._send_monitor_command(vm_id, "stop")
        if sent:
            self.status_changed.emit(vm_id, VMStatus.PAUSED.value)
            return True, "VM поставлена на паузу"
        return False, "Не удалось подключиться к монитору"

    def resume_vm(self, vm_id: str) -> tuple[bool, str]:
        sent = self._send_monitor_command(vm_id, "cont")
        if sent:
            self.status_changed.emit(vm_id, VMStatus.RUNNING.value)
            return True, "VM возобновлена"
        return False, "Не удалось подключиться к монитору"

    def get_status(self, vm_id: str) -> VMStatus:
        proc = self._processes.get(vm_id)
        if not proc or proc.poll() is not None:
            return VMStatus.STOPPED
        return VMStatus.RUNNING

    def _send_monitor_command(self, vm_id: str, command: str) -> bool:
        """Отправляет команду в QEMU monitor через Unix socket."""
        monitor_dir = os.path.expanduser("~/.local/share/qbox/monitors")
        sock_path = os.path.join(monitor_dir, f"{vm_id}.sock")

        if not os.path.exists(sock_path):
            return False

        try:
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
                s.settimeout(2)
                s.connect(sock_path)
                s.recv(1024)  # Читаем приветствие QEMU
                s.sendall(f"{command}\n".encode())
                time.sleep(0.1)
                return True
        except Exception as e:
            self.log_message.emit(f"[QBox] Monitor error: {e}")
            return False

    def _on_vm_status_changed(self, vm_id: str, status: str):
        self.status_changed.emit(vm_id, status)
        if status in (VMStatus.STOPPED.value, VMStatus.ERROR.value):
            self._cleanup(vm_id)

    def _cleanup(self, vm_id: str):
        if vm_id in self._monitors:
            self._monitors[vm_id].stop()
            del self._monitors[vm_id]
        if vm_id in self._processes:
            del self._processes[vm_id]

    def shutdown_all(self):
        """Останавливает все запущенные VM при выходе."""
        for vm_id in list(self._processes.keys()):
            self.stop_vm(vm_id, force=True)
        for monitor in self._monitors.values():
            monitor.stop()
