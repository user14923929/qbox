# 🖥️ QBox

> **QEMU Virtual Machine Manager** — простой и удобный GUI-фронтенд для QEMU, вдохновлённый VirtualBox.

![Python](https://img.shields.io/badge/Python-3.11+-blue?logo=python&logoColor=white)
![PyQt6](https://img.shields.io/badge/PyQt6-6.6+-green?logo=qt&logoColor=white)
![QEMU](https://img.shields.io/badge/QEMU-7.0+-orange)
![License](https://img.shields.io/badge/License-MIT-yellow)
![CI](https://github.com/user14923929/qbox/actions/workflows/ci.yml/badge.svg)

---

## ✨ Возможности

- 🚀 **Запуск VM** одним кликом через QEMU
- ⚙️ **Создание и настройка** VM с удобным диалогом (RAM, CPU, диск, ISO)
- 💾 **Создание qcow2 дисков** прямо из интерфейса
- ⏸️ **Пауза и возобновление** через QEMU monitor
- 🔌 **KVM-ускорение** (если доступно)
- 📋 **Отображение команды QEMU** для прозрачности
- 🌙 **Тёмная тема** из коробки
- 🔒 **Авто-сохранение** конфигов VM в `~/.local/share/qbox/`

---

## 📦 Требования

- Python 3.11+
- PyQt6
- QEMU (`qemu-system-x86_64` и др.)
- Linux (основная платформа)

---

## 🚀 Установка и запуск

```bash
# 1. Клонируй репозиторий
git clone https://github.com/user14923929/qbox.git
cd qbox

# 2. Установи зависимости
pip install -r requirements.txt

# 3. Установи QEMU (если ещё нет)
sudo apt install qemu-system-x86 qemu-utils   # Ubuntu/Debian
sudo pacman -S qemu-full                        # Arch/CachyOS

# 4. Запусти QBox
python main.py
```

---

## 🖼️ Скриншоты

> _(скриншоты появятся после первого релиза)_

---

## 📁 Структура проекта

```
qbox/
├── main.py                 # Точка входа, тёмная тема
├── requirements.txt
├── setup.py
├── qbox/
│   ├── __init__.py
│   ├── vm_model.py         # Данные VM, генерация команды QEMU
│   ├── vm_runner.py        # Запуск процессов, мониторинг
│   ├── vm_dialog.py        # Диалог создания/редактирования VM
│   └── main_window.py      # Главное окно
└── .github/
    └── workflows/
        └── ci.yml          # GitHub Actions CI
```

---

## ⚙️ Как это работает

QBox генерирует командную строку QEMU из конфига VM и запускает его как дочерний процесс:

```bash
# Пример генерируемой команды для Ubuntu VM
qemu-system-x86_64 \
  -enable-kvm \
  -cpu host -smp 2 \
  -m 2048 \
  -machine q35 \
  -drive file=~/ubuntu.qcow2,format=qcow2,if=virtio \
  -cdrom ~/ubuntu.iso -boot d \
  -nic user,model=virtio-net-pci \
  -display vnc=:0 \
  -monitor unix:~/.local/share/qbox/monitors/<id>.sock,server,nowait
```

Управление (пауза, стоп) происходит через Unix-сокет QEMU monitor.

---

## 🗺️ Roadmap

- [ ] Снапшоты VM
- [ ] Встроенный VNC-клиент (через noVNC или libvncserver)
- [ ] Импорт/экспорт конфигов
- [ ] Статистика (CPU, RAM usage)
- [ ] Поддержка сетевых мостов (bridged networking)
- [ ] Windows-совместимость

---

## 🤝 Участие в разработке

PR и Issues приветствуются! Открывай issue если нашёл баг или хочешь предложить фичу.

---

## 📄 Лицензия

MIT — используй свободно.
