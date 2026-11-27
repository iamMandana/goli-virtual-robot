import win32com.client
import time
import pythoncom
import re
import threading
from PyQt6.QtCore import QObject, pyqtSignal, QTimer

class SpeechEngine(QObject):
    started_speaking = pyqtSignal()
    finished_speaking = pyqtSignal()
    
    def __init__(self):
        super().__init__()
        self.is_speaking = False
        self._stop_requested = False
        self._current_speech_thread = None
        self._speech_lock = threading.Lock()
        
        try:
            pythoncom.CoInitialize()
            self.engine = win32com.client.Dispatch("SAPI.SpVoice")
            
            # Set up event handling for async speech
            self._setup_async_events()
            self._setup_hazel_voice()
            print("TTS Engine Ready with Hazel (British accent) - ASYNC MODE")
        except Exception as e:
            print(f"TTS Failed: {e}")
            self.engine = None

    def _setup_async_events(self):
        """Setup SAPI for async operation with event handling"""
        try:
            # Set event interests for start and end events
            self.engine.EventInterests = 0x2 | 0x4  # SVEStartInputStream | SVEEndInputStream
            
            # Create event sink
            self.event_sink = win32com.client.WithEvents(self.engine, SpeechEventSink)
            self.event_sink.parent = self
            
        except Exception as e:
            print(f"Async setup warning: {e}")

    def _setup_hazel_voice(self):
        """Setup Hazel voice with British accent"""
        try:
            voices = self.engine.GetVoices()
            
            # Look for Hazel voice specifically
            hazel_voice = None
            for i in range(voices.Count):
                voice = voices.Item(i)
                description = voice.GetDescription()
                print(f"Available voice: {description}")
                if "Hazel" in description:
                    hazel_voice = voice
                    print(f"Found Hazel voice: {description}")
                    break
            
            if hazel_voice:
                self.engine.Voice = hazel_voice
            else:
                print("Hazel voice not found, using default voice")
            
            # Set default properties
            self.engine.Rate = 0  # Normal speed
            self.engine.Volume = 85
            
        except Exception as e:
            print(f"Voice setup warning: {e}")

    def _clean_text(self, text: str) -> str:
        """Remove emojis and non-speech characters"""
        if not text:
            return ""
        
        # Remove emojis and special characters
        emoji_pattern = re.compile(
            "["
            u"\U0001F600-\U0001F64F"  # emoticons
            u"\U0001F300-\U0001F5FF"  # symbols & pictographs
            u"\U0001F680-\U0001F6FF"  # transport & map symbols
            u"\U0001F1E0-\U0001F1FF"  # flags
            u"\U00002702-\U000027B0"  # dingbats
            u"\U000024C2-\U0001F251"  # enclosed characters
            "]+", flags=re.UNICODE
        )
        
        # Remove text-based emoticons
        emoticon_pattern = re.compile(r'[:;8xX][\'`\-]?[\)\(/\\\|DPpOo*]')
        
        # Remove other non-speech patterns
        clean_text = emoji_pattern.sub('', text)
        clean_text = emoticon_pattern.sub('', clean_text)
        
        # Remove any remaining special characters that aren't punctuation
        clean_text = re.sub(r'[^\w\s,.!?;:\'-]', '', clean_text)
        
        # Clean up extra whitespace
        clean_text = re.sub(r'\s+', ' ', clean_text).strip()
        
        return clean_text

    def speak(self, text: str):
        """Speak text asynchronously. Returns immediately - call it from the GUI thread."""
        if not text or not self.engine:
            return False

        clean_text = self._clean_text(text)
        if not clean_text:
            print("No text to speak after cleaning")
            return False

        try:
            with self._speech_lock:
                self.is_speaking = True
                self._stop_requested = False
            print(f"Hazel speaking: {clean_text[:60]}...")
            # 1 = speak asynchronously, 2 = purge anything still playing first
            self.engine.Speak(clean_text, 1 | 2)
            return True
        except Exception as e:
            print(f"Speak error: {e}")
            with self._speech_lock:
                self.is_speaking = False
            return False

    def stop_current_speech(self):
        """STOP SPEECH IMMEDIATELY"""
        print("SPEECHENGINE: STOPPING ASYNC SPEECH")
        
        try:
            if not hasattr(self, 'engine') or not self.engine:
                return False
            
            # Set stop flag
            with self._speech_lock:
                self._stop_requested = True
                self.is_speaking = False

            self.engine.Speak("", 2)
            
            print("Async speech stopped immediately")
            return True
            
        except Exception as e:
            print(f"Async stop error: {e}")
            return False

    def on_speech_started(self):
        """Called when speech actually starts"""
        print("Speech started event")
        self.started_speaking.emit()

    def on_speech_ended(self):
        """Called when speech actually ends"""
        print("Speech ended event")
        with self._speech_lock:
            self.is_speaking = False
            self._stop_requested = False
        self.finished_speaking.emit()

    def estimate_speech_duration(self, text):
        words_per_minute = 130
        words = text.split()
        word_count = len(words)
        duration_seconds = (word_count / words_per_minute) * 60
        punctuation_count = text.count('.') + text.count(',') + text.count('!') + text.count('?')
        duration_seconds += punctuation_count * 0.3
        
        if word_count <= 5:
            buffer = 1.5
        elif word_count <= 10:
            buffer = 2.0  
        else:
            buffer = 2.5
        
        duration_seconds += buffer
        duration_seconds = max(2.5, min(duration_seconds, 15.0))
        
        print(f"Estimated speech: {duration_seconds:.1f}s for {word_count} words '{text[:40]}...'")
        return duration_seconds

    def is_currently_speaking(self):
        return self.is_speaking
    
    def wait_until_finished(self, timeout=10):
        start_time = time.time()
        while self.is_currently_speaking():
            if time.time() - start_time > timeout:
                print("Speech wait timeout")
                break
            time.sleep(0.1)

    def shutdown(self):
        print("Shutting down speech engine...")
        self.stop_current_speech()
        
        if self._current_speech_thread and self._current_speech_thread.is_alive():
            self._current_speech_thread.join(timeout=1.0)
        
        print("Speech engine shutdown complete")

    def get_available_voices(self):
        voices = []
        try:
            if self.engine:
                for i in range(self.engine.GetVoices().Count):
                    voice = self.engine.GetVoices().Item(i)
                    voices.append(voice.GetDescription())
        except Exception as e:
            print(f"Error getting voices: {e}")
        return voices

    def set_voice(self, voice_name):
        try:
            voices = self.engine.GetVoices()
            for i in range(voices.Count):
                voice = voices.Item(i)
                if voice_name in voice.GetDescription():
                    self.engine.Voice = voice
                    print(f"Voice set to: {voice.GetDescription()}")
                    return True
            print(f"Voice '{voice_name}' not found")
            return False
        except Exception as e:
            print(f"Error setting voice: {e}")
            return False


class SpeechEventSink:
    """Event sink for SAPI speech events"""
    def __init__(self):
        self.parent = None
    
    def OnStartStream(self, StreamNumber, StreamPosition):
        """Called when speech starts"""
        if self.parent:
            self.parent.on_speech_started()
    
    def OnEndStream(self, StreamNumber, StreamPosition):
        """Called when speech ends"""
        if self.parent:
            self.parent.on_speech_ended()


# One shared voice for the whole app (every window used to create its own).
_shared_engine = None


def get_speech_engine():
    global _shared_engine
    if _shared_engine is None:
        _shared_engine = SpeechEngine()
    return _shared_engine
