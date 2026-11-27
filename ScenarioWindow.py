from PyQt6.QtWidgets import QWidget, QFrame, QLabel, QPushButton, QVBoxLayout, QHBoxLayout, QApplication, QGridLayout
from PyQt6.QtGui import QPalette, QColor, QFont
from PyQt6.QtCore import Qt, QTimer
from AppState import AppState
from MainIn import MainInteractionWindow
from SpeechEngine import get_speech_engine
import random

class ScenarioWindow(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent, Qt.WindowType.Window)
        self.app_state = AppState()
        self.setWindowTitle("Select Scenario")
        self.setMinimumSize(1000, 650)
        self.setWindowModality(Qt.WindowModality.ApplicationModal)
        
        # Store main window reference
        self._main_window_ref = parent
        
        # Try to find the MainInteractionWindow if parent is StartScreen
        if parent and hasattr(parent, 'main_window'):
            self._main_window_ref = parent.main_window
        
        # Speech management
        self.current_speech_text = None
        self.speech_in_progress = False
        self.pending_actions = []
        
        self.init_ui()
        QTimer.singleShot(0, self.center_on_screen)

        try:
            self.speech = get_speech_engine()
        except:
            self.speech = None

    def center_on_screen(self):
        screen = QApplication.primaryScreen().availableGeometry()
        size = self.size()
        x = (screen.width() - size.width()) // 2
        y = (screen.height() - size.height()) // 2
        self.move(x, y)


    def init_ui(self):
        palette = QPalette()
        palette.setColor(QPalette.ColorRole.Window, QColor("#9CADCE"))
        self.setPalette(palette)
        self.setAutoFillBackground(True)

        # === Outer Card ===
        card = QFrame()
        card.setStyleSheet("""
            QFrame {
                background-color: #9CADCE;
                border-radius: 25px;
                border: 3px solid #534B62;
            }
        """)

        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(40, 40, 40, 40)
        card_layout.setSpacing(20)

        # === Title ===
        title = QLabel("Select a Scenario")
        title.setFont(QFont("Comic Sans MS", 34, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        title.setStyleSheet("color: #534B62; margin-bottom: 20px;")

        card_layout.addWidget(title)

        # === Scenario Buttons ===
        scenarios = [
            "Friendly Conversation",
            "Primary School Teacher",
            "High School Tutor",
            "Gym Coach",
            "Story Teller",
            "Science Explorer",
            "Edge Hill University",
        ]

        scenario_layout = QGridLayout()
        scenario_layout.setHorizontalSpacing(30)  # Increased horizontal spacing
        scenario_layout.setVerticalSpacing(15)    # Increased vertical spacing
        scenario_layout.setAlignment(Qt.AlignmentFlag.AlignHCenter)

        self.scenario_buttons = []

        # Calculate number of rows needed
        total_buttons = len(scenarios)
        buttons_per_row = 2
        
        for i, scenario in enumerate(scenarios):
            btn = QPushButton(scenario)
            btn.setCheckable(True)
            btn.setChecked(scenario == self.app_state.scenario)

            btn.setStyleSheet("""
                QPushButton {
                    background-color: #D4AFB9;
                    color: #534B62;
                    border-radius: 15px;
                    padding: 18px 25px; 
                    border: 2px solid #D1CFE2;
                    font-weight: bold;
                    font-size: 18px;
                    min-width: 400px;
                }
                QPushButton:checked {
                    background-color: #D1CFE2;
                    color: #2E4057;
                    border: 2px solid #534B62;
                }
                QPushButton:hover {
                    background-color: #D1CFE2;
                }
            """)

            btn.clicked.connect(lambda checked, s=scenario: self.select_scenario(s))

            # Calculate row and column position
            row = i // buttons_per_row
            col = i % buttons_per_row
            
            if i == total_buttons - 1 and total_buttons % buttons_per_row == 1:
                scenario_layout.addWidget(btn, row, 0, 1, 2, alignment=Qt.AlignmentFlag.AlignHCenter)
            else:
                scenario_layout.addWidget(btn, row, col)

            self.scenario_buttons.append(btn)

        card_layout.addLayout(scenario_layout)

        button_row = QHBoxLayout()
        button_row.setSpacing(30)
        button_row.setAlignment(Qt.AlignmentFlag.AlignHCenter)

        cancel_btn = QPushButton("Cancel")
        cancel_btn.setFont(QFont("Comic Sans MS", 16))
        cancel_btn.setStyleSheet("""
            QPushButton {
                background-color: #D4AFB9;
                color: #534B62;
                border-radius: 15px;
                padding: 15px 30px;
                min-width: 150px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #D1CFE2;
            }
        """)
        cancel_btn.clicked.connect(self.cancel_selection)

        self.confirm_btn = QPushButton("Save Scenario")
        self.confirm_btn.setFont(QFont("Comic Sans MS", 16))
        self.confirm_btn.setStyleSheet("""
            QPushButton {
                background-color: #534B62;
                color: white;
                border-radius: 15px;
                padding: 15px 30px;
                min-width: 200px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #3A2D40;
            }
            QPushButton:disabled {
                background-color: #7D7D7D;
                color: #CCCCCC;
            }
        """)
        self.confirm_btn.clicked.connect(self.save_scenario)

        button_row.addWidget(cancel_btn)
        button_row.addWidget(self.confirm_btn)

        card_layout.addSpacing(20)
        card_layout.addLayout(button_row)
        card_layout.addStretch()

        main_layout = QVBoxLayout()
        main_layout.addStretch()
        main_layout.addWidget(card)
        main_layout.addStretch()
        self.setLayout(main_layout)

    def select_scenario(self, scenario):
        # Stop any current speech immediately
        if self.speech:
            self.speech.stop_current_speech()
        
        for btn in self.scenario_buttons:
            btn.setChecked(btn.text() == scenario)
        
        # Say something funny about the selected scenario
        self._say_scenario_comment(scenario)

    def _say_scenario_comment(self, scenario):
        """Say something funny about the selected scenario"""
        if not self.speech:
            return
            
        comments = {
            "Friendly Conversation": [
                "Just chatting! My favorite pastime!",
                "Friendly mode! Let's talk about anything!",
                "Time for some good old-fashioned conversation!",
                "Chatting it up! What's on your mind?"
            ],
            "Primary School Teacher": [
                "Elementary, my dear human!",
                "Time to teach like it's show and tell!",
                "I'll be nicer than your favorite teacher!",
                "Get ready for some fun learning!"
            ],
            "High School Tutor": [
                "High school mode! I promise no pop quizzes!",
                "Let's tackle some knowledge!",
                "I'll tutor you like a cool teacher!",
                "Time to learn something new!"
            ],
            "Gym Coach": [
                "Drop and give me 20... just kidding!",
                "Let's get pumped! Well, you get pumped!",
                "Motivation mode activated!",
                "Time to work those brain muscles!"
            ],
            "Story Teller": [
                "Once upon a time... in a digital world...",
                "Gather 'round for story time!",
                "Let me tell you a tale!",
                "Story mode engaged!"
            ],
            "Science Explorer": [
                "To infinity and beyond! Well, virtually...",
                "Let's explore the mysteries of the universe!",
                "Science mode! Prepare for discovery!",
                "Time to get our science on!"
            ],

            "Edge Hill University": [
                "Welcome to Edge Hill University!",
                "Ready to explore computer science and engineering?",
                "Let's talk about student life at Edge Hill!",  
                "Computer science and engineering await!"
            ]
        }
        
        comment = random.choice(comments.get(scenario, ["Interesting choice!"]))
        try:
            # Stop any previous speech and speak the new one
            if self.speech:
                self.speech.stop_current_speech()
                self.speech.speak(comment) 
        except Exception as e:
            print(f"Scenario comment speech error: {e}")

    def _finalize_save(self, main_window, selected_scenario):
        """Finalize saving after speech considerations"""
        # Check for changes before updating
        old_scenario, new_scenario = self.app_state.check_scenario_change()
        self.app_state.scenario = selected_scenario
        
        # Announce changes if main window exists
        if main_window and old_scenario and new_scenario and old_scenario != new_scenario:
            main_window.scenario_changed(old_scenario, new_scenario)
        
        # Close the window
        self.close()

    def save_scenario(self):
        selected_scenario = None
        for btn in self.scenario_buttons:
            if btn.isChecked():
                selected_scenario = btn.text()
                break
                
        if selected_scenario:
            print(f"Saving scenario: {selected_scenario}")
            
            # Get the main window reference
            main_window = None
            if hasattr(self, '_main_window_ref'):
                main_window = self._main_window_ref
            
            # Try to update the AI engine through multiple approaches
            ai_engine_updated = False
            
            # Approach 1: Try to get AI engine from AppState singleton
            if self.app_state.ai_engine:
                print(f"Updating AI engine scenario to: {selected_scenario}")
                self.app_state.ai_engine.set_scenario(selected_scenario)
                ai_engine_updated = True
                print(f"AI engine scenario updated via AppState!")
            
            # Approach 2: If we have a main window reference, update directly
            elif main_window and hasattr(main_window, 'ai'):
                print(f"Updating AI engine scenario via main window: {selected_scenario}")
                main_window.ai.set_scenario(selected_scenario)
                self.app_state.ai_engine = main_window.ai  # Also update AppState
                ai_engine_updated = True
                print(f"AI engine scenario updated via main window!")
            
            # Approach 3: If both fail, at least update AppState scenario
            if not ai_engine_updated:
                print("AI engine not updated directly - will update when returning to main window")
            
            # Always update AppState scenario
            old_scenario = self.app_state.scenario
            self.app_state.scenario = selected_scenario
            
            # Speak final comment
            final_comments = {
                "Friendly Conversation": "Great! Let's have a nice chat!",
                "Primary School Teacher": "Perfect! Class is in session!",
                "High School Tutor": "Awesome! Let's learn something!",
                "Gym Coach": "Excellent! Get ready to sweat!",
                "Story Teller": "Wonderful! Once upon a time...",
                "Science Explorer": "Fantastic! To the lab we go!",
                "Edge Hill University": "Excellent! Welcome to Edge Hill University!"
            }
            
            final_comment = final_comments.get(selected_scenario, "Scenario set!")
            
            # Try to speak
            try:
                if self.speech:
                    self.speech.stop_current_speech()
                    self.speech.speak(final_comment)
            except Exception as e:
                print(f"Speech error: {e}")
            
            print(f"Scenario changed from {old_scenario} to {selected_scenario}")
            self.close()

    def cancel_selection(self):
        """Cancel selection and close window"""
        if self.speech:
            self.speech.stop_current_speech()
        self.close()