# 🧬 Rootium

### ✨ *Root no-way telephone*

> Инструмент для патчинга boot-образов Android на настольных системах (Windows/Linux/macOS).

[![License: GPLv3](https://img.shields.io/badge/License-GPLv3-blue.svg)](https://www.gnu.org/licenses/gpl-3.0)
[![Python](https://img.shields.io/badge/Python-3.10%2B-yellow.svg)](https://python.org/)
[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey.svg)]()
[![AI Coded](https://img.shields.io/badge/AI-Coded-7B68EE?style=flat-square&logo=openai&logoColor=white)]()

---

## 🌍 Языки документации / Documentation Languages

- RU [Русская версия](#русская-версия)
- EN [English version](#english-version)

---

<a id="русская-версия"></a>
## RU Русская версия

### 📖 О проекте

**Rootium** — десктопное приложение с графическим интерфейсом для модификации `boot.img` с помощью Magisk. Позволяет выполнять патчинг образов без необходимости использования рутнутого мобильного устройства.

### 🌟 Ключевые возможности

- 🎯 **Патчинг boot.img**: распаковка, модификация и сборка образов.
- 📥 **Автозагрузка**: получение актуальной стабильной версии Magisk напрямую с официального репозитория с фильтрацией debug-сборок.
- 🌐 **Локализация**: русский (по умолчанию) и английский интерфейсы.
- 🎨 **Интерфейс**: построен на базе библиотеки CustomTkinter.
- ⚙️ **Конфигурация**: поддержка прокси, зеркал GitHub и опциональное использование Delta Magisk.
- 📊 **Логирование**: вывод процесса выполнения в реальном времени.

### 🚀 Установка и запуск

1. **Клонирование репозитория**:
   ```bash
   git clone https://github.com/DeathLegend-code/Rootium.git
   cd Rootium
   ```

2. **Создание виртуального окружения**:
   ```bash
   python -m venv venv
   # Windows:
   venv\Scripts\activate
   # Linux/macOS:
   source venv/bin/activate
   ```

3. **Установка зависимостей**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Запуск**:
   ```bash
   python magiskpatcher.py
   ```

### 🦋 Изменения относительно оригинала

- **Брендинг**: переименование в Rootium, слоган *"Root no-way telephone"*.
- **Авторство**: поддержка осуществляется командой **deTOKC Group** (Telegram: [@ECEHEH](https://t.me/ECEHEH)).
- **Лицензия**: смена на **GPLv3** (Исправление лицензии автора с апатч на гпл).
- **Локализация**: удаление `zh_CN`, добавление `ru_RU` в качестве языка по умолчанию.
- **Функционал**: добавлена кнопка автоматической загрузки последней стабильной версии Magisk с GitHub API.
- **UI**: удаление растрового логотипа, замена на текстовый, оптимизация размеров окна (1150×520) и исправление опечаток в коде.

### 📚 Благодарности

Проект основан на следующих открытых разработках:
- [affggh/Magisk_patcher](https://github.com/affggh/Magisk_patcher) — исходная база проекта.
- [topjohnwu/Magisk](https://github.com/topjohnwu/Magisk) — официальный `magiskboot`.
- [svoboda18/magiskboot](https://github.com/svoboda18/magiskboot) — порт `magiskboot` для Windows (mingw32).
- [Tomschimansky/CustomTkinter](https://github.com/Tomschimansky/customtkinter) — библиотека графического интерфейса.

### ⚖️ Лицензия

Проект распространяется под лицензией **GNU General Public License v3.0**. Подробности см. в файле [LICENSE](LICENSE).

---

<a id="english-version"></a>
## EN English version

### 📖 About

**Rootium** is a desktop GUI utility for patching Android `boot.img` files with Magisk. It allows performing image patching without the need for a rooted mobile device.

### 🌟 Key Features

- 🎯 **Boot image patching**: unpacking, modification, and repacking of images.
- 📥 **Auto-download**: fetching the latest stable Magisk release directly from the official repository with debug-build filtering.
- 🌐 **Localization**: Russian (default) and English interfaces.
- 🎨 **UI**: built on the CustomTkinter library.
- ⚙️ **Configuration**: proxy support, GitHub mirrors, and optional Delta Magisk usage.
- 📊 **Logging**: real-time process output.

### 🚀 Installation & Run

1. **Clone the repository**:
   ```bash
   git clone https://github.com/DeathLegend-code/Rootium.git
   cd Rootium
   ```

2. **Create a virtual environment**:
   ```bash
   python -m venv venv
   # Windows:
   venv\Scripts\activate
   # Linux/macOS:
   source venv/bin/activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Launch**:
   ```bash
   python magiskpatcher.py
   ```

### 🦋 Changes from Original

- **Branding**: renamed to Rootium, slogan *"Root no-way telephone"*.
- **Authorship**: maintained by **deTOKC Group** (Telegram: [@ECEHEH](https://t.me/ECEHEH)).
- **License**: changed to **GPLv3** (Correction of the author's license, with the addition of the GPL.).
- **Localization**: removed `zh_CN`, added `ru_RU` as the default language.
- **Features**: added a button for automatic download of the latest stable Magisk version via GitHub API.
- **UI**: removed raster logo, replaced with text, optimized window size (1150×520), and fixed code typos.

### 📚 Acknowledgments

This project is based on the following open-source developments:
- [affggh/Magisk_patcher](https://github.com/affggh/Magisk_patcher) — original project base.
- [topjohnwu/Magisk](https://github.com/topjohnwu/Magisk) — official `magiskboot`.
- [svoboda18/magiskboot](https://github.com/svoboda18/magiskboot) — `magiskboot` port for Windows (mingw32).
- [Tomschimansky/CustomTkinter](https://github.com/Tomschimansky/customtkinter) — GUI library.

### ⚖️ License

This project is distributed under the **GNU General Public License v3.0**. See the [LICENSE](LICENSE) file for details.

---

<div align="center">
  
**deTOKC Group** | *Root no-way telephone* 🚀

</div>
