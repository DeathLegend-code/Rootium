# Rootium

**Десктопный патчер Android boot-образов** · `Candidate-release v2`

Патчите `boot.img` и recovery-образы с помощью Magisk на Windows, Linux или macOS — рутованный телефон для подготовки образа не нужен.

[![Version](https://img.shields.io/badge/version-Candidate--release%20v2-2878E8)](https://github.com/DeathLegend-code/Rootium)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://python.org/)
[![Платформы](https://img.shields.io/badge/платформы-Windows%20%7C%20Linux%20%7C%20macOS-697586)](#установка)
[![Лицензия](https://img.shields.io/badge/license-GPL--3.0-blue)](LICENSE)

<p align="center">
  <b>Патчинг Magisk в аккуратном графическом интерфейсе.</b><br>
  Русский и английский · анимированная заставка и переходы · файловый лог
</p>

---

## Возможности

- Патчинг boot и recovery образов с **официальным Magisk** или **KitsuneMagisk Next**.
- Просмотр релизов и загрузка последнего APK выбранного источника; также можно использовать локальный APK.
- Архитектуры Android: **arm64**, **arm**, **x86_64**, **x86**.
- Поддержка современного и старого форматов APK Magisk.
- Настройки `verity`, принудительного шифрования, `vbmeta`, recovery mode и legacy SAR.
- Прокси, зеркало GitHub и jsDelivr там, где они поддерживаются источником.
- Анимированная заставка, плавные переходы между страницами и прогресс операций.
- Русский и английский языки; темы system, light и dark.
- Ротация диагностического лога `logs/rootium.log`. Открыть его можно прямо из приложения.
- Исходный образ не перезаписывается. Результат сохраняется как **`new-boot.img`** в текущей рабочей папке.

## Установка

Нужен **Python 3.10 или новее**.

```bash
git clone https://github.com/DeathLegend-code/Rootium.git
cd Rootium
python -m venv .venv
```

Активируйте окружение, установите зависимости и запустите программу.

**Windows (PowerShell)**

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python magiskpatcher.py
```

**Linux / macOS**

```bash
source .venv/bin/activate
python -m pip install -r requirements.txt
python magiskpatcher.py
```

## Как пользоваться

1. Откройте страницу **«Выбрать и скачать»**.
2. Выберите **Magisk** или **KitsuneMagisk Next** — список релизов обновится автоматически. Для локального APK используйте папку `prebuilt/`.
3. Выберите APK и вернитесь на главную страницу.
4. Укажите исходный boot/recovery образ, архитектуру и параметры патча.
5. Нажмите **«Начать патч»**. После успеха окно покажет полный путь к `new-boot.img`.

> **Перед прошивкой:** убедитесь, что образ предназначен именно для вашей модели и версии прошивки. Сохраните оригинал и следуйте инструкции для своего устройства.

## О проекте

- **Версия:** Candidate-release v2
- **Автор:** deTOKC Group · [@ECEHEH](https://t.me/ECEHEH)
- **Лицензия:** [GNU GPL v3.0](LICENSE)

### Проекты, на которых основан Rootium

- [topjohnwu/Magisk](https://github.com/topjohnwu/Magisk)
- [Jordan231111/KitsuneMagisk](https://github.com/Jordan231111/KitsuneMagisk)
- [affggh/Magisk_patcher](https://github.com/affggh/Magisk_patcher)
- [svoboda18/magiskboot](https://github.com/svoboda18/magiskboot)
- [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter)

---

## English

**Rootium** is a desktop GUI for patching Android boot and recovery images with Magisk. It runs on Windows, Linux, and macOS; a rooted phone is not required to prepare an image.

### Features

- Official Magisk and KitsuneMagisk Next release sources, plus local APK support.
- arm64, arm, x86_64, and x86; modern and legacy Magisk APK payloads.
- Options for verity, force encryption, vbmeta, recovery mode, and legacy SAR.
- Optional proxy, GitHub mirror, and jsDelivr acceleration where supported.
- Animated startup, smooth page transitions, and operation progress.
- Russian and English interface with system, light, and dark themes.
- Rotating diagnostics at `logs/rootium.log`.
- The source image is not overwritten. Output is **`new-boot.img`** in the current working directory.

### Install and run

Use Python 3.10 or newer:

```bash
git clone https://github.com/DeathLegend-code/Rootium.git
cd Rootium
python -m venv .venv
```

On Windows, activate with `.\.venv\Scripts\Activate.ps1`; on Linux/macOS, use `source .venv/bin/activate`. Then run:

```bash
python -m pip install -r requirements.txt
python magiskpatcher.py
```

Choose a release source on **Select and Download**, select an APK, pick the input image and options, then start patching. Rootium displays the full output path when the patch succeeds.

**Version:** Candidate-release v2 · **Maintainer:** deTOKC Group · **License:** [GPL-3.0](LICENSE)

Always verify that an image matches your exact device and firmware before flashing it.
