# Arinst Spectrum Studio

[English](README.md) | **Русский**

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)
![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey)
![UI](https://img.shields.io/badge/UI-Dear%20PyGui-orange)

Кроссплатформенное настольное приложение для работы с анализатором спектра и измерителем АЧХ с трекинг-генератором **Arinst SSA-TG LC R2** (протокол Arinst Rev. 4).

Позволяет снимать спектры, измерять АЧХ (`S21`) и КСВ, работать со встроенным эмулятором без подключённого прибора, экспортировать данные и анализировать графики с помощью Google Gemini API.

---

## Основные возможности

- **Работа с прибором (USB-COM, 115200 бод):**
  - Анализатор спектра (`scn20`) и измеритель АЧХ со встроенным трекинг-генератором (`scn22`).
  - Управление CW-генератором (`-25..-15 дБм`) и входным аттенюатором (`0..-30 дБ`).
  - Расчёт **КСВ (SWR) / Return Loss** и нормализация тракта `S21` (калибровка `0 дБ`).
- **Встроенный эмулятор:** сценарии `spectrum`, `bandpass_filter` и `antenna_swr` для работы и тестирования без реального анализатора.
- **Трассы и отображение:** `Live`, `Max Hold`, `Min Hold`, `Average` (окно `2..16`), `Reference`, отключаемый водопад, светлая и тёмно-графитовая темы панели управления.
- **Маркеры и автоизмерения:** два перетаскиваемых курсора (`Mkr 1`, `Mkr 2`), таблица `Delta`, автоматический расчёт полосы пропускания `-3 дБ` / `-6 дБ`, добротности `Q` и Топ-5 пиков.
- **Экспорт и AI-анализ:** сохранение и копирование PNG-скриншота графика, экспорт в CSV и Markdown-отчёт, встроенный ассистент на базе Google Gemini API.

---

## Системные требования

- **Python:** 3.10 или выше
- **ОС:**
  - **Windows 10 / 11** (`x64`)
  - **macOS** (Apple Silicon M1–M4 и Intel `x86_64`)
  - **Linux** (`x86_64` и `aarch64`)

> Для Intel Mac (`darwin/x86_64`) в `requirements.txt` зафиксирована версия `dearpygui==2.1.1`. На Apple Silicon и других ОС устанавливается актуальная версия.

---

## Быстрый старт

### 1. Клонирование и запуск из терминала

```bash
git clone https://github.com/scItIneX/Arinst-Studio.git
cd Arinst-Studio

python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate

pip install -r requirements.txt
python -m arinst_studio.main
```

### 2. Готовые скрипты запуска

- **Windows:** двойной клик по `Start_Windows.bat` (при первом запуске автоматически создаст `.venv` и установит зависимости).
- **macOS:**
  ```bash
  chmod +x Start_macOS.command
  xattr -cr .
  ```
  После этого приложение можно запускать двойным кликом по `Start_macOS.command`.
- **Linux:**
  ```bash
  chmod +x run_linux.sh
  ./run_linux.sh
  ```

---

## Тестирование

```bash
python -m pytest -q
```

---

## Сборка исполняемого файла (опционально)

Сборка выполняется через `PyInstaller` на целевой ОС:

```bash
pip install pyinstaller
```

- **Windows (`.exe`):**
  ```powershell
  pyinstaller --noconfirm --onefile --windowed --name "ArinstSpectrumStudio" arinst_studio/main.py
  ```
- **macOS (`.app`):**
  ```bash
  pyinstaller --noconfirm --windowed --name "ArinstSpectrumStudio" arinst_studio/main.py
  ```

---

## Структура проекта

```text
├── arinst_studio/
│   ├── ai/          # Клиент Google Gemini API
│   ├── device/      # Протокол Arinst (USB-COM) и эмулятор прибора
│   ├── dsp/         # Обработка трасс, пики, расчёт BW и Q-фактора
│   ├── export/      # Экспорт PNG, CSV и Markdown-отчётов
│   ├── ui/          # Интерфейс на Dear PyGui
│   ├── config.py    # Конфигурация и пресеты диапазонов
│   ├── theme.py     # Темы оформления
│   └── main.py      # Точка входа
├── tests/           # Модульные и smoke-тесты (pytest)
├── requirements.txt
├── Start_Windows.bat
├── Start_macOS.command
└── run_linux.sh
```

---

by sctnx with love <3
