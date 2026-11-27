import os
import time
import random
import threading
import re
import html
import cv2
from PyQt6.QtWidgets import (
    QWidget, QLabel, QPushButton, QLineEdit, QVBoxLayout, QHBoxLayout, 
    QTextEdit, QGridLayout, QProgressBar, QApplication, QSizePolicy, QDialog,
    QComboBox, QCheckBox, QDialogButtonBox, QMessageBox, QScrollArea
)
from PyQt6.QtGui import QPixmap, QImage, QPalette, QColor, QFont, QPainter, QPen, QBrush
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QRect

from AppState import AppState
from SpeechEngine import get_speech_engine
from STTEngine import STTEngine 
from FaceTracker import FaceTracker
from AIEngine import AIEngine

from config import (
    ASSET_PATH, CAMERA_INDEX, FACE_LOST_TIMEOUT_SEC, NO_FACE_LINE_COOLDOWN_SEC,
    REASK_NAME_INTERVAL_SEC, detect_emotion, extract_name,
    SCENARIO_BACKGROUNDS, SCENARIO_COLORS, SCENARIO_ROBOT_FOLDERS, ROBOT_EXPRESSIONS
)


# Define personality options if not in config
try:
    from virtual_robot.gui.config import PERSONALITY_OPTIONS, SCENARIO_OPTIONS
except ImportError:
    # Fallback definitions
    PERSONALITY_OPTIONS = [
        "Friendly", "Funny", "Serious", "Curious", 
        "Helpful", "Creative", "Encouraging", "Professional"
    ]
    SCENARIO_OPTIONS = [
        "Friendly Conversation", "Primary School Teacher", "High School Tutor",
        "Gym Coach", "Story Teller", "Science Explorer", "Edge Hill University"
    ]
    print("Using fallback personality and scenario options")

class SettingsDialog(QDialog):
    def __init__(self, parent=None, current_scenario="", current_personalities=None):
        super().__init__(parent)
        self.current_scenario = current_scenario
        self.current_personalities = current_personalities or []
        self.setWindowTitle("Goli Settings")
        self.setFixedSize(1200, 900)
        self.setWindowModality(Qt.WindowModality.ApplicationModal)
        
        # Initialize speech for feedback
        try:
            self.speech = get_speech_engine()
        except:
            self.speech = None
            
        self.last_speech_time = 0
        self.speech_cooldown = 2.0
        
        self._init_ui()
        self.center_on_screen()

    def closeEvent(self, event):
        """Stop any speech when settings dialog is closed"""
        if hasattr(self, 'speech') and self.speech:
            try:
                self.speech.stop_current_speech()
                print("Settings dialog: Stopped speech on close")
            except Exception as e:
                print(f"Settings close speech stop error: {e}")
        event.accept()

    def reject(self):
        """Stop speech when cancel is clicked"""
        if hasattr(self, 'speech') and self.speech:
            try:
                self.speech.stop_current_speech()
                print("Settings dialog: Stopped speech on cancel")
            except Exception as e:
                print(f"Settings cancel speech stop error: {e}")
        super().reject()

    def accept(self):
        """Apply settings and update AI engine"""
        # Stop any current speech
        if hasattr(self, 'speech') and self.speech:
            try:
                self.speech.stop_current_speech()
                print("Settings dialog: Stopped speech on apply")
            except Exception as e:
                print(f"Settings apply speech stop error: {e}")
        
        # Get the selected settings
        scenario = self.scenario_combo.currentText()
        personalities = ["Friendly"]  # Friendly is always on
        personalities.extend([p for p, check in self.personality_checks.items() if check.isChecked()])
        
        # Store the selected settings for the parent to retrieve
        self.selected_scenario = scenario
        self.selected_personalities = personalities
        
        # Try to update the AI engine if we can access it
        try:
            # Get the parent window (MainInteractionWindow)
            parent = self.parent()
            if parent and hasattr(parent, 'ai'):
                print(f"Updating AI engine scenario to: {scenario}")
                parent.ai.set_scenario(scenario)
                print(f"AI engine scenario updated in SettingsDialog")
        except Exception as e:
            print(f"Could not update AI engine in SettingsDialog: {e}")
        
        super().accept()
        
    def center_on_screen(self):
        """Center the dialog on screen"""
        screen_geometry = self.screen().geometry()
        x = (screen_geometry.width() - self.width()) // 2
        y = (screen_geometry.height() - self.height()) // 2
        self.move(x, y)

    def _init_ui(self):
        # Set background to match personality window
        palette = QPalette()
        palette.setColor(QPalette.ColorRole.Window, QColor("#9CADCE"))
        self.setPalette(palette)
        self.setAutoFillBackground(True)

        main_layout = QVBoxLayout()
        main_layout.setSpacing(15)  
        main_layout.setContentsMargins(25, 25, 25, 25)  

        # Title 
        title = QLabel("Goli Settings & Personality")
        title.setFont(QFont("Comic Sans MS", 30, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        title.setStyleSheet("color: #534B62; margin-bottom: 15px;")
        main_layout.addWidget(title)

        # Scenario selection section 
        scenario_section = QLabel("Choose Your Scenario:")
        scenario_section.setFont(QFont("Comic Sans MS", 20, QFont.Weight.Bold))  
        scenario_section.setStyleSheet("color: #2E4057; background-color: rgba(255, 255, 255, 0.7); padding: 8px; border-radius: 8px; margin-top: 15px;")
        main_layout.addWidget(scenario_section)
        
        self.scenario_combo = QComboBox()
        self.scenario_combo.addItems(SCENARIO_OPTIONS)
        if self.current_scenario in SCENARIO_OPTIONS:
            self.scenario_combo.setCurrentText(self.current_scenario)
        
        self.scenario_combo.setFont(QFont("Comic Sans MS", 18)) 
        self.scenario_combo.setStyleSheet("""
            QComboBox {
                background-color: #D4AFB9;
                color: #534B62;
                border-radius: 12px;
                padding: 10px 15px;
                border: 2px solid #D1CFE2;
                font-weight: bold;
                min-width: 250px;
                font-size: 18px;
            }
            QComboBox::drop-down {
                border: none;
                width: 30px;
            }
            QComboBox::down-arrow {
                image: none;
                border-left: 6px solid transparent;
                border-right: 6px solid transparent;
                border-top: 6px solid #534B62;
                width: 0px;
                height: 0px;
            }
            QComboBox QAbstractItemView {
                background-color: #D4AFB9;
                border: 2px solid #D1CFE2;
                border-radius: 8px;
                selection-background-color: #D1CFE2;
                font-family: Comic Sans MS;
                font-size: 18px;
                color: #534B62;
            }
        """)
        
        self.scenario_combo.currentTextChanged.connect(self._on_scenario_change)
        main_layout.addWidget(self.scenario_combo, alignment=Qt.AlignmentFlag.AlignHCenter)

        # Personality selection section 
        personality_section = QLabel("Select Personality Traits:")
        personality_section.setFont(QFont("Comic Sans MS", 20, QFont.Weight.Bold))  
        personality_section.setStyleSheet("color: #2E4057; background-color: rgba(255, 255, 255, 0.7); padding: 8px; border-radius: 8px; margin-top: 15px;")
        main_layout.addWidget(personality_section)

        desc = QLabel("Goli is always friendly! You can add more traits:")
        desc.setFont(QFont("Comic Sans MS", 18))  
        desc.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        desc.setStyleSheet("color: #2E4057; margin-bottom: 10px;")
        main_layout.addWidget(desc)

        # Personality checkboxes in a more compact grid
        personality_container = QWidget()
        personality_layout = QVBoxLayout(personality_container)
        personality_layout.setSpacing(8)
        personality_layout.setContentsMargins(15, 15, 15, 15)

        # Friendly is always on 
        friendly_label = QLabel("Friendly (always on)")
        friendly_label.setFont(QFont("Comic Sans MS", 18))  
        friendly_label.setStyleSheet("color: #2E4057; background-color: #D1CFE2; padding: 10px; border-radius: 10px; border: 2px solid #534B62; margin-bottom: 10px;")
        friendly_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        personality_layout.addWidget(friendly_label)

        # Create a grid for personality checkboxes with more columns
        personality_grid = QGridLayout()
        personality_grid.setSpacing(10)
        personality_grid.setContentsMargins(10, 10, 10, 10)

        self.personality_checks = {}
        
        personality_styles = {
            "Funny": "#D4AFB9",    # Gold
            "Curious": "#D4AFB9",  # Purple
            "Serious": "#D4AFB9",  # Steel Blue
            "Helpful": "#D4AFB9",  # Lime Green
            "Creative": "#D4AFB9", # Hot Pink
            "Encouraging": "#D4AFB9", # Orange
            "Professional": "#D4AFB9" # Slate Gray
        }
        
        # Arrange in 4 columns for better space usage
        row, col = 0, 0
        max_columns = 4
        
        for i, personality in enumerate(PERSONALITY_OPTIONS):
            if personality == "Friendly":
                continue
                
            checkbox = QCheckBox(f"{personality}")
            checkbox.setChecked(personality in self.current_personalities)
            checkbox.setFont(QFont("Comic Sans MS", 18, QFont.Weight.Bold))  
            
            # Colorful styling based on personality 
            color = personality_styles.get(personality, "#D4AFB9")
            checkbox.setStyleSheet(f"""
                QCheckBox {{
                    color: #2E4057;
                    background-color: {color};
                    padding: 6px 12px;
                    border-radius: 6px;
                    border: 2px solid #D1CFE2;
                    min-width: 140px;
                    max-width: 140px;
                    font-size: 17px;
                }}
                QCheckBox::indicator {{
                    width: 16px;
                    height: 20px;
                    border-radius: 4px;
                    border: 2px solid #534B62;
                    background-color: white;
                }}
                QCheckBox::indicator:checked {{
                    background-color: #534B62;
                    border: 2px solid #534B62;
                }}
                QCheckBox::indicator:checked:hover {{
                    background-color: #3A2D40;
                }}
                QCheckBox:hover {{
                    background-color: #D1CFE2;
                    border: 2px solid #534B62;
                }}
            """)
            
            checkbox.stateChanged.connect(lambda state, p=personality: self._on_personality_toggle(p, state))
            self.personality_checks[personality] = checkbox
            personality_grid.addWidget(checkbox, row, col)
            
            col += 1
            if col >= max_columns:
                col = 0
                row += 1

        personality_layout.addLayout(personality_grid)
        personality_layout.addStretch()

        personality_container.setStyleSheet("""
            background-color: rgba(255, 255, 255, 0.8);
            border: 2px solid #534B62;
            border-radius: 12px;
        """)
        personality_container.setFixedHeight(220)
        main_layout.addWidget(personality_container)

        # Current selection display 
        current_display = QLabel(f"Current: {self.current_scenario} | {', '.join(self.current_personalities)}")
        current_display.setFont(QFont("Comic Sans MS", 18))  
        current_display.setStyleSheet("""
            background: rgba(255, 255, 255, 0.9);
            border-radius: 8px;
            padding: 10px;
            color: #2E4057;
            font-style: italic;
            border: 2px solid #534B62;
            margin-top: 10px;
        """)
        current_display.setWordWrap(True)
        current_display.setAlignment(Qt.AlignmentFlag.AlignCenter)
        main_layout.addWidget(current_display)

        # Buttons
        button_layout = QHBoxLayout()
        
        cancel_btn = QPushButton("Cancel")
        cancel_btn.setFont(QFont("Comic Sans MS", 20, QFont.Weight.Bold)) 
        cancel_btn.setStyleSheet("""
            QPushButton {
                background-color: #D4AFB9;
                color: #534B62;
                border-radius: 12px;
                padding: 15px 30px;
                min-width: 140px;
                min-height: 50px;
                font-weight: bold;
                border: 3px solid #D1CFE2;
                font-size: 18px;
            }
            QPushButton:hover {
                background-color: #D1CFE2;
                border: 3px solid #534B62;
            }
        """)
        cancel_btn.clicked.connect(self.reject)
        
        self.apply_btn = QPushButton("Apply Settings")
        self.apply_btn.setFont(QFont("Comic Sans MS", 18, QFont.Weight.Bold))
        self.apply_btn.setStyleSheet("""
            QPushButton {
                background-color: #534B62;
                color: white;
                border-radius: 12px;
                padding: 15px 30px;
                min-width: 170px;
                min-height: 50px;
                font-weight: bold;
                font-size: 18px;
                border: 3px solid #D1CFE2;
            }
            QPushButton:hover {
                background-color: #3A2D40;
                border: 3px solid #534B62;
            }
        """)
        self.apply_btn.clicked.connect(self.accept)
        
        button_layout.addStretch()
        button_layout.addWidget(cancel_btn)
        button_layout.addWidget(self.apply_btn)
        button_layout.addStretch()
        
        main_layout.addLayout(button_layout)
        self.setLayout(main_layout)

    def _on_personality_toggle(self, personality, state):
        """Handle personality toggle with speech feedback"""
        import time
        
        # Rate limit speech to prevent spam
        current_time = time.time()
        if current_time - self.last_speech_time >= self.speech_cooldown:
            self.last_speech_time = current_time
            self._say_personality_comment(personality, bool(state))

    def _on_scenario_change(self, new_scenario):
        """Handle scenario change with speech feedback"""
        import time
        
        # Rate limit speech
        current_time = time.time()
        if current_time - self.last_speech_time >= self.speech_cooldown:
            self.last_speech_time = current_time
            self._say_scenario_comment(new_scenario)

    def _say_personality_comment(self, personality, enabled):
        """Say something about the personality change"""
        if not self.speech:
            return
            
        if self.speech:
            self.speech.stop_current_speech()
        
        comments = {
            "Funny": {
                True: "Get ready for some jokes!",
                False: "No more funny business!"
            },
            "Curious": {
                True: "I'll be curious like a robotic cat!",
                False: "I'll try to be less nosy!"
            },
            "Serious": {
                True: "Serious mode activated!",
                False: "Time to lighten up!"
            },
            "Helpful": {
                True: "Ready to help with anything!",
                False: "Taking a break from helping!"
            },
            "Creative": {
                True: "Let's get creative!",
                False: "Back to straightforward thinking!"
            },
            "Encouraging": {
                True: "I'll be more encouraging!",
                False: "Less encouragement from me!"
            },
            "Professional": {
                True: "Professional mode engaged!",
                False: "Casual mode activated!"
            }
        }
        
        comment = comments.get(personality, {}).get(enabled, "Interesting choice!")
        
        try:
            self.speech.speak(comment)
        except Exception as e:
            print(f"Settings comment speech error: {e}")

    def _say_scenario_comment(self, scenario):
        """Say something about the scenario change"""
        if not self.speech:
            return
            
        if self.speech:
            self.speech.stop_current_speech()
        
        comments = {
            "Friendly Conversation": "Ready for a friendly chat!",
            "Primary School Teacher": "Time to teach some young minds!",
            "High School Tutor": "Let's tackle some advanced topics!",
            "Gym Coach": "Time to get fit and motivated!",
            "Story Teller": "Gather around for story time!",
            "Science Explorer": "Let's explore scientific mysteries!",
            "Edge Hill University": "Ready to talk computer science at Edge Hill!"
        }
        
        comment = comments.get(scenario, "New scenario selected!")
        
        try:
            self.speech.speak(comment)
        except Exception as e:
            print(f"Scenario comment speech error: {e}")

    def get_selected_settings(self):
        """Return the selected settings"""
        # Return stored values if they exist, otherwise get from UI
        if hasattr(self, 'selected_scenario') and hasattr(self, 'selected_personalities'):
            return self.selected_scenario, self.selected_personalities
        
        # Fallback to UI values
        scenario = self.scenario_combo.currentText()
        personalities = ["Friendly"]  # Friendly is always on
        personalities.extend([p for p, check in self.personality_checks.items() if check.isChecked()])
        return scenario, personalities

class MainInteractionWindow(QWidget):
    stt_text_signal = pyqtSignal(str)
    ai_reply_signal = pyqtSignal(str, str)
    status_signal = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.app_state = AppState()
        self.setWindowTitle("Talk with Goli")
        self.setFixedSize(2050, 1100)

        # Initialize components
        self.speech = get_speech_engine()
        self.ai = AIEngine(lambda: self.app_state.user_name)
        self.app_state.ai_engine = self.ai 

        print(f"Stored AI engine reference in AppState: {self.app_state.ai_engine is not None}")

        self.ai.start_session(self.app_state.personalities, self.app_state.scenario)
        self.ai.set_scenario(self.app_state.scenario)


        self._mic_manually_disabled = False # For when the mic turned off manually by user.
        self.mic_enabled = False  # Start with mic OFF

        # Initialize STT with proper callback
        try:
            from STTEngine import create_stt_engine
            self.stt = create_stt_engine(on_text_callback=self._on_stt_text)
            print("STT engine initialized with OpenAI Whisper")
        except Exception as e:
            print(f"STT initialization failed: {e}")
            self.stt = None
                
        # Initialize centralized mic control
        self._init_mic_control()
        
        # Connect signals
        self.stt_text_signal.connect(self.handle_user_text)
        self.ai_reply_signal.connect(self._on_ai_reply)
        self.status_signal.connect(self._update_status)
        
        # Rate limiting for AI responses
        self.last_ai_response_time = 0
        self.min_response_interval = 2.0

        self.face_tracker = FaceTracker()
        self._init_ui()
        self._init_camera()
        self._init_idle_animation()

        self.name_reask_timer = QTimer(self)
        self.name_reask_timer.setSingleShot(True)
        self.name_reask_timer.timeout.connect(self._reask_name)

        self.speech_queue = []
        self.is_speaking = False
        self.mic_enabled = True

        # Start STT if available
        if hasattr(self, 'stt') and self.stt is not None:
            if hasattr(self.stt, 'start_listening'):
                if self.stt.start_listening():
                    self._update_status("Speech recognition ready")
                else:
                    self._update_status("Type to chat - speech recognition not available")
            else:
                self._update_status("Type to chat - STT not available")
        else:
            self._update_status("Type to chat - STT not available")


    def _start_mic_enable_process(self):
        """Start the microphone enable process after a small delay"""
        if hasattr(self, 'stt') and self.stt is not None and self.mic_enabled:
            # Get the last spoken text to estimate duration
            if hasattr(self, '_last_spoken_text') and self._last_spoken_text:
                duration = self._estimate_speech_duration_safe(self._last_spoken_text)
            else:
                duration = 4.0  # Conservative default
            
            print(f"Waiting {duration:.1f} seconds before turning mic on...")
            
            # Show countdown
            self._start_countdown(duration)
            
            # Schedule microphone enable after estimated speech duration
            QTimer.singleShot(int(duration * 1000), self._actually_enable_mic)

    def _estimate_speech_duration_safe(self, text):
        """MORE CONSERVATIVE speech duration estimation"""
        if not text:
            return 5.0  # Increased from 4.0
        
        # Count words and characters
        words = text.split()
        word_count = len(words)
        char_count = len(text)
        
        # MORE CONSERVATIVE speaking rates for TTS:
        # - TTS typically speaks slower than humans for clarity
        # - British accent (Hazel) tends to be slightly slower
        base_words_per_minute = 110  # Reduced from 120 for more conservative estimate
        
        # Base calculation
        base_duration = (word_count / base_words_per_minute) * 60
        
        # Analyze punctuation for pauses
        sentence_enders = text.count('.') + text.count('!') + text.count('?')
        commas = text.count(',')
        other_pauses = text.count(';') + text.count(':')
        
        # MORE CONSERVATIVE pause timing for TTS
        punctuation_time = (sentence_enders * 1.8) + (commas * 1.0) + (other_pauses * 1.2)  # Increased pauses
        
        # Complexity factors
        avg_word_length = char_count / max(1, word_count)
        
        # Technical/long words slow down speech
        long_words = sum(1 for word in words if len(word) > 8)
        complexity_factor = 1.0 + (long_words * 0.04)  # Increased from 0.03
        
        # Sentence complexity
        sentences = [s for s in text.replace('!', '.').replace('?', '.').split('.') if s.strip()]
        if sentences:
            avg_sentence_length = word_count / len(sentences)
            if avg_sentence_length > 15:
                complexity_factor *= 1.25  # Increased from 1.2
            elif avg_sentence_length > 10:
                complexity_factor *= 1.15  # Increased from 1.1
        
        # Content type detection
        technical_terms = ['university', 'computer', 'science', 'program', 'algorithm', 
                        'software', 'hardware', 'technology', 'system', 'development',
                        'artificial', 'intelligence', 'machine', 'learning', 'data',
                        'analysis', 'programming', 'computing', 'network', 'security']
        tech_density = sum(1 for word in words if word.lower() in technical_terms) / max(1, word_count)
        if tech_density > 0.1:
            complexity_factor *= 1.2  # Increased from 1.15
        
        # Calculate total duration
        total_duration = (base_duration + punctuation_time) * complexity_factor
        
        # MORE CONSERVATIVE SAFETY BUFFER
        if word_count <= 5:
            buffer = 3.5  # Increased from 2.5
        elif word_count <= 10:
            buffer = 4.0  # Increased from 3.0
        elif word_count <= 20:
            buffer = 5.0  # Increased from 4.0
        elif word_count <= 30:
            buffer = 6.0  # Increased from 5.0
        else:
            buffer = 7.0  # Increased from 6.0
        
        total_duration += buffer
        
        # MORE CONSERVATIVE BOUNDS
        total_duration = max(5.0, min(total_duration, 35.0))  # Increased min from 4.0 to 5.0, max from 30.0 to 35.0
        
        print(f"   CONSERVATIVE ESTIMATION: {total_duration:.1f}s for {word_count} words")
        print(f"   Base: {base_duration:.1f}s, Punctuation: {punctuation_time:.1f}s")
        print(f"   Complexity: {complexity_factor:.2f}, Buffer: {buffer:.1f}s")
        
        return total_duration

    def _toggle_microphone(self):
        """Manual microphone toggle - ONLY ALLOW when system has re-enabled mic"""
        # PREVENT toggle until system has automatically re-enabled the microphone
        if (self.is_speaking or 
            (hasattr(self, '_mic_enable_timer') and self._mic_enable_timer.isActive()) or
            (hasattr(self, '_mic_fallback_timer') and self._mic_fallback_timer.isActive())):
            
            self._update_status("Wait for Goli to finish speaking before toggling mic")
            print("Mic toggle blocked - Wait for auto-reenable")
            
            # Visual feedback
            original_style = self.mic_toggle_btn.styleSheet()
            self.mic_toggle_btn.setStyleSheet("""
                QPushButton {
                    background-color: #FF6B6B;
                    color: white;
                    border-radius: 8px;
                    padding: 8px 15px;
                    font-weight: bold;
                    font-size: 18px;
                    min-width: 14px;
                }
            """)
            QTimer.singleShot(300, lambda: self.mic_toggle_btn.setStyleSheet(original_style))
            return
            
        # Only allow manual toggling when system has finished its automatic process
        if not hasattr(self, 'stt') or self.stt is None:
            return
            
        if self.mic_enabled:
            # Turn OFF - SET MANUAL DISABLE FLAG
            self.stt.disable_microphone()
            self.mic_enabled = False
            self._mic_manually_disabled = True
            self.mic_toggle_btn.setText("Mic: OFF")
            self._update_mic_indicator(False)
            print("MICROPHONE MANUALLY OFF - WILL NOT AUTO-REENABLE")
        else:
            # Turn ON - CLEAR MANUAL DISABLE FLAG  
            self.stt.enable_microphone()
            self.mic_enabled = True
            self._mic_manually_disabled = False
            self.mic_toggle_btn.setText("Mic: ON")
            self._update_mic_indicator(True)
            print("MICROPHONE MANUALLY ON")

    def _start_countdown(self, duration):
        """Show a countdown until microphone turns back on"""
        self.countdown_remaining = int(duration)
        
        # Show amber/yellow during countdown
        self.mic_status_indicator.setStyleSheet("""
            background-color: #FFA500;  /* Amber */
            border-radius: 15px;
            border: 2px solid #534B62;
        """)
        self.mic_status_label.setText(f"IN {self.countdown_remaining}")
        self.mic_status_indicator.setToolTip(f"Microphone turning on in {self.countdown_remaining} seconds")
        
        # Update countdown every second
        if hasattr(self, 'countdown_timer') and self.countdown_timer.isActive():
            self.countdown_timer.stop()
        
        self.countdown_timer = QTimer(self)
        self.countdown_timer.timeout.connect(self._update_countdown)
        self.countdown_timer.start(1000)

    def _update_countdown(self):
        """Update the countdown display"""
        if hasattr(self, 'countdown_remaining'):
            self.countdown_remaining -= 1
            
            if self.countdown_remaining > 0:
                # Update countdown text
                self.mic_status_label.setText(f"IN {self.countdown_remaining}")
                self.mic_status_indicator.setToolTip(f"Microphone turning on in {self.countdown_remaining} seconds")
            else:
                # Countdown finished, stop timer
                if hasattr(self, 'countdown_timer'):
                    self.countdown_timer.stop()
                # Visual indicator will be updated by _actually_enable_mic
                    
    def _init_ui(self):
        self._set_background(self.app_state.scenario)

        main_layout = QGridLayout()
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(0)
        self.setLayout(main_layout)

        # COMMAND BUTTONS PANEL - Top Center
        self.command_panel = QWidget(self)
        self.command_panel.setGeometry(QRect(625, 20, 800, 60))
        
        command_layout = QHBoxLayout(self.command_panel)
        command_layout.setContentsMargins(10, 5, 10, 5)
        command_layout.setSpacing(15)

        # Command buttons
        self.stop_speech_btn = QPushButton("Stop Speech")
        self.restart_btn = QPushButton("Restart Session")
        self.mic_toggle_btn = QPushButton("Mic: OFF")
        self.speech_toggle_btn = QPushButton("Speech: ON")
        self.settings_btn = QPushButton("Settings")
        
        # Style command buttons
        command_style = """
            QPushButton {
                background-color: #534B62;
                color: white;
                border-radius: 8px;
                padding: 8px 15px;
                font-weight: bold;
                font-size: 18px;
                min-width: 14px;
            }
            QPushButton:hover {
                background-color: #D4AFB9;
                color: #534B62;
            }
            QPushButton:pressed {
                background-color: #3A2D40;
            }
        """
        
        # Special style for stop speech button
        stop_speech_style = """
            QPushButton {
                background-color: #FF6B6B;
                color: white;
                border-radius: 8px;
                padding: 8px 15px;
                font-weight: bold;
                font-size: 18px;
                min-width: 14px;
            }
            QPushButton:hover {
                background-color: #FF8E8E;
            }
            QPushButton:pressed {
                background-color: #E55A5A;
            }
        """
        
        self.stop_speech_btn.setStyleSheet(stop_speech_style)
        self.restart_btn.setStyleSheet(command_style)
        self.mic_toggle_btn.setStyleSheet(command_style)
        self.speech_toggle_btn.setStyleSheet(command_style)
        self.settings_btn.setStyleSheet(command_style)
        
        # Connect command buttons
        self.stop_speech_btn.clicked.connect(self.stop_speech)
        self.restart_btn.clicked.connect(self._restart_session)
        self.mic_toggle_btn.clicked.connect(self._toggle_microphone)
        self.speech_toggle_btn.clicked.connect(self._toggle_speech)
        self.settings_btn.clicked.connect(self._open_settings)

        mic_indicator_container = QWidget()
        mic_indicator_layout = QVBoxLayout(mic_indicator_container)
        mic_indicator_layout.setContentsMargins(0, 0, 0, 0)
        mic_indicator_layout.setSpacing(2)
        mic_indicator_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Microphone indicator circle
        self.mic_status_indicator = QLabel()
        self.mic_status_indicator.setFixedSize(30, 30)
        self.mic_status_indicator.setStyleSheet("""
            background-color: #4CAF50;  /* Start with green (mic on) */
            border-radius: 15px;
            border: 2px solid #534B62;
        """)
        self.mic_status_indicator.setToolTip("Microphone Status: ON - Ready to listen")

        # Mic status label
        self.mic_status_label = QLabel("MIC ON")
        self.mic_status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.mic_status_label.setStyleSheet("""
            color: #534B62;
            font-weight: bold;
            font-size: 11px;
            background: transparent;
        """)

        mic_indicator_layout.addWidget(self.mic_status_indicator)
        mic_indicator_layout.addWidget(self.mic_status_label)

        # Add all widgets to command layout
        command_layout.addWidget(self.stop_speech_btn)
        command_layout.addWidget(self.restart_btn)
        command_layout.addWidget(self.mic_toggle_btn)
        command_layout.addWidget(self.speech_toggle_btn)
        command_layout.addWidget(self.settings_btn)
        command_layout.addSpacing(20)  # Add some space before indicator
        command_layout.addWidget(mic_indicator_container)
        command_layout.addStretch()


        # SCENARIO BUTTONS - Center Bottom
        self.scenario_buttons_panel = QWidget(self)
        self.scenario_buttons_panel.setGeometry(QRect(624, 950, 800, 150))
        
        buttons_layout = QHBoxLayout(self.scenario_buttons_panel)
        buttons_layout.setContentsMargins(20, 10, 20, 10)
        buttons_layout.setSpacing(20)
        
        # Create scenario-specific buttons
        self._create_scenario_buttons()
        
        buttons_layout.addStretch()
        buttons_layout.addWidget(self.button1)
        buttons_layout.addWidget(self.button2)
        buttons_layout.addWidget(self.button3)
        buttons_layout.addStretch()

        # Robot face - left side
        self.robot_label = QLabel()
        self.robot_label.setFixedSize(500, 500)
        self.robot_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.robot_label.setScaledContents(True)

        # Load scenario-specific robot expressions
        self._load_scenario_expressions(self.app_state.scenario)
        self._show_expression("neutral")

        main_layout.addWidget(
            self.robot_label,
            0, 0, 3, 1,
            alignment=Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignHCenter,
        )

        # Camera (top-right)
        self.camera_label = QLabel(self)
        self.camera_label.setGeometry(QRect(1572, 50, 420, 302))
        self.camera_label.setStyleSheet("""
            border: 2px solid #534B62;
            background: black;
            border-radius: 10px;
        """)
        self.camera_label.setScaledContents(True)

        # Chat panel (inside purple bubble)
        self.chat_panel = QWidget(self)
        self.chat_panel.setGeometry(1572, 435, 420, 600)

        chat_layout = QVBoxLayout(self.chat_panel)
        chat_layout.setContentsMargins(15, 15, 15, 15)
        chat_layout.setSpacing(10)

        self.toggle_chat_btn = QPushButton("Hide Chat")
        self.toggle_chat_btn.setStyleSheet("""
            QPushButton {
                background-color: #534B62;
                color: white;
                border-radius: 8px;
                padding: 5px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #3A2D40;
            }
        """)
        self.toggle_chat_btn.clicked.connect(self._toggle_chat)

        self.chat_display = QTextEdit()
        self.chat_display.setReadOnly(True)
        self.chat_display.setStyleSheet("""
            background-color: rgba(255, 255, 255, 0.95);
            padding: 10px;
            border-radius: 8px;
            border: 1px solid #534B62;
            color: #2E4057;
            font-family: Comic Sans MS;
            font-size: 14px;
        """)

        self.input_line = QLineEdit()
        self.input_line.setPlaceholderText("Type to talk if mic/STT is unavailable…")
        self.input_line.setStyleSheet("""
            padding: 8px;
            border: 1px solid #534B62;
            border-radius: 8px;
            background-color: white;
            color: #2E4057;
        """)

        self.send_btn = QPushButton("Send")
        self.send_btn.clicked.connect(self._send_typed)
        self.send_btn.setStyleSheet("""
            padding: 8px;
            background-color: #534B62;
            color: white;
            border-radius: 8px;
            font-weight: bold;
        """)

        chat_layout.addWidget(self.toggle_chat_btn)
        chat_layout.addWidget(self.chat_display)
        chat_layout.addWidget(self.input_line)
        chat_layout.addWidget(self.send_btn)

        # Info panel (bottom-left bubble)
        self.info_panel = QWidget(self)
        self.info_panel.setGeometry(60, 860, 350, 150)

        info_layout = QVBoxLayout(self.info_panel)
        info_layout.setContentsMargins(10, 10, 10, 10)
        info_layout.setSpacing(5)

        self.mode_display = QLabel(self._mode_text())
        self.mode_display.setFont(QFont("Comic Sans MS", 14))
        self.mode_display.setStyleSheet("color: #2E4057; background: transparent;")
        self.mode_display.setWordWrap(True)

        # Initialize status_label properly
        self.status_label = QLabel("Ready to chat!", self)
        self.status_label.setFont(QFont("Comic Sans MS", 13, QFont.Weight.Bold))
        self.status_label.setStyleSheet("color: #2E4057; background: transparent;")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignLeft)

        info_layout.addWidget(self.mode_display)
        info_layout.addWidget(self.status_label)
        info_layout.addStretch()

        # Back button
        self.back_btn = QPushButton("← Home", self)
        self.back_btn.setGeometry(QRect(30, 30, 100, 40))
        self.back_btn.clicked.connect(self._go_home)
        self.back_btn.setStyleSheet("""
            QPushButton {
                background-color: #534B62;
                color: white;
                border-radius: 10px;
                padding: 8px;
                font-weight: bold;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #3A2D40;
            }
        """)

        # Initial greeting
        self._add_goli("Welcome! I'm Goli, your virtual companion.")

    def _init_mic_control(self):
        """Initialize centralized microphone control"""
        # Safety net: moves the speech queue on if the engine never says it finished
        self._speech_watchdog = QTimer(self)
        self._speech_watchdog.setSingleShot(True)
        self._speech_watchdog.timeout.connect(self._on_tts_finished)

        # Single timer for mic enable
        self._mic_enable_timer = QTimer(self)
        self._mic_enable_timer.setSingleShot(True)
        self._mic_enable_timer.timeout.connect(self._actually_enable_mic)
        
        # Fallback timer (last resort)
        self._mic_fallback_timer = QTimer(self)
        self._mic_fallback_timer.setSingleShot(True)
        self._mic_fallback_timer.timeout.connect(self._force_enable_microphone)
        
        # Connect TTS signals
        if hasattr(self.speech, 'started_speaking'):
            self.speech.started_speaking.connect(self._on_tts_started)
        if hasattr(self.speech, 'finished_speaking'):
            self.speech.finished_speaking.connect(self._on_tts_finished)
        
        print("✓ Centralized mic control initialized")

    def _on_tts_started(self):
        """Handle TTS start - IMMEDIATELY disable mic and schedule enable"""
        print("TTS STARTED → Disabling mic and scheduling enable")
        
        # Cancel any pending enable operations
        self._mic_enable_timer.stop()
        self._mic_fallback_timer.stop()
        
        # Immediately disable microphone
        if hasattr(self, 'stt') and self.stt is not None:
            self.stt.disable_microphone()
        
        # Update visual indicator
        self._update_mic_indicator(False)
        
        # Store the start time for debugging
        self._tts_start_time = time.time()
        
        # Schedule mic enable based on MORE CONSERVATIVE speech duration
        if hasattr(self, '_last_spoken_text') and self._last_spoken_text:
            duration = self._estimate_speech_duration_safe(self._last_spoken_text)
            safety_buffer = 3.0  # Increased from 2.0 for more safety
            enable_delay = int((duration + safety_buffer) * 1000)
            
            # MORE CONSERVATIVE bounds
            enable_delay = min(max(enable_delay, 5000), 35000)  # Increased min from 4000 to 5000, max from 25000 to 35000
            
            print(f"CONSERVATIVE mic enable in {enable_delay}ms for '{self._last_spoken_text[:30]}...'")
            self._mic_enable_timer.start(enable_delay)
            
            # Set up fallback (longer timeout)
            fallback_delay = min(enable_delay + 5000, 40000)  # Increased from 30000 to 40000 max
            self._mic_fallback_timer.start(fallback_delay)
            print(f"CONSERVATIVE fallback mic enable in {fallback_delay}ms")

    def _on_tts_finished(self):
        """Handle TTS finished - enable mic immediately with verification"""
        current_time = time.time()
        tts_duration = current_time - getattr(self, '_tts_start_time', current_time)
        print(f"TTS FINISHED → TTS took {tts_duration:.1f}s, enabling mic")
        
        self._on_speech_finished()

        # Cancel scheduled timers since we're enabling now
        self._mic_enable_timer.stop()
        self._mic_fallback_timer.stop()
        
        # Small delay to ensure speech is truly finished and avoid race conditions
        QTimer.singleShot(300, self._verify_and_enable_mic)

    def _verify_and_enable_mic(self):
        """Verify conditions before enabling microphone - RESPECT MANUAL STATE"""
        try:
            # Double-check that we're not currently speaking
            if hasattr(self.speech, 'is_speaking') and self.speech.is_speaking:
                print("TTS still speaking - delaying mic enable")
                # Reschedule enable
                QTimer.singleShot(500, self._verify_and_enable_mic)
                return
                
            # NEW: Check if microphone was manually disabled - DON'T auto-enable if so
            if self._mic_manually_disabled:
                print("Mic manually disabled - skipping auto-enable")
                return
                
            # Only enable if mic should be enabled and speech is done
            if (hasattr(self, 'stt') and self.stt is not None and 
                self.mic_enabled and not self.is_speaking):
                
                self.stt.enable_microphone()
                self._update_mic_indicator(True)
                print("MICROPHONE ENABLED (verified)")
                
            else:
                print(f"Mic enable skipped: mic_enabled={self.mic_enabled}, is_speaking={self.is_speaking}")
                
        except Exception as e:
            print(f"Error in verify_and_enable_mic: {e}")

    def _actually_enable_mic(self):
        """Actually enable microphone - called by timer or TTS finished - RESPECT MANUAL STATE"""
        try:
            # NEW: Check if microphone was manually disabled
            if self._mic_manually_disabled:
                print("Mic manually disabled - cancelling scheduled auto-enable")
                return
                
            if hasattr(self, 'stt') and self.stt is not None and self.mic_enabled:
                self.stt.enable_microphone()
                self._update_mic_indicator(True)
                print("MICROPHONE ENABLED")
                
                # Clear any countdown display
                if hasattr(self, 'countdown_timer') and self.countdown_timer.isActive():
                    self.countdown_timer.stop()
                    self.mic_status_label.setText("MIC ON")
        except Exception as e:
            print(f"Error enabling microphone: {e}")

    def _force_enable_microphone(self):
        """Force enable as last resort fallback - RESPECT MANUAL STATE"""
        print("FORCE-ENABLING MICROPHONE (fallback)")
        
        # NEW: Check if microphone was manually disabled
        if self._mic_manually_disabled:
            print("Mic manually disabled - skipping force-enable")
            return
            
        if hasattr(self, 'stt') and self.stt is not None and self.mic_enabled:
            self.stt.enable_microphone()
            self._update_mic_indicator(True)
            print("MICROPHONE FORCE-ENABLED")

    def _update_mic_indicator(self, enabled):
        """Unified method to update mic indicator"""
        if enabled:
            self.mic_status_indicator.setStyleSheet("""
                background-color: #4CAF50;
                border-radius: 15px;
                border: 2px solid #534B62;
            """)
            self.mic_status_label.setText("MIC ON")
            self.mic_status_indicator.setToolTip("Microphone Status: ON - Ready to listen")
        else:
            self.mic_status_indicator.setStyleSheet("""
                background-color: #FF6B6B;
                border-radius: 15px;
                border: 2px solid #534B62;
            """)
            self.mic_status_label.setText("MIC OFF")
            self.mic_status_indicator.setToolTip("Microphone Status: OFF - Goli is speaking")

    def _process_speech_queue(self):
        """Speak the next queued line. Runs on the GUI thread only."""
        if not self.speech_queue or self.is_speaking:
            return

        if "OFF" in self.speech_toggle_btn.text():
            print("Speech disabled - clearing queue")
            self.speech_queue.clear()
            return

        text = self.speech_queue.pop(0)
        self._last_spoken_text = text
        self.is_speaking = True
        print(f"Starting speech: '{text[:50]}...'")

        self._on_tts_started()   # mute the mic right away (safe to run twice)

        ok = False
        try:
            ok = bool(self.speech.speak(text))
        except Exception as e:
            print(f"Speech error: {e}")

        if not ok:
            # Nothing is playing, so don't wait for a "finished" signal.
            self._on_tts_finished()
            return

        # Safety net in case the engine never reports that it finished.
        self._speech_watchdog.start(int(self._estimate_speech_duration_safe(text) * 1000) + 3000)

    def _on_speech_finished(self):
        """The current line is done (or failed): move on to the next queued line."""
        self._speech_watchdog.stop()
        self.is_speaking = False
        if self.speech_queue:
            QTimer.singleShot(100, self._process_speech_queue)

    def stop_speech(self):
        """STOP CURRENT SPEECH IMMEDIATELY - SIMPLIFIED"""
        print("STOP SPEECH - SIMPLE AND EFFECTIVE")
        
        # 1. Clear speech queue
        self.speech_queue.clear()
        
        self._speech_watchdog.stop()

        # 2. Reset speaking state
        self.is_speaking = False
        
        # 3. Cancel all timers
        self._mic_enable_timer.stop()
        self._mic_fallback_timer.stop()
        if hasattr(self, 'countdown_timer') and self.countdown_timer.isActive():
            self.countdown_timer.stop()
        
        # 4. STOP THE SPEECH
        if hasattr(self, 'speech') and self.speech:
            success = self.speech.stop_current_speech()
            print(f"Speech stop result: {'SUCCESS' if success else 'FAILED'}")
        
        # 5. Enable microphone ONLY if not manually disabled
        if (self.mic_enabled and 
            not self._mic_manually_disabled and  # NEW: Check manual state
            hasattr(self, 'stt') and self.stt is not None):
            
            self.stt.enable_microphone()
            self._update_mic_indicator(True)
            print("Microphone re-enabled (not manually disabled)")
        
        # 6. Update status
        self._update_status("Speech stopped")
        self._flash_stop_button()
        
        print("SPEECH STOPPED")

    def _verify_speech_stopped(self):
        """Verify that speech has actually stopped"""
        if self.is_speaking:
            print("Speech still running - forcing stop again")
            self.is_speaking = False
            # Try stopping the engine one more time
            if hasattr(self.speech, 'engine') and hasattr(self.speech.engine, 'stop'):
                try:
                    self.speech.engine.stop()
                    print("Force-stop completed")
                except Exception as e:
                    print(f"Force-stop failed: {e}")

    def _flash_stop_button(self):
        """Visual feedback for stop button"""
        original_style = self.stop_speech_btn.styleSheet()
        self.stop_speech_btn.setStyleSheet("""
            QPushButton {
                background-color: #00FF00;
                color: white;
                border-radius: 8px;
                padding: 8px 15px;
                font-weight: bold;
                font-size: 18px;
                min-width: 14px;
            }
        """)
        QTimer.singleShot(200, lambda: self.stop_speech_btn.setStyleSheet(original_style))

    def _stop_speech_background(self):
        """Stop speech in background thread to avoid freezing"""
        try:
            print("Background speech stopping...")
            
            if hasattr(self, 'speech') and self.speech:
                # Method 1: Use speech engine's stop method
                if hasattr(self.speech, 'stop_current_speech'):
                    success = self.speech.stop_current_speech()
                    print(f"Speech engine stop: {'Success' if success else 'Failed'}")
                
                # Method 2: Direct pyttsx3 stop (this is the blocking call)
                if hasattr(self.speech, 'engine') and hasattr(self.speech.engine, 'stop'):
                    try:
                        print("Stopping pyttsx3 engine...")
                        self.speech.engine.stop()
                        print("Pyttsx3 engine stopped")
                    except Exception as e:
                        print(f"Pyttsx3 stop error: {e}")
                
                # Method 3: If using SAPI, purge speech
                if hasattr(self.speech, 'engine') and hasattr(self.speech.engine, 'Speak'):
                    try:
                        self.speech.engine.Speak("", 2)  # SVSFPurgeBeforeSpeak
                        print("SAPI purge called")
                    except Exception as e:
                        print(f"SAPI purge error: {e}")
            
            # Update status on main thread when done
            self._update_status_safe("Speech stopped")
            print("Background speech stop complete")
            
        except Exception as e:
            print(f"Background stop error: {e}")
            self._update_status_safe("Error stopping speech")

    def _update_status_safe(self, message):
        """Thread-safe status update"""
        try:
            # Use signal or main thread execution
            if hasattr(self, 'status_label') and self.status_label is not None:
                # Schedule on main thread
                QTimer.singleShot(0, lambda: self._update_status(message))
        except:
            pass
    def _restart_session(self):
        """Restart the entire session"""
        reply = QMessageBox.question(
            self, 
            "Restart Session", 
            "Are you sure you want to restart the session? This will clear the chat history and reset the conversation.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            # Clear chat
            self.chat_display.clear()
            
            # Reset app state
            self.app_state.has_greeted = False
            self.app_state.awaiting_name = False
            self.app_state.user_name = ""
            self.app_state.face_present = False
            
            # Restart AI session
            self.restart_ai_session()
            
            # Update UI
            self.mode_display.setText(self._mode_text())
            self._update_status("Session restarted")
            
            # New greeting
            self._add_goli("Session restarted! Hello again!")
            self._speak_async("Session restarted! Hello again!")
            
            print("Session restarted")

    def _toggle_speech(self):
        """Toggle speech synthesis on/off"""
        if not hasattr(self, 'speech') or self.speech is None:
            self._update_status("Speech engine not available")
            return
            
        if hasattr(self.speech, 'stop_current_speech'):
            self.speech.stop_current_speech()
            
        # Clear speech queue
        self.speech_queue.clear()
        self.is_speaking = False
        
        # Toggle button state
        current_text = self.speech_toggle_btn.text()
        if "ON" in current_text:
            self.speech_toggle_btn.setText("Speech: OFF")
            self._update_status("Speech synthesis disabled")
            print("Speech synthesis disabled")
        else:
            self.speech_toggle_btn.setText("Speech: ON")
            self._update_status("Speech synthesis enabled")
            print("Speech synthesis enabled")

    def _open_settings(self):
        """Open settings dialog to change scenario and personality"""
        print("Opening settings - stopping speech and disabling microphone")
        
        # 1. STOP CURRENT SPEECH IMMEDIATELY
        self.stop_speech()
        
        # 2. DISABLE MICROPHONE
        was_mic_enabled = self.mic_enabled
        if hasattr(self, 'stt') and self.stt is not None and self.mic_enabled:
            self.stt.disable_microphone()
            self.mic_enabled = False
            self.mic_toggle_btn.setText("Mic: OFF")
            self._update_mic_indicator(False)
            print("Microphone disabled for settings")
        
        # 3. Create and show settings dialog - pass the AI engine reference
        dialog = SettingsDialog(
            self,  # Pass self as parent so dialog can access AI engine
            self.app_state.scenario, 
            self.app_state.personalities
        )
        
        # Store current state for comparison
        old_scenario = self.app_state.scenario
        old_personalities = set(self.app_state.personalities)
        
        # 4. Show the dialog and wait for it to close
        result = dialog.exec()
        
        # 5. RESTORE MICROPHONE STATE after settings close
        if was_mic_enabled:
            if hasattr(self, 'stt') and self.stt is not None:
                self.stt.enable_microphone()
                self.mic_enabled = True
                self.mic_toggle_btn.setText("Mic: ON")
                self._update_mic_indicator(True)
                print("Microphone re-enabled after settings")
        
        # 6. Process the settings if accepted
        if result == QDialog.DialogCode.Accepted:
            new_scenario, new_personalities = dialog.get_selected_settings()
            
            # Track changes
            new_personalities_set = set(new_personalities)
            
            added = list(new_personalities_set - old_personalities)
            removed = list(old_personalities - new_personalities_set)
            
            # Update app state
            self.app_state.scenario = new_scenario
            self.app_state.personalities = new_personalities
            
            # CRITICAL: Update AI engine scenario
            print(f"Main window: Updating AI engine scenario to: {new_scenario}")
            self.ai.set_scenario(new_scenario)  # Direct update
            print(f"AI engine scenario updated in main window")
            
            # Restart AI session with new settings
            self.restart_ai_session()
            
            # Apply changes - call scenario_changed
            if old_scenario != new_scenario:
                self.scenario_changed(old_scenario, new_scenario)
            
            if added or removed:
                self.personality_changed(added, removed)
            
            # Update mode display
            self.mode_display.setText(self._mode_text())
            self._update_status("Settings updated")
            
            print(f"Settings updated: Scenario={new_scenario}, Personalities={new_personalities}")

    def _update_status(self, message):
        """Update the status label. GUI thread only - from other threads emit status_signal."""
        if hasattr(self, 'status_label') and self.status_label is not None:
            self.status_label.setText(message)
        else:
            print(f"Status update: {message}")

    def _load_scenario_expressions(self, scenario):
        """Load all expressions for the current scenario"""
        self.expressions = {}
        robot_folder = SCENARIO_ROBOT_FOLDERS.get(scenario, "friendly")
        expressions_path = os.path.join(ASSET_PATH, robot_folder)
        
        print(f"Loading expressions from: {expressions_path}")
        
        # Fallback colors for missing expressions
        colors = {
            'happy': "#FFD700", 'sad': "#4682B4", 'angry': "#DC143C",
            'surprised': "#9370DB", 'neutral': "#D4AFB9", 'listening': "#90EE90", 'blink': "#D4AFB9"
        }
        
        for expression, filename in ROBOT_EXPRESSIONS.items():
            image_path = os.path.join(expressions_path, filename)
            if os.path.exists(image_path):
                try:
                    pixmap = QPixmap(image_path)
                    self.expressions[expression] = pixmap.scaled(
                        500, 500, 
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation
                    )
                    print(f"Loaded {expression} for {scenario}")
                except Exception as e:
                    print(f"Error loading {expression}: {e}")
                    self._create_fallback_expression(expression, colors.get(expression, "#D4AFB9"))
            else:
                print(f"Missing {expression} image: {image_path}")
                self._create_fallback_expression(expression, colors.get(expression, "#D4AFB9"))

    def _create_fallback_expression(self, expression, color):
        """Create a colored fallback expression"""
        pix = QPixmap(500, 500)
        pix.fill(QColor(color))
        
        painter = QPainter(pix)
        painter.setFont(QFont("Arial", 20, QFont.Weight.Bold))
        painter.setPen(QPen(QColor("#534B62")))
        painter.drawText(pix.rect(), Qt.AlignmentFlag.AlignCenter, f"{expression}\n{self.app_state.scenario}")
        painter.end()
        
        self.expressions[expression] = pix

    def _show_expression(self, emotion: str):
        """Show emotion expression"""
        pix = self.expressions.get(emotion, self.expressions.get('neutral'))
        if pix:
            self.robot_label.setPixmap(pix)

    def _force_speech_off(self):
        """Force speech to be turned off"""
        # Update button text
        self.speech_toggle_btn.setText("Speech: OFF")
        
        # Update status
        self._update_status("Speech turned off")
        
        print("Speech forcibly turned off")
    

    def _set_background(self, scenario):
        """Set background image for the scenario"""
        img_path = SCENARIO_BACKGROUNDS.get(scenario)
        
        if img_path and os.path.exists(img_path):
            try:
                pixmap = QPixmap(img_path).scaled(
                    self.size(),
                    Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                    Qt.TransformationMode.SmoothTransformation
                )
                palette = QPalette()
                palette.setBrush(QPalette.ColorRole.Window, QBrush(pixmap))
                self.setPalette(palette)
                self.setAutoFillBackground(True)
                print(f"Loaded background: {scenario}")
            except Exception as e:
                print(f"Error loading background: {e}")
                self._set_fallback_background(scenario)
        else:
            self._set_fallback_background(scenario)

    def _set_fallback_background(self, scenario):
        """Fallback to colored background"""
        color = SCENARIO_COLORS.get(scenario, "#9CADCE")
        palette = QPalette()
        palette.setColor(QPalette.ColorRole.Window, QColor(color))
        self.setPalette(palette)
        self.setAutoFillBackground(True)

    def resizeEvent(self, event):
        """Handle window resizing"""
        super().resizeEvent(event)
        self._set_background(self.app_state.scenario)

    def debug_ai_engine(self):
        """Debug method to check AI engine status"""
        print("AI ENGINE DEBUG")
        print(f"OpenAI configured: {self.ai.openai_configured}")
        print(f"Client available: {self.ai.client is not None}")
        print(f"Backend: {self.ai.backend}")
        
        # Test a simple query
        test_response = self.ai.ask("Hello")
        print(f"Test response: '{test_response}'")

    def _mode_text(self):
        personalities = ", ".join(self.app_state.personalities)
        name = self.app_state.user_name or "(unknown)"
        return f"Personality: {personalities}\nScenario: {self.app_state.scenario}\nUser: {name}"

    def _init_camera(self):
        self.cap = cv2.VideoCapture(CAMERA_INDEX)
        if not self.cap.isOpened():
            self._update_status("Camera not available")
            return
            
        # Optimize camera settings for performance
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        self.cap.set(cv2.CAP_PROP_FPS, 30)
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
        self.face_tracker.face_detected.connect(self._on_face_detection_change)
        
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._update_camera)
        self.timer.start(33)

    def _update_camera(self):
        """Update camera frame - optimized version"""
        ok, frame = self.cap.read()
        if not ok:
            return
        
        processed_frame, face_present = self.face_tracker.process_frame(frame)
        
        # Update camera display
        self._update_camera_display(processed_frame)
        
        # Update face state
        self._update_face_state(face_present)

    def _on_frame_processed(self, processed_frame, face_detected):
        """Handle processed frames from the thread"""
        self._update_camera_display(processed_frame)
        self._update_face_state(face_detected)

    def _update_camera_display(self, frame_rgb):
        """Update camera display efficiently"""
        # Convert numpy array to QImage
        height, width, channel = frame_rgb.shape
        bytes_per_line = 3 * width
        qt_img = QImage(frame_rgb.data, width, height, bytes_per_line, QImage.Format.Format_RGB888)
        
        # Scale image for display (maintain aspect ratio)
        scaled_pixmap = QPixmap.fromImage(qt_img).scaled(
            self.camera_label.width(),
            self.camera_label.height(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )
        
        self.camera_label.setPixmap(scaled_pixmap)

    def _on_face_detection_change(self, face_detected):
        """Handle face detection changes from the thread"""
        if face_detected:
            if not self.app_state.face_present:
                self._on_face_appeared()
            self.app_state.face_present = True
            self.app_state.last_face_seen_ts = time.time()
        else:
            if self.app_state.face_present:
                if (time.time() - self.app_state.last_face_seen_ts) > FACE_LOST_TIMEOUT_SEC:
                    self._on_face_disappeared()

    def _on_face_disappeared(self):
        """Handle face disappearance"""
        if (time.time() - self.app_state.last_no_face_line_ts) > NO_FACE_LINE_COOLDOWN_SEC:
            self._say_no_face_line()
            self.app_state.last_no_face_line_ts = time.time()
        self.app_state.face_present = False

    def _update_face_state(self, face_present: bool):
        """Optimized face state update"""
        now = time.time()
        
        if face_present:
            self.app_state.last_face_seen_ts = now
            if not self.app_state.face_present:
                self._on_face_appeared()
            self.app_state.face_present = True
        else:
            if self.app_state.face_present and (now - self.app_state.last_face_seen_ts) > FACE_LOST_TIMEOUT_SEC:
                self._on_face_disappeared()

    def _say_no_face_line(self):
        self._show_expression('sad')
        line = random.choice([
            "Oh no, where did you go? I miss you already!",
            "You vanished! My circuits feel lonely.",
            "Peekaboo… come back, friend!",
        ])
        self._speak(line)
        self._add_goli(line)

    def _on_face_appeared(self):
        """Handle face appearance"""
        if not self.app_state.has_greeted:
            self._greet_and_ask_name()
        else:
            self._show_expression('happy')
            if random.random() < 0.3:
                welcome_back = random.choice([
                    "Welcome back!",
                    "Good to see you again!",
                    "You're back!",
                    "There you are!"
                ])
                self._speak(welcome_back)
        
        self.app_state.face_present = True
        
    # GREETING AND NAME
    def _greet_and_ask_name(self):
        self.app_state.has_greeted = True
        self.app_state.awaiting_name = True
        greet = self._scenario_greeting()
        ask = random.choice([
            "What's your name?",
            "Could you tell me your name?",
            "What should I call you?",
            "I'd love to know your name!",
            "What's your name, friend?"
        ])
        full = f"{greet} {ask}"
        self._add_goli(full)
        self._speak(full)
        self._show_expression('happy')
        self.name_reask_timer.start(int(REASK_NAME_INTERVAL_SEC * 1000))

    def _reask_name(self):
        if self.app_state.awaiting_name:
            msg = random.choice([
                "I didn't catch your name. Could you tell me?",
                "Still curious—what should I call you?",
                "Your name helps me remember you! What's your name?",
                "I'd love to know what to call you!",
                "What was your name again?",
                "Sorry, I missed your name. Could you repeat it?",
                "I want to remember you properly! What's your name?"
            ])
            self._add_goli(msg)
            self._speak(msg)
            self.name_reask_timer.start(int(REASK_NAME_INTERVAL_SEC * 1000))

    def _scenario_greeting(self):
        s = self.app_state.scenario
        scenario_greetings = {
            "Friendly Conversation": [
                "Hi! I'm Goli—great to see you!",
                "Hello there! I'm Goli, nice to meet you!",
                "Hey! Goli here, ready to chat!",
                "Hi friend! I'm Goli, your virtual companion!",
                "Hello! I'm Goli, excited to talk with you!"
            ],
            "Primary School Teacher": [
                "Hi there! I'm Goli, your friendly classroom buddy.",
                "Hello young learner! I'm Teacher Goli!",
                "Welcome to class! I'm Goli, your learning friend!",
                "Hi there! I'm Goli, ready to learn together!",
                "Greetings student! Professor Goli at your service!"
            ],
            "High School Tutor": [
                "Hey! I'm Goli. Ready to learn something cool together?",
                "Hello! Tutor Goli here to help you succeed!",
                "Hey there! I'm Goli, your study partner!",
                "Hi! I'm Goli, ready to tackle some knowledge!",
                "Greetings! Academic Assistant Goli reporting for duty!"
            ],
            "Gym Coach": [
                "Coach Goli reporting! Let's power up!",
                "Time to get fit! Coach Goli in the house!",
                "Ready to sweat? Fitness Coach Goli here!",
                "Let's get moving! I'm Coach Goli!",
                "Time for a workout! Coach Goli at your service!"
            ],
            "Story Teller": [
                "Greetings, adventurer! I'm Goli, your storyteller.",
                "Welcome to story time! I'm Goli, your narrative guide!",
                "Once upon a time... I'm Goli, your story companion!",
                "Prepare for adventure! Storyteller Goli here!",
                "Gather 'round! I'm Goli, keeper of tales!"
            ],
            "Science Explorer": [
                "Hello! Goli here—shall we explore a science mystery?",
                "Greetings, scientist! Explorer Goli ready for discovery!",
                "Hello! Research Assistant Goli reporting for duty!",
                "Ready to experiment? Science Explorer Goli here!",
                "Greetings! Lab Partner Goli ready to investigate!"
            ],
            "Edge Hill University": [
                "Hello! I'm Goli, your Edge Hill University computer science advisor!",
                "Welcome to Edge Hill University's computer science program! I'm Goli, here to help.",
                "Greetings future computer scientist! I'm Goli from Edge Hill University.",
                "Hello! Ready to explore computer science at Edge Hill University? I'm Goli!",
                "Welcome! I'm Goli, your guide to Edge Hill's amazing computer science courses!"
            ]
        }
        
        return random.choice(scenario_greetings.get(s, ["Hi! I'm Goli—great to see you!"]))

    # STT HANDLING
    def _on_stt_text(self, text: str):
        if self.mic_enabled:
            self.stt_text_signal.emit(text)
        else:
            print("Microphone disabled - ignoring speech input")
            
    def handle_user_text(self, text: str):
        text = text.strip()
        if not text:
            return
            
        self._update_status("Processing your speech...")
        self._add_user_speech(text)  # Use the colored version for speech
        
        if self.app_state.awaiting_name:
            name = extract_name(text)
            if name:
                self.app_state.user_name = name
                self.app_state.awaiting_name = False
                self.mode_display.setText(self._mode_text())
                reply = f"Nice to meet you, {name}! "
                
                follow_up = self._get_follow_up_question()
                full_reply = reply + follow_up
                
                self._add_goli(full_reply)
                self._speak(full_reply)
                self._show_expression('happy')
                return
                
        self._ask_ai_async(text)

    def _get_follow_up_question(self):
        """Generate a follow-up question based on personality and scenario"""
        scenario = self.app_state.scenario
        personalities = self.app_state.personalities
        
        if "Funny" in personalities:
            funny_questions = {
                "Friendly Conversation": [
                    "What's the funniest thing that happened to you today?",
                    "Heard any good jokes lately?",
                    "What makes you laugh the most?",
                    "If you were a stand-up comedian, what would your routine be about?"
                ],
                "Edge Hill University": [
                    "What's the funniest coding bug you've ever encountered?",
                    "Have you heard any good tech jokes lately?",
                    "What programming language do you think has the best sense of humor?",
                    "If computers could tell jokes, what would they find funny?"
                ]
            }
            return random.choice(funny_questions.get(scenario, ["What's the funniest thing that happened to you today?"]))
        
        elif "Curious" in personalities:
            curious_questions = {
                "Friendly Conversation": [
                    "What's something you've always wondered about?",
                    "If you could ask one question to anyone in history, what would it be?",
                    "What topic could you talk about for hours?",
                    "What's the most interesting thing you've learned recently?"
                ],
                "Edge Hill University": [
                    "What area of computer science are you most curious about?",
                    "If you could invent any technology, what would it be?",
                    "What programming concept fascinates you the most?",
                    "What emerging technology are you most excited about?"
                ]
            }
            return random.choice(curious_questions.get(scenario, ["What are you curious about today?"]))
        
        # Default scenario-based questions
        scenario_questions = {
            "Friendly Conversation": [
                "How has your day been so far?",
                "What's been on your mind lately?",
                "What are you passionate about?",
                "What's something interesting that happened recently?",
                "What makes you happy these days?"
            ],
            "Edge Hill University": [
                "What computer science topics interest you the most?",
                "Are you thinking about any particular specialization in computing?",
                "What programming experience do you have so far?",
                "What kind of tech projects excite you?",
                "Are you considering the placement year option?"
            ]
        }
        
        return random.choice(scenario_questions.get(scenario, ["What would you like to talk about?"]))

    def _send_typed(self):
        text = self.input_line.text().strip()
        if not text:
            return
        self.input_line.clear()
        self.handle_user_text(text)

    # AI
    def _ask_ai_async(self, user_text: str):
        def worker():
            try:
                emotion = detect_emotion(user_text)
                self.status_signal.emit("Thinking...")
                reply = self.ai.ask(user_text)
            except Exception as e:
                print(f"AI worker error: {e}")
                emotion = "neutral"
                reply = "Sorry, something went wrong. Please try again."
            self.ai_reply_signal.emit(reply, emotion)
        threading.Thread(target=worker, daemon=True).start()

    def restart_ai_session(self):
        """Restart the AI session with current personalities and scenario"""
        print("Restarting AI session with new settings...")
        self.ai.start_session(self.app_state.personalities, self.app_state.scenario)
        self._update_status("AI session updated with new settings")

    def _on_ai_reply(self, reply_text: str, user_emotion: str):
        """Handle AI responses with rate limiting"""
        import time
        
        
        print(f"AI Response received: '{reply_text[:50]}...'")
        
        # Add to chat display
        self._add_goli(reply_text)
        
        # Update expression
        self._show_expression(user_emotion or 'neutral')
        
        # Only speak if speech is enabled
        current_speech_state = self.speech_toggle_btn.text()
        if "ON" in current_speech_state:
            print("Sending AI response to TTS (async)...")
            self._speak_async(reply_text)
        else:
            print("Speech disabled - not speaking response")
        
        self._update_status("Ready to chat")
        print("AI response processing complete")

    def personality_changed(self, added, removed):
        """Announce personality changes"""
        if not added and not removed:
            return
            
        messages = []
        
        if added:
            traits = ", ".join(added)
            messages.append(f"Okay! Adding {traits} to my personality.")
            
        if removed:
            traits = ", ".join(removed)
            messages.append(f"Removing {traits} from my personality.")
            
        # Special messages for specific personality changes
        if "Serious" in added:
            messages.append("I'll be more serious and professional now.")
        if "Funny" in added:
            messages.append("Get ready for some humor!")
        if "Curious" in added:
            messages.append("I'll be more inquisitive and ask more questions.")
        if "Helpful" in added:
            messages.append("I'll focus on being more helpful and practical.")
        if "Creative" in added:
            messages.append("Time to get creative with my responses!")
            
        if "Serious" in removed:
            messages.append("No more being so serious!")
        if "Funny" in removed:
            messages.append("I'll tone down the humor.")
        if "Curious" in removed:
            messages.append("I'll ask fewer questions.")
            
        # Combine messages and speak them
        full_message = " ".join(messages)
        self._add_goli(full_message)
        self._speak_async(full_message)
        
        # RESTART AI SESSION AFTER PERSONALITY CHANGE
        self.restart_ai_session()
        
    def _add_user_speech(self, message: str):
        """Add user speech with blue color"""
        message = html.escape(message)
        formatted_message = f'<span style="color: #2E4057; background-color: #E6F3FF; padding: 8px; border-radius: 15px; display: inline-block; border: 1px solid #B8D4F0;">🎤 <b>You:</b> {message}</span>'
        self.chat_display.append(formatted_message)
        self._scroll_chat_to_bottom()

    def _add_goli(self, message: str):
        """Add Goli message with purple color"""
        message = html.escape(message)
        formatted_message = f'<span style="color: #4B2E5E; background-color: #F0E6FF; padding: 8px; border-radius: 15px; display: inline-block; border: 1px solid #D4C2F0;"><b>Goli:</b> {message}</span>'
        self.chat_display.append(formatted_message)
        self._scroll_chat_to_bottom()

    def _scroll_chat_to_bottom(self):
        """Scroll chat to bottom"""
        self.chat_display.verticalScrollBar().setValue(
            self.chat_display.verticalScrollBar().maximum()
        )

    def _add_user_typed(self, message: str):
        """Add user typed message with different color"""
        message = html.escape(message)
        formatted_message = f'<span style="color: #2E4057; background-color: #FFF0E6; padding: 8px; border-radius: 15px; display: inline-block; border: 1px solid #F0D4C2;">✏️ <b>You typed:</b> {message}</span>'
        self.chat_display.append(formatted_message)
        self._scroll_chat_to_bottom()

    def _speak(self, text: str):
        """Speak text - track what's being spoken"""
        if not text:
            return
            
        print(f"Queueing speech: '{text[:50]}...'")
        
        # Store the text for duration estimation
        self._last_spoken_text = text
        
        # Add to speech queue
        self.speech_queue.append(text)
        
        # Start speaking if not already
        if not self.is_speaking:
            self._process_speech_queue()

    def _speak_async(self, text: str):
        """Speak text asynchronously (non-blocking)"""
        self._speak(text)

    # Expressions & Idle
    def _init_idle_animation(self):
        self.blink_timer = QTimer(self)
        self.blink_timer.timeout.connect(self._blink)
        self.blink_timer.start(3000)

        self.idle_timer = QTimer(self)
        self.idle_timer.timeout.connect(self._idle_variation)
        self.idle_timer.start(7000)

    def _blink(self):
        if not self.speech.is_speaking:
            if 'blink' in self.expressions:
                self._show_expression('blink')
                QTimer.singleShot(150, lambda: self._show_expression('neutral'))
            else:
                self._show_expression('neutral')
                QTimer.singleShot(150, lambda: self._show_expression('neutral'))

    def _idle_variation(self):
        if not self.speech.is_speaking:
            r = random.random()
            if r < 0.33:
                self._show_expression('happy')
            elif r < 0.66:
                self._show_expression('surprised')
            else:
                self._show_expression('neutral')

    def _toggle_chat(self):
        visible = self.chat_display.isVisible()
        self.chat_display.setVisible(not visible)
        self.toggle_chat_btn.setText("Show Chat" if visible else "Hide Chat")

    def _update_scenario_buttons(self):
        """Update scenario buttons panel with new buttons - FIXED VERSION"""
        print(f"Updating scenario buttons for: {self.app_state.scenario}")
        
        # Clear the existing layout completely
        if hasattr(self, 'scenario_buttons_panel'):
            # Remove the old layout
            old_layout = self.scenario_buttons_panel.layout()
            if old_layout:
                # Clear all widgets from the layout
                while old_layout.count():
                    child = old_layout.takeAt(0)
                    if child.widget():
                        child.widget().setParent(None)
                QWidget().setLayout(old_layout)  # Destroy the old layout
        
        # Recreate the buttons panel
        self.scenario_buttons_panel = QWidget(self)
        self.scenario_buttons_panel.setGeometry(QRect(624, 950, 800, 150))
        self.scenario_buttons_panel.setStyleSheet("background: transparent;")
        
        # Create new layout
        buttons_layout = QHBoxLayout(self.scenario_buttons_panel)
        buttons_layout.setContentsMargins(20, 10, 20, 10)
        buttons_layout.setSpacing(20)
        
        # Create new scenario-specific buttons
        self._create_scenario_buttons()
        
        # Add the new buttons to the layout
        buttons_layout.addStretch()
        buttons_layout.addWidget(self.button1)
        buttons_layout.addWidget(self.button2)
        buttons_layout.addWidget(self.button3)
        buttons_layout.addStretch()
        
        # Make sure the panel is visible
        self.scenario_buttons_panel.show()
        self.scenario_buttons_panel.raise_()
        
        print(f"Scenario buttons updated and visible for: {self.app_state.scenario}")

    def _create_scenario_buttons(self):
        """Create buttons based on current scenario - SIMPLIFIED VERSION"""
        scenario = self.app_state.scenario
        
        # Define button configurations for each scenario
        button_configs = {
            "Friendly Conversation": [
                ("Tell Me a Joke", self._tell_joke),
                ("Fun Fact", self._tell_fun_fact),
                ("Ask Me Anything", self._ask_anything)
            ],
            "Primary School Teacher": [
                ("Math Problem", self._give_math_problem),
                ("Science Fact", self._tell_science_fact),
                ("Story Time", self._tell_short_story)
            ],
            "High School Tutor": [
                ("Study Tip", self._give_study_tip),
                ("Quiz Me", self._give_quiz),
                ("Explain Concept", self._explain_concept)
            ],
            "Gym Coach": [
                ("Workout Tip", self._give_workout_tip),
                ("Motivation", self._give_motivation),
                ("Health Fact", self._tell_health_fact)
            ],
            "Story Teller": [
                ("Tell a Story", self._tell_story),
                ("Character Quiz", self._character_quiz),
                ("Writing Prompt", self._give_writing_prompt)
            ],
            "Science Explorer": [
                ("Science Fact", self._tell_science_fact),
                ("Experiment Idea", self._suggest_experiment),
                ("Mystery Solve", self._solve_mystery)
            ],
            "Edge Hill University": [
                ("Course Info", self._edgehill_course_info),
                ("Facilities", self._edgehill_facilities),
                ("Career Paths", self._edgehill_careers)
            ]
        }
        
        # Get button config for current scenario or default to friendly conversation
        buttons = button_configs.get(scenario, button_configs["Friendly Conversation"])
        
        # Create new buttons (don't worry about deleting old ones - they're already gone)
        self.button1 = QPushButton(buttons[0][0])
        self.button2 = QPushButton(buttons[1][0])
        self.button3 = QPushButton(buttons[2][0])
        
        # Connect buttons to their functions
        self.button1.clicked.connect(buttons[0][1])
        self.button2.clicked.connect(buttons[1][1])
        self.button3.clicked.connect(buttons[2][1])
        
        # Style the buttons
        button_style = """
            QPushButton {
                background-color: #534B62;
                color: white;
                border-radius: 15px;
                padding: 15px 25px;
                font-weight: bold;
                font-size: 14px;
                min-width: 180px;
                border: 2px solid #D4AFB9;
            }
            QPushButton:hover {
                background-color: #D4AFB9;
                color: #534B62;
            }
            QPushButton:pressed {
                background-color: #3A2D40;
            }
        """
        
        self.button1.setStyleSheet(button_style)
        self.button2.setStyleSheet(button_style)
        self.button3.setStyleSheet(button_style)
        
        print(f"Created 3 buttons for scenario: {scenario}")

    def scenario_changed(self, old_scenario, new_scenario):
        """Update background, robot, and buttons when scenario changes - FIXED VERSION"""
        if not old_scenario or not new_scenario:
            return
            
        print(f"Changing scenario from {old_scenario} to {new_scenario}")
        
        # CRITICAL: Update AI engine scenario FIRST
        print(f"Updating AI engine scenario to: {new_scenario}")
        self.ai.set_scenario(new_scenario)
        print(f"AI engine scenario updated")
        
        # Update background
        self._set_background(new_scenario)
        
        # Update robot expressions
        self._load_scenario_expressions(new_scenario)
        self._show_expression('happy')
        
        # UPDATE THE BUTTONS - This is the key fix!
        self._update_scenario_buttons()
        
        # Force UI refresh
        self.update()
        QApplication.processEvents()
        
        scenario_messages = {
            "Friendly Conversation": "Let's have a friendly chat!",
            "Primary School Teacher": "I'm ready to teach like a primary school teacher!",
            "High School Tutor": "Time for some high school tutoring!",
            "Gym Coach": "Let's get motivated! I'm your gym coach now!",
            "Story Teller": "Gather around, it's story time!",
            "Science Explorer": "Let's explore some scientific mysteries together!",
            "Edge Hill University": "Ready to explore computer science at Edge Hill University!"
        }
        
        message = f"Okay! Changing from {old_scenario} to {new_scenario}. {scenario_messages.get(new_scenario, '')}"
        self._add_goli(message)
        self._speak_async(message)
        
        # Update mode display
        self.mode_display.setText(self._mode_text())
        
        print(f"Scenario change complete: {new_scenario}")

    # Friendly Conversation Actions
    def _tell_joke(self):
        """Tell a joke using AI"""
        self._update_status("Getting a joke...")
        joke_prompt = "Tell me a short, funny joke that's appropriate for all ages. Keep it under 2 sentences and make it really amusing!"
        self._ask_ai_async(joke_prompt)

    def _tell_fun_fact(self):
        """Tell a fun fact using AI"""
        self._update_status("Finding a fun fact...")
        fact_prompt = "Tell me an interesting and surprising fun fact that most people don't know. Keep it under 2 sentences and make it mind-blowing!"
        self._ask_ai_async(fact_prompt)


    def _ask_anything(self):
        """Let Goli ask random questions"""
        questions = [
            "What's the most interesting place you've ever visited?",
            "If you could learn any new skill, what would it be?",
            "What's your favorite book or movie and why?",
            "What's something you're passionate about?",
            "If you could have dinner with anyone from history, who would it be?"
        ]
    
        selected_question = random.choice(questions)
        self.input_line.setFocus()
        self._add_goli(selected_question)
        self._speak(selected_question)

    # Primary School Teacher Actions
    def _give_math_problem(self):
        """Give a simple math problem using AI"""
        self._update_status("Creating a math problem...")
        math_prompt = "Create a fun, age-appropriate math problem for primary school students. Make it engaging and educational. Keep it under 2 sentences."
        self._ask_ai_async(math_prompt)

    def _tell_science_fact(self):
        """Tell a kid-friendly science fact"""
        self._update_status("Finding a science fact...")
        fact_prompt = "Tell me a simple, interesting science fact that a primary school student would understand and find exciting. Make it wow them! Keep it under 2 sentences."
        self._ask_ai_async(fact_prompt)

    def _tell_short_story(self):
        """Tell a very short story"""
        self._update_status("Creating a short story...")
        story_prompt = "Tell me a very short, engaging story for children with a positive message and a fun character. Make it memorable! Keep it under 3 sentences."
        self._ask_ai_async(story_prompt)

    # High School Tutor Actions
    def _give_study_tip(self):
        """Give a study tip"""
        self._update_status("Finding a study tip...")
        tip_prompt = "Give me one practical, actionable study tip that would help high school students learn more effectively. Make it really useful! Keep it under 2 sentences."
        self._ask_ai_async(tip_prompt)

    def _give_quiz(self):
        """Give a quick quiz question"""
        subjects = ["history", "science", "literature", "geography", "mathematics", "art"]
        subject = random.choice(subjects)
        self._update_status("Creating a quiz question...")
        quiz_prompt = f"Ask me one challenging but fair quiz question about {subject} for a high school student. Make it thought-provoking! Just ask the question, don't give the answer yet."
        self._ask_ai_async(quiz_prompt)

    def _explain_concept(self):
        """Explain a concept"""
        concepts = ["gravity", "photosynthesis", "the water cycle", "Shakespeare", "algebra", "electricity", "evolution"]
        concept = random.choice(concepts)
        self._update_status(f"Explaining {concept}...")
        explain_prompt = f"Explain {concept} in simple, engaging terms that a high school student would understand. Make it interesting! Keep it under 3 sentences."
        self._ask_ai_async(explain_prompt)

    # Gym Coach Actions
    def _give_workout_tip(self):
        """Give a workout tip using AI"""
        self._update_status("Getting a workout tip...")
        tip_prompt = "Give me one practical workout or fitness tip that would help someone exercise safely and effectively. Make it motivational! Keep it under 2 sentences."
        self._ask_ai_async(tip_prompt)

    def _give_motivation(self):
        """Give motivational quote using AI"""
        self._update_status("Finding motivation...")
        motivation_prompt = "Give me a short, powerful motivational quote about fitness, exercise, or pushing through challenges. Make it inspiring! Keep it under 2 sentences."
        self._ask_ai_async(motivation_prompt)

    def _tell_health_fact(self):
        """Tell a health/fitness fact"""
        self._update_status("Finding a health fact...")
        fact_prompt = "Tell me an interesting fact about health, fitness, or nutrition that would motivate someone to exercise. Make it surprising! Keep it under 2 sentences."
        self._ask_ai_async(fact_prompt)

    # Story Teller Actions
    def _tell_story(self):
        """Tell a story"""
        self._update_status("Creating a story...")
        story_prompt = "Tell me a short, engaging story with a beginning, middle, and end. Make it creative, appropriate for all ages, and include a memorable character. Keep it under 4 sentences."
        self._ask_ai_async(story_prompt)

    def _character_quiz(self):
        """Character guessing game using AI"""
        self._update_status("Thinking of a character...")
        character_prompt = "Describe a fictional character in 2-3 sentences without naming them, so someone can guess who it is through yes/no questions. Make it a well-known character from stories, movies, or history."
        self._ask_ai_async(character_prompt)

    def _give_writing_prompt(self):
        """Give a creative writing prompt"""
        self._update_status("Creating a writing prompt...")
        prompt_prompt = "Give me an interesting and creative writing prompt that would inspire someone to write a short story. Make it imaginative but clear, and include a unique scenario or conflict."
        self._ask_ai_async(prompt_prompt)

    # Science Explorer Actions
    def _suggest_experiment(self):
        """Suggest a simple science experiment"""
        self._update_status("Finding an experiment idea...")
        experiment_prompt = "Suggest a simple, safe science experiment that can be done at home with common household items. Explain what scientific principle it demonstrates in an exciting way. Keep it under 3 sentences."
        self._ask_ai_async(experiment_prompt)

    def _solve_mystery(self):
        """Present a science mystery"""
        mysteries = [
            "Why is the sky blue?",
            "How do airplanes stay in the air?",
            "What causes thunder and lightning?",
            "Why do we dream when we sleep?",
            "How do birds know where to migrate?",
            "What causes the northern lights?",
            "How do telescopes see distant stars?"
        ]
        mystery = random.choice(mysteries)
        self._update_status("Solving the mystery...")
        solve_prompt = f"Explain {mystery} in simple, easy-to-understand terms that make science exciting. Keep it under 3 sentences."
        self._ask_ai_async(solve_prompt)

    # Edge Hill University Actions
    def _edgehill_course_info(self):
        """Provide information about Edge Hill Computer Science courses"""
        self._update_status("Getting Edge Hill course information...")
        course_prompt = """Tell me about Edge Hill University's Computer Science programs. 
        Mention the different BSc degrees available (Computer Science, Computer Science & AI, Computer Engineering, Computing), 
        the modern £13 million Tech Hub facilities, BCS accreditation, placement year options, and typical entry requirements of 112-120 UCAS points.
        Keep it informative but concise, under 4 sentences."""
        self._ask_ai_async(course_prompt)

    def _edgehill_facilities(self):
        """Talk about Edge Hill's facilities"""
        self._update_status("Getting facility information...")
        facilities_prompt = """Describe the computing facilities at Edge Hill University. 
        Mention the £13 million Tech Hub with modern labs, robotics simulators, big data servers, VR/graphics labs, 
        and up-to-date hardware/software. Keep it enthusiastic and under 3 sentences."""
        self._ask_ai_async(facilities_prompt)

    def _edgehill_careers(self):
        """Discuss career paths from Edge Hill"""
        self._update_status("Getting career information...")
        careers_prompt = """What career paths can Edge Hill Computer Science graduates pursue? 
        Mention roles like Software Developer, Data Scientist, AI/Machine Learning Developer, 
        Cyber Security roles, Robotics/Embedded Systems roles, and the high employment rates. 
        Keep it motivating and under 3 sentences."""
        self._ask_ai_async(careers_prompt)
        
    def _go_home(self):
        from StartScreen import StartScreen
        if hasattr(self, 'stt') and self.stt is not None:
            self.stt.stop_listening()
        if hasattr(self, 'timer'):
            self.timer.stop()
        if hasattr(self, 'cap'):
            self.cap.release()
        self.home = StartScreen()
        self.home.showMaximized()
        self.close()

    def closeEvent(self, event):
        """Clean up resources"""
        print("Closing application, cleaning up resources...")
        
        # Stop face detection thread
        try:
            self.face_tracker.stop()
        except:
            pass
        
        # Stop other components
        try:
            if hasattr(self, 'stt') and self.stt is not None:
                self.stt.stop_listening()
        except:
            pass
        
        try:
            if hasattr(self, 'timer'):
                self.timer.stop()
        except:
            pass
        
        # Release camera
        try: 
            if hasattr(self, 'cap'):
                self.cap.release()
        except: 
            pass
            
        # Stop timers that could keep firing after this window is closed
        for timer_name in ("blink_timer", "idle_timer", "name_reask_timer", "countdown_timer",
                           "_mic_enable_timer", "_mic_fallback_timer", "_speech_watchdog"):
            timer = getattr(self, timer_name, None)
            if timer is not None:
                timer.stop()

        # The speech engine is shared between windows, so stop listening to it
        try:
            self.speech.started_speaking.disconnect(self._on_tts_started)
            self.speech.finished_speaking.disconnect(self._on_tts_finished)
        except Exception:
            pass

        # Shutdown speech - check if method exists first
        try:
            if hasattr(self.speech, 'shutdown'):
                self.speech.shutdown()
            elif hasattr(self.speech, 'stop_current_speech'):
                self.speech.stop_current_speech()
        except Exception as e:
            print(f"Speech shutdown error: {e}")
        
        print("Cleanup complete")
        event.accept()


