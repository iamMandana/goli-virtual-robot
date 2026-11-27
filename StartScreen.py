import os
from PyQt6.QtWidgets import QWidget, QLabel, QPushButton, QVBoxLayout, QGridLayout, QHBoxLayout
from PyQt6.QtGui import QPixmap, QPalette, QColor, QFont, QPainter, QPen, QFontDatabase, QBrush
from PyQt6.QtCore import Qt

from PersonalityWindow import PersonalityWindow
from ScenarioWindow import ScenarioWindow
from MainIn import MainInteractionWindow
from config import ASSET_PATH
from user_settings import ApiKeyDialog


class StartScreen(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Talk with Goli")
        self.setFixedSize(2050, 1100)
        self._init_ui()

    def _init_ui(self):
        #Load background image
        background_paths = [
            os.path.join(ASSET_PATH, "home.png"),
            os.path.join(ASSET_PATH, "backgrounds", "home.png"),
            os.path.join(ASSET_PATH, "..", "assets", "backgrounds", "home.png")
        ]
        
        background_loaded = False
        for bg_path in background_paths:
            if os.path.exists(bg_path):
                self._set_background(bg_path)
                background_loaded = True
                break
        
        if not background_loaded:
            palette = QPalette()
            palette.setColor(QPalette.ColorRole.Window, QColor("#9CADCE"))
            self.setPalette(palette)
            self.setAutoFillBackground(True)

        # --- Fonts ---
        available_families = QFontDatabase.families()
        if "Comic Sans MS" in available_families:
            title_font = QFont("Comic Sans MS", 46, QFont.Weight.Bold)
            button_font = QFont("Comic Sans MS", 18)
        else:
            title_font = QFont("Arial", 36, QFont.Weight.Bold)
            button_font = QFont("Arial", 14)

        # --- Title ---
        title = QLabel("Talk with Goli")
        title.setFont(title_font)
        title.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        title.setStyleSheet("""
            color: #534B62; 
            margin-bottom: 50px; 
            background: transparent; 
        """)

        # --- Robot image ---
        robot_image = QLabel()
        robot_paths = [
            os.path.join(ASSET_PATH, "friendly", "neutral.png"),
            os.path.join(ASSET_PATH, "neutral.png"),
            os.path.join(ASSET_PATH, "robots", "friendly", "neutral.png")
        ]
        
        robot_loaded = False
        for robot_path in robot_paths:
            if os.path.exists(robot_path):
                pixmap = QPixmap(robot_path).scaled(
                    300, 300,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
                robot_image.setPixmap(pixmap)
                robot_loaded = True
                break
        
        if not robot_loaded:
            pixmap = QPixmap(300, 300)
            pixmap.fill(QColor("#D4AFB9"))
            painter = QPainter(pixmap)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setFont(QFont("Arial", 24, QFont.Weight.Bold))
            painter.setPen(QPen(QColor("#534B62"), 3))
            
            painter.drawEllipse(50, 50, 200, 200)   # face
            painter.drawEllipse(100, 120, 30, 30)   # eyes
            painter.drawEllipse(170, 120, 30, 30)
            painter.drawArc(100, 160, 100, 60, 0, -180 * 16)  # smile
            
            painter.end()
            robot_image.setPixmap(pixmap)

        robot_image.setAlignment(Qt.AlignmentFlag.AlignCenter)
        robot_image.setFixedSize(300, 300)
        robot_image.setStyleSheet("background: rgba(255, 255, 255, 0.8); border-radius: 150px;")

        # --- Buttons ---
        button_style = """
            QPushButton {
                background-color: rgba(212, 175, 185, 0.9);
                color: #534B62;
                border-radius: 15px;
                padding: 15px 30px;
                border: 3px solid #D1CFE2;
                min-width: 280px;
                font-weight: bold;
                font-size: 20px;
            }
            QPushButton:hover { 
                background-color: rgba(209, 207, 226, 0.9);
                border: 3px solid #534B62;
            }
            QPushButton:pressed {
                background-color: rgba(148, 155, 206, 0.9);
            }
        """

        meet_btn = QPushButton("Meet your new friend")
        personalities_btn = QPushButton("Personalities")
        scenarios_btn = QPushButton("Scenarios")
        api_btn = QPushButton("API key")
        
        for btn in (meet_btn, personalities_btn, scenarios_btn, api_btn):
            btn.setFont(button_font)
            btn.setStyleSheet(button_style)
            btn.setFixedHeight(80)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)

        meet_btn.clicked.connect(self._open_main_window)
        personalities_btn.clicked.connect(self._open_personality)
        scenarios_btn.clicked.connect(self._open_scenario)
        api_btn.clicked.connect(self._open_api_key)

        # --- Layout ---
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(50, 50, 50, 50)
        main_layout.setSpacing(30)

        # Title row
        main_layout.addWidget(title, alignment=Qt.AlignmentFlag.AlignHCenter)

        # Buttons container (centered)
        button_container = QWidget()
        button_layout = QVBoxLayout(button_container)
        button_layout.setSpacing(25)
        button_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        button_layout.addWidget(meet_btn)
        button_layout.addWidget(personalities_btn)
        button_layout.addWidget(scenarios_btn)
        button_layout.addWidget(api_btn)

        main_layout.addWidget(button_container, alignment=Qt.AlignmentFlag.AlignCenter)

        
        main_layout.addWidget(robot_image, alignment=Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignBottom)

        self.setLayout(main_layout)

    def _set_background(self, image_path):
        """Set background image"""
        oImage = QPixmap(image_path)
        sImage = oImage.scaled(
            self.size(),
            Qt.AspectRatioMode.KeepAspectRatioByExpanding,
            Qt.TransformationMode.SmoothTransformation,
        )
        palette = QPalette()
        palette.setBrush(QPalette.ColorRole.Window, QBrush(sImage))
        self.setPalette(palette)
        self.setAutoFillBackground(True)

    def resizeEvent(self, event):
        """Keep background scaled when resizing the window."""
        background_paths = [
            os.path.join(ASSET_PATH, "home.png"),
            os.path.join(ASSET_PATH, "backgrounds", "home.png")
        ]
        
        for bg_path in background_paths:
            if os.path.exists(bg_path):
                self._set_background(bg_path)
                break
        
        super().resizeEvent(event)

    def _open_main_window(self):
        self.main_window = MainInteractionWindow()
        self.main_window.showMaximized()
        self.close()

    def _open_personality(self):
        self.personality_window = PersonalityWindow(self)
        self.personality_window.show()

    def _open_scenario(self):
        """Open scenario window"""
        from ScenarioWindow import ScenarioWindow
        self.scenario_window = ScenarioWindow(self)
        self.scenario_window._main_window_ref = self  
        self.scenario_window.show()

    def _open_api_key(self):
        """Let the user add or replace their own Groq API key."""
        ApiKeyDialog(self).exec()
