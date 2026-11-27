# Goli – Virtual Robot Companion

Goli is a friendly virtual robot for Windows. You can talk to it by voice or text, and it answers out loud. It has different personalities and scenarios (friendly chat, tutor, coach, storyteller, science explorer and an **Edge Hill University** guide that reads information from the university website).

Built as an internship project. Author: **Mandana Bakhshi** – bakhshi.m2004@gmail.com

## Features

- Voice chat: speech-to-text (Groq Whisper) and spoken replies (Windows voice, "Hazel")
- Text chat powered by a Groq language model
- Face-tracking camera so Goli's eyes follow you (runs locally)
- Scenarios and personalities that change Goli's tone
- Edge Hill University scenario using information from edgehill.ac.uk
- Basic safety filter, with UK support numbers (Samaritans 116 123, 999) if someone mentions self-harm

## Requirements

- Windows 10 or 11
- Internet connection (the app talks to `https://api.groq.com`)
- Camera and microphone (the app still starts without a camera)
- A free Groq API key from https://console.groq.com

## Run the packaged app (no Python needed)

1. Download the Windows app: https://github.com/iamMandana/goli-virtual-robot/releases/tag/v1.0 
2. Unzip the **whole** `Goli` folder from `Goli.zip`. Do not run the exe from inside the zip.
3. Double-click `Goli.exe`.
4. On the start screen, click **API key**, paste your own Groq key and click **Save & test**.
5. Choose a personality and scenario, then start talking.

Each person uses their own key. The key is stored on that Windows account only (Windows Credential Manager, or `%APPDATA%\Goli\settings.json` as a fallback).

**Note:** the exe is not code-signed. Windows SmartScreen, Smart App Control or antivirus on a managed PC may warn about it or block it. It will need to be allowed by IT, or signed with the organisation's certificate.

## Run from source

```
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python main.py
```

Python 3.11 is recommended. PyAudio is needed for the microphone.

## Build the app yourself

```
python -m pip install pyinstaller
pyinstaller goli.spec --clean
```

The result is in `dist\Goli\`. Set `CONSOLE = False` in `goli.spec` for a release build. `installer.iss` is an Inno Setup script that builds a per-user installer (no admin rights needed) from that folder.

## What data leaves the computer

- Typed messages and the text of spoken messages are sent to Groq to get a reply.
- Recorded speech is sent to Groq for transcription.
- In the Edge Hill scenario, pages are fetched from edgehill.ac.uk.
- Camera images are processed on the computer and are not sent anywhere.

## Troubleshooting

- **No reply / "trouble connecting":** check the internet connection and that `api.groq.com` is not blocked.
- **Microphone not working:** make sure Windows allows desktop apps to use the microphone (Settings → Privacy & security → Microphone).
- **Anything else:** the log file is at `%APPDATA%\Goli\goli.log`.

## Project layout

- `goli.spec` – PyInstaller build settings
- `installer.iss` – Inno Setup installer script
- `requirements.txt` – Python packages
