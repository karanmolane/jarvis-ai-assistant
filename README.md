# J.A.R.V.I.S — Desktop AI Assistant

A Python-based desktop AI assistant inspired by Iron Man's J.A.R.V.I.S, featuring voice interaction, real-time information retrieval, and PC automation — all wrapped in a custom Tkinter GUI.

## Features

- **Conversational AI** — powered by Groq's Llama 3.3 70B API for natural language responses
- **Voice output** — text-to-speech via Windows SAPI (no external TTS dependencies)
- **Voice input** — speech recognition for hands-free commands
- **Clap-to-launch** — open the assistant with a clap, detected via live audio input
- **Long-term memory** — remembers summaries and topics from past sessions (stored locally as JSON)
- **Real-time info** — live weather, crypto prices, and RSS news headlines
- **PC control** — open applications, take screenshots, control volume, lock the PC
- **Secure config** — API key stored in the Windows Registry, never hardcoded in source

## Tech Stack

`Python` · `Tkinter` · `Groq API (Llama 3.3 70B)` · `SpeechRecognition` · `Windows SAPI` · `Windows Registry`

## How It Works

- `jarvis.py` — main application: GUI, command detection, AI conversation loop, real-time data fetching
- `clap_launcher.pyw` — background listener that launches JARVIS when it detects a clap
- `BUILD_JARVIS.bat` — packages the app for distribution
- `INSTALL_AUTOSTART.bat` — registers JARVIS to launch on Windows startup

## Setup

1. Install dependencies:
   ```bash
   pip install requests speechrecognition pyaudio
   ```
2. Run `jarvis.py`
3. On first launch, enter your [Groq API key](https://console.groq.com) — it's saved securely to the Windows Registry so you won't need to enter it again

## Notes

This project was built iteratively as a hands-on way to explore AI API integration, voice interfaces, and Windows system automation in Python.
