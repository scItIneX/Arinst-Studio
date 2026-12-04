# Arinst Spectrum Studio

**English** | [Русский](README.ru.md)

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)
![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey)
![UI](https://img.shields.io/badge/UI-Dear%20PyGui-orange)

A cross-platform desktop application for the **Arinst SSA-TG LC R2** spectrum analyzer and tracking generator (Arinst Rev. 4 protocol).

Capture RF spectra, measure frequency response (`S21`) and SWR, run built-in hardware simulations without a physical device, export data, and analyze traces using the Google Gemini API.

---

## Features

- **Hardware Control (USB-COM, 115200 baud):**
  - Spectrum analyzer (`scn20`) and tracking-generator scalar network analyzer (`scn22`).
  - CW generator control (`-25..-15 dBm`) and input attenuator (`0..-30 dB`).
  - **SWR / Return Loss** calculation and `S21` path normalization (`0 dB` calibration).
- **Built-in Simulator:** `spectrum`, `bandpass_filter`, and `antenna_swr` presets for development and testing without hardware.
- **Traces & Display:** `Live`, `Max Hold`, `Min Hold`, `Average` (`2..16` window), `Reference`, toggleable waterfall spectrogram, and light / dark-graphite control panel themes.
- **Markers & Auto-Measurements:** Two draggable cursors (`Mkr 1`, `Mkr 2`), `Delta` readout, automatic `-3 dB` / `-6 dB` bandwidth, `Q`-factor, and Top-5 peaks.
- **Export & AI Assistant:** Save or copy clean PNG plot screenshots, export CSV and Markdown reports, and analyze measurements with Google Gemini API.

---

## System Requirements

- **Python:** 3.10 or higher
- **OS:**
  - **Windows 10 / 11** (`x64`)
  - **macOS** (Apple Silicon M1–M4 and Intel `x86_64`)
  - **Linux** (`x86_64` and `aarch64`)

> For Intel Mac (`darwin/x86_64`), `requirements.txt` pins `dearpygui==2.1.1`. Apple Silicon and other platforms install the latest version.

---

## Quick Start

### 1. Clone and Run from Terminal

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

### 2. One-Click Launchers

- **Windows:** Double-click `Start_Windows.bat` (creates `.venv` and installs dependencies on first run).
- **macOS:**
  ```bash
  chmod +x Start_macOS.command
  xattr -cr .
  ```
  Then double-click `Start_macOS.command` in Finder.
- **Linux:**
  ```bash
  chmod +x run_linux.sh
  ./run_linux.sh
  ```

---

## Testing

```bash
python -m pytest -q
```

---

## Building a Standalone Executable (Optional)

Build with `PyInstaller` on the target OS:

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

## Project Structure

```text
├── arinst_studio/
│   ├── ai/          # Google Gemini API client
│   ├── device/      # Arinst USB-COM protocol & hardware simulator
│   ├── dsp/         # Trace processing, peaks, BW & Q-factor
│   ├── export/      # PNG, CSV, and Markdown report export
│   ├── ui/          # Dear PyGui interface
│   ├── config.py    # Configuration and band presets
│   ├── theme.py     # Light / dark-graphite themes
│   └── main.py      # Application entry point
├── tests/           # Unit and UI smoke tests (pytest)
├── requirements.txt
├── Start_Windows.bat
├── Start_macOS.command
└── run_linux.sh
```

---

by sctnx with love <3
