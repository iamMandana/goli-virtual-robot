from PyQt6.QtWidgets import QWidget, QLabel, QPushButton, QVBoxLayout, QGridLayout, QHBoxLayout, QApplication, QFrame
from PyQt6.QtGui import QPalette, QColor, QFont
from PyQt6.QtCore import Qt, QTimer
from AppState import AppState
from MainIn import MainInteractionWindow
from SpeechEngine import get_speech_engine
import random

class PersonalityWindow(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent, Qt.WindowType.Window)
        self.app_state = AppState()
        self.setWindowTitle("Select Personality")
        self.setMinimumSize(1000,700)
        self.setWindowModality(Qt.WindowModality.ApplicationModal)
        
        # Initialize currently_selected BEFORE calling init_ui
        self.currently_selected = self.app_state.personalities.copy()
        self.last_speech_time = 0
        self.speech_cooldown = 2.0  # seconds between speech comments
        
        self.init_ui()
        self.center_on_screen()
        
        try:
            self.speech = get_speech_engine()
        except:
            self.speech = None

    def center_on_screen(self):
        screen_geometry = self.screen().geometry()
        x = (screen_geometry.width() - self.width()) // 2
        y = (screen_geometry.height() - self.height()) // 2
        self.move(x, y)

    def init_ui(self):
        palette = QPalette()
        palette.setColor(QPalette.ColorRole.Window, QColor("#9CADCE"))
        self.setPalette(palette)
        self.setAutoFillBackground(True)

        card = QFrame()
        card.setStyleSheet("""
            QFrame {
                background-color: #9CADCE;
                border-radius: 25px;
                border: 3px solid #534B62;
            }
        """)

        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(40, 40, 40, 40)  # padding inside frame
        card_layout.setSpacing(20)

        title = QLabel("Select Personality Traits")
        title.setFont(QFont("Comic Sans MS", 34, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        title.setStyleSheet("color: #534B62; margin-bottom: 30px;")

        desc = QLabel("Goli is always friendly! You can add more traits:")
        desc.setFont(QFont("Comic Sans MS", 16))
        desc.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        desc.setStyleSheet("color: #534B62; margin-bottom: 20px;")

        current_personalities = {
            "Friendly": True,
            "Funny": "Funny" in self.app_state.personalities,
            "Curious": "Curious" in self.app_state.personalities,
            "Serious": "Serious" in getattr(self.app_state, 'personalities', []),
            "Helpful": "Helpful" in getattr(self.app_state, 'personalities', []),
            "Creative": "Creative" in getattr(self.app_state, 'personalities', []),
        }

        self.toggle_buttons = {}
        toggle_layout = QGridLayout()

        friendly_label = QLabel("✓ Friendly (always on)")
        friendly_label.setFont(QFont("Comic Sans MS", 14))
        friendly_label.setStyleSheet("color: #2E4057; background-color: #D1CFE2; padding: 10px; border-radius: 10px;")
        toggle_layout.addWidget(friendly_label, 0, 0, 1, 2)

        row, col = 1, 0
        for personality, state in current_personalities.items():
            if personality == "Friendly":
                continue
            btn = QPushButton(personality)
            btn.setCheckable(True)
            btn.setChecked(state)
            btn.setStyleSheet("""
                QPushButton { background-color: #D4AFB9; color: #534B62; border-radius: 15px; padding: 15px 20px; border: 2px solid #D1CFE2; min-width: 10px; font-weight: bold; font-size: 18px; }
                QPushButton:checked { background-color: #D1CFE2; color: #2E4057; }
                QPushButton:hover { background-color: #D1CFE2; }
            """)
            btn.clicked.connect(lambda checked, p=personality: self.toggle_personality(p, checked))
            self.toggle_buttons[personality] = btn
            toggle_layout.addWidget(btn, row, col)
            col += 1
            if col > 1:
                col = 0
                row += 1

        self.confirm_btn = QPushButton("Save Personality")
        self.confirm_btn.setFont(QFont("Comic Sans MS", 16))
        self.confirm_btn.setStyleSheet("""
            QPushButton { background-color: #534B62; color: white; border-radius: 15px; padding: 15px 30px; min-width: 200px; font-weight: bold; }
            QPushButton:hover { background-color: #3A2D40; }
            QPushButton:disabled { background-color: #7D7D7D; color: #CCCCCC; }
        """)
        self.confirm_btn.clicked.connect(self.save_personality)

        cancel_btn = QPushButton("Cancel")
        cancel_btn.setFont(QFont("Comic Sans MS", 16))
        cancel_btn.setStyleSheet("""
            QPushButton { background-color: #D4AFB9; color: #534B62; border-radius: 15px; padding: 15px 30px; min-width: 150px; font-weight: bold; }
            QPushButton:hover { background-color: #D1CFE2; }
        """)
        cancel_btn.clicked.connect(self.cancel_selection)

        card_layout.addWidget(title)
        card_layout.addWidget(desc)
        card_layout.addSpacing(20)
        card_layout.addLayout(toggle_layout)
        card_layout.addSpacing(30)
        # Buttons row
        buttons_layout = QHBoxLayout()
        buttons_layout.setSpacing(30)
        buttons_layout.setAlignment(Qt.AlignmentFlag.AlignHCenter)

        buttons_layout.addWidget(cancel_btn)
        buttons_layout.addWidget(self.confirm_btn)

        card_layout.addLayout(buttons_layout)

        card_layout.addStretch()

        main_layout = QVBoxLayout()
        main_layout.addStretch()
        main_layout.addWidget(card)
        main_layout.addStretch()

        self.setLayout(main_layout)


    def toggle_personality(self, personality, state):
        import time
        
        self.toggle_buttons[personality].setChecked(state)
        
        # Update currently selected
        if state:
            if personality not in self.currently_selected:
                self.currently_selected.append(personality)
        else:
            if personality in self.currently_selected and personality != "Friendly":
                self.currently_selected.remove(personality)
        
        # Rate limit speech to prevent spam
        current_time = time.time()
        if current_time - self.last_speech_time >= self.speech_cooldown:
            self.last_speech_time = current_time
            self._say_funny_comment()

    def _say_funny_comment(self):
        """Say something funny about the current personality selection"""
        if not self.speech:
            return
        
        # Stop any current speech
        if self.speech:
            self.speech.stop_current_speech()
        
        # Remove "Friendly" from the list for the comment
        traits = [t for t in self.currently_selected if t != "Friendly"]
        
        if not traits:
            comment = "Just friendly? I'll be nice but boring!"
        else:
            # Create funny comments based on the combination
            comments = {
                "Funny": [
                    "Get ready for some dad jokes!",
                    "I'll be the funniest robot in the room!",
                    "Why did the robot cross the road? To tell you jokes!",
                    "I'm about to drop some hilarious wisdom!"
                ],
                "Curious": [
                    "I'll ask so many questions, you'll think I'm a detective!",
                    "Get ready for the most curious robot ever!",
                    "I'm about to become nosier than your grandma!",
                    "Why? How? When? Where? What? Prepare yourself!"
                ],
                "Serious": [
                    "No more jokes, I'm all business now!",
                    "Serious mode activated. Let's get professional!",
                    "I'll be so serious, even my circuits will stop laughing!",
                    "All work and no play makes Goli a serious boy!"
                ],
                "Helpful": [
                    "I'm here to help! Like a robotic butler!",
                    "Ready to assist with all your needs!",
                    "I'll be more helpful than a Swiss Army knife!",
                    "Your wish is my command! Well, almost..."
                ],
                "Creative": [
                    "Time to get creative! My circuits are buzzing with ideas!",
                    "Let's think outside the box! Or outside the motherboard!",
                    "I'm about to get more creative than a robot with crayons!",
                    "Prepare for some imaginative answers!"
                ]
            }
            
            # Multi-trait comments
            if len(traits) >= 2:
                if "Funny" in traits and "Serious" in traits:
                    comment = "Seriously funny or funnily serious? This should be interesting!"
                elif "Curious" in traits and "Helpful" in traits:
                    comment = "I'll help you by asking a million questions! You're welcome!"
                elif "Creative" in traits and "Funny" in traits:
                    comment = "Creative and funny? I'm about to become a robotic comedian!"
                else:
                    # Random comment based on the first trait
                    trait = traits[0]
                    comment = random.choice(comments.get(trait, ["Interesting choice!"]))
            else:
                # Single trait comment
                trait = traits[0]
                comment = random.choice(comments.get(trait, ["Interesting choice!"]))
        
        # Say it in a fun way
        try:
            self.speech.speak(comment)
        except Exception as e:
            print(f"Personality comment speech error: {e}")

    def _get_final_comment(self, personalities):
        """Get a final funny comment when saving"""
        traits = [p for p in personalities if p != "Friendly"]
        
        if not traits:
            return "Alright! Just plain old friendly me!"
        
        if len(traits) == 1:
            trait = traits[0]
            comments = {
                "Funny": "Great! I'll keep the jokes coming!",
                "Curious": "Perfect! I'll be curious like a robotic cat!",
                "Serious": "Okay! No more fooling around!",
                "Helpful": "Excellent! I'm here to help!",
                "Creative": "Awesome! Let's get creative!"
            }
            return comments.get(trait, "Personality set! Let's go!")
        
        # Multiple traits
        if "Funny" in traits:
            return "Awesome! I'll be hilariously multi-talented!"
        elif "Serious" in traits:
            return "Serious business with extra features! Got it!"
        else:
            return "Great combination! This should be fun!"

    def save_personality(self):
        active = ["Friendly"]
        for personality, btn in self.toggle_buttons.items():
            if btn.isChecked():
                active.append(personality)
        
        # Get the main window instance to announce changes
        main_window = None
        for widget in QApplication.topLevelWidgets():
            if isinstance(widget, MainInteractionWindow):
                main_window = widget
                break
            
        # Check for changes before updating
        self.app_state.personalities = active
        added, removed = self.app_state.check_personality_change()
        
        # Final funny confirmation
        final_comment = self._get_final_comment(active)
        
        # Try to use the main window's speech engine first
        if main_window and hasattr(main_window, 'speech'):
            try:
                # Stop any ongoing speech in main window
                main_window.speech.stop_current_speech()
                # Speak the final comment
                main_window._speak_async(final_comment) 
            except:
                # Fallback to local speech engine
                if self.speech:
                    self.speech.speak(final_comment)  
        elif self.speech:
            # Use local speech engine as fallback
            self.speech.speak(final_comment)  
        
        # Announce changes if main window exists
        if main_window and (added or removed):
            main_window.personality_changed(added, removed)
            
        self.close()

    def cancel_selection(self):
        """Cancel selection and close window"""
        if self.speech:
            self.speech.stop_current_speech()
        self.close()
 