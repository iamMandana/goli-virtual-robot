import threading

class AppState:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance.personalities = ["Friendly", "Funny", "Curious"]
                cls._instance.scenario = "Friendly Conversation"
                cls._instance.user_name = None
                cls._instance.has_greeted = False
                cls._instance.awaiting_name = False
                cls._instance.last_face_seen_ts = 0.0
                cls._instance.face_present = False
                cls._instance.last_no_face_line_ts = 0.0
                cls._instance.last_greeting_ts = 0.0
                cls._instance.chat_history = []
                cls._instance.is_listening = False
                # Store previous values to detect changes
                cls._instance.previous_personalities = cls._instance.personalities.copy()
                cls._instance.previous_scenario = cls._instance.scenario
                
                # ADD THIS LINE for AI engine reference
                cls._instance.ai_engine = None  # NEW: Store AI engine reference
            return cls._instance
        
        
    def reset_conversation(self):
        self.chat_history = []
        self.has_greeted = False
        self.awaiting_name = False

    def check_personality_change(self):
        """Check if personalities changed and return the change message"""
        if set(self.previous_personalities) != set(self.personalities):
            old_personalities = self.previous_personalities.copy()
            self.previous_personalities = self.personalities.copy()
            
            # Find what was added or removed
            added = set(self.personalities) - set(old_personalities)
            removed = set(old_personalities) - set(self.personalities)
            
            return added, removed
        return set(), set()

    def check_scenario_change(self):
        """Check if scenario changed and return the change message"""
        if self.previous_scenario != self.scenario:
            old_scenario = self.previous_scenario
            self.previous_scenario = self.scenario
            return old_scenario, self.scenario
        return None, None