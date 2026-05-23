"""
Модели данных для виртуальных машин QBox.
"""

import json
import uuid
import os
from dataclasses import dataclass, field, asdict
from typing import Optional
from enum import Enum


class VMStatus(Enum):
    STOPPED = "stopped"
    RUNNING = "running"
    PAUSED = "paused"
    ERROR = "error"


class VMArch(Enum):
    X86_64 = "x86_64"
    AARCH64 = "aarch64"
    I386 = "i386"


@dataclass
class VMConfig:
    """Конфигурация одной виртуальной машины."""

    name: str
    ram_mb: int = 2048
    cpu_cores: int = 2
    arch: str = VMArch.X86_64.value
    disk_path: str = ""
    disk_size_gb: int = 20
    iso_path: str = ""
    enable_kvm: bool = True
    cpu_model: str = "host"
    net_type: str = "user"          # user | none | tap
    display: str = "vnc"            # vnc | gtk | sdl
    vnc_port: int = 5900
    usb_tablet: bool = True
    boot_from_iso: bool = False
    extra_args: str = ""
    vm_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "VMConfig":
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})

    def build_qemu_command(self) -> list[str]:
        """Генерирует список аргументов для запуска QEMU."""
        binary = f"qemu-system-{self.arch}"
        cmd = [binary]

        # KVM
        if self.enable_kvm:
            cmd += ["-enable-kvm"]

        # CPU
        cmd += ["-cpu", self.cpu_model]
        cmd += ["-smp", str(self.cpu_cores)]

        # RAM
        cmd += ["-m", str(self.ram_mb)]

        # Машина
        cmd += ["-machine", "q35"]

        # USB планшет (для корректной мыши)
        if self.usb_tablet:
            cmd += ["-device", "usb-ehci", "-device", "usb-tablet"]

        # Диск
        if self.disk_path and os.path.exists(self.disk_path):
            cmd += [
                "-drive",
                f"file={self.disk_path},format=qcow2,if=virtio,cache=writeback"
            ]

        # ISO / Загрузка
        if self.iso_path and os.path.exists(self.iso_path):
            cmd += ["-cdrom", self.iso_path]
            if self.boot_from_iso:
                cmd += ["-boot", "d"]
            else:
                cmd += ["-boot", "c"]

        # Сеть
        if self.net_type == "user":
            cmd += ["-nic", "user,model=virtio-net-pci"]
        elif self.net_type == "none":
            cmd += ["-nic", "none"]

        # Дисплей
        if self.display == "vnc":
            vnc_display = self.vnc_port - 5900
            cmd += ["-display", f"vnc=:{vnc_display}"]
        elif self.display == "gtk":
            cmd += ["-display", "gtk"]
        elif self.display == "sdl":
            cmd += ["-display", "sdl"]

        # Звук
        cmd += ["-device", "ich9-intel-hda", "-device", "hda-duplex"]

        # BIOS/UEFI (OVMF если есть)
        ovmf_paths = [
            "/usr/share/ovmf/OVMF.fd",
            "/usr/share/edk2/ovmf/OVMF_CODE.fd",
            "/usr/share/qemu/OVMF.fd",
        ]
        for ovmf in ovmf_paths:
            if os.path.exists(ovmf):
                cmd += ["-bios", ovmf]
                break

        # PID файл
        pid_dir = os.path.expanduser("~/.local/share/qbox/pids")
        os.makedirs(pid_dir, exist_ok=True)
        cmd += ["-pidfile", f"{pid_dir}/{self.vm_id}.pid"]

        # Монитор QEMU (для управления — пауза, снапшоты)
        monitor_dir = os.path.expanduser("~/.local/share/qbox/monitors")
        os.makedirs(monitor_dir, exist_ok=True)
        cmd += [
            "-monitor",
            f"unix:{monitor_dir}/{self.vm_id}.sock,server,nowait"
        ]

        # Доп. аргументы
        if self.extra_args.strip():
            import shlex
            cmd += shlex.split(self.extra_args)

        return cmd


class VMConfigManager:
    """Управляет сохранением и загрузкой конфигов VM."""

    def __init__(self):
        self.config_dir = os.path.expanduser("~/.local/share/qbox/vms")
        os.makedirs(self.config_dir, exist_ok=True)

    def save(self, config: VMConfig):
        path = os.path.join(self.config_dir, f"{config.vm_id}.json")
        with open(path, "w") as f:
            json.dump(config.to_dict(), f, indent=2)

    def delete(self, vm_id: str):
        path = os.path.join(self.config_dir, f"{vm_id}.json")
        if os.path.exists(path):
            os.remove(path)

    def load_all(self) -> list[VMConfig]:
        configs = []
        for fname in os.listdir(self.config_dir):
            if fname.endswith(".json"):
                path = os.path.join(self.config_dir, fname)
                try:
                    with open(path) as f:
                        data = json.load(f)
                    configs.append(VMConfig.from_dict(data))
                except Exception as e:
                    print(f"[QBox] Ошибка загрузки {fname}: {e}")
        return configs

    def load(self, vm_id: str) -> Optional[VMConfig]:
        path = os.path.join(self.config_dir, f"{vm_id}.json")
        if not os.path.exists(path):
            return None
        with open(path) as f:
            return VMConfig.from_dict(json.load(f))
