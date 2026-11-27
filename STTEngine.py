import io
import threading
import time

import speech_recognition as sr
from openai import OpenAI

from config import STT_BACKEND
from user_settings import get_secret


class STTEngine:
    def __init__(self, on_text_callback):
        self.on_text = on_text_callback
        self._running = False
        self._mic_enabled = True

        # Pick the speech-to-text service and read the user's own key.
        backend = STT_BACKEND.lower()
        if backend == "groq":
            key = get_secret("GROQ_API_KEY")
            base_url = "https://api.groq.com/openai/v1"
            self.model = "whisper-large-v3"
        elif backend == "openai":
            key = get_secret("OPENAI_API_KEY")
            base_url = None
            self.model = "whisper-1"
        else:
            raise ValueError(f"Unknown STT backend: {STT_BACKEND}")

        if not key:
            # The main window catches this and falls back to typing only.
            raise RuntimeError(
                f"No API key for speech recognition ({backend}). "
                "Add one with the API key button on the start screen."
            )

        self.client = OpenAI(api_key=key, base_url=base_url, timeout=20, max_retries=1)
        print(f"STT engine ready ({backend} Whisper)")

        # Microphone (raises if there is no microphone - the main window handles that too)
        self.recognizer = sr.Recognizer()
        self.microphone = sr.Microphone()

        # SIMPLE settings
        self.recognizer.energy_threshold = 400
        self.recognizer.pause_threshold = 0.8

        # Calibrate once
        try:
            with self.microphone as source:
                self.recognizer.adjust_for_ambient_noise(source, duration=1)
        except Exception as e:
            print(f"STT Calibration warning: {e}")

    def _listen_loop(self):
        """listening loop"""
        print("STT: Starting listening loop")

        while self._running:
            if not self._mic_enabled:
                time.sleep(0.1)
                continue

            try:
                with self.microphone as source:
                    audio = self.recognizer.listen(source, timeout=1, phrase_time_limit=4)

                if audio and self._mic_enabled:
                    self._process_audio(audio)

            except sr.WaitTimeoutError:
                continue
            except Exception as e:
                print(f"STT Listening error: {e}")
                time.sleep(0.1)

    def _process_audio(self, audio):
        """Speech-to-Text"""
        try:
            wav_data = io.BytesIO(audio.get_wav_data())
            wav_data.name = "speech.wav"

            transcript = self.client.audio.transcriptions.create(
                file=wav_data,
                model=self.model,
                language="en",
                temperature=0
            )

            text = transcript.text.strip()

            if len(text) > 2:
                print(f"STT Heard: {text}")
                self.on_text(text)

        except Exception as e:
            print(f"STT Processing error: {e}")

    def start_listening(self):
        """Start listening"""
        if self._running:
            return True

        self._running = True
        self._mic_enabled = True

        self._listening_thread = threading.Thread(target=self._listen_loop, daemon=True)
        self._listening_thread.start()

        print("STT: Listening STARTED")
        return True

    def stop_listening(self):
        """Stop completely"""
        print("STT: Stopping completely")
        self._running = False
        self._mic_enabled = False

    # === SIMPLE MICROPHONE CONTROL ===
    def disable_microphone(self):
        """TURN OFF MICROPHONE"""
        print("STT: MICROPHONE OFF")
        self._mic_enabled = False

    def enable_microphone(self):
        """TURN ON MICROPHONE"""
        print("STT: MICROPHONE ON")
        self._mic_enabled = True


def create_stt_engine(on_text_callback):
    return STTEngine(on_text_callback)
