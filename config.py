import os

# --- Path Configuration ---
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))

# Try common asset directories
ASSET_DIR_CANDIDATES = [
    os.path.join(PROJECT_ROOT, "assets"),
    os.path.join(PROJECT_ROOT, "assests"),
    os.path.join(PROJECT_ROOT, "virtual_robot", "assets"),
    os.path.join(PROJECT_ROOT, "virtual_robot", "assests"),
]

def find_asset_path():
    for p in ASSET_DIR_CANDIDATES:
        if os.path.isdir(p):
            return p
    # If none exists, create default assets folder
    fallback = os.path.join(PROJECT_ROOT, "assets")
    if not os.path.isdir(fallback):
        try:
            os.makedirs(fallback, exist_ok=True)
        except Exception:
            pass
    return fallback

ASSET_PATH = find_asset_path()
CAMERA_INDEX = int(os.getenv("VR_CAMERA_INDEX", "0"))

# --- AI Configuration ---
OPENAI_MODEL = "gpt-3.5-turbo"  # or "gpt-4"

# --- STT Configuration ---
WHISPER_TIMEOUT = 30 


CHAT_BACKEND = os.getenv("VR_CHAT_BACKEND", "groq")

GROQ_MODEL = "openai/gpt-oss-120b"

# Personality options
PERSONALITY_OPTIONS = [
    "Friendly",
    "Funny", 
    "Serious",
    "Curious",
    "Helpful",
    "Creative",
    "Encouraging",
    "Professional"
]

# Scenario options (if not already defined)
SCENARIO_OPTIONS = [
    "Friendly Conversation",
    "Primary School Teacher", 
    "High School Tutor",
    "Gym Coach",
    "Story Teller",
    "Science Explorer",
    "Edge Hill University"
]

# Scenario backgrounds
SCENARIO_BACKGROUNDS = {
    "Home": os.path.join(ASSET_PATH, "backgrounds", "home.png"),
    "Friendly Conversation": os.path.join(ASSET_PATH, "backgrounds", "friendly.png"),
    "Primary School Teacher": os.path.join(ASSET_PATH, "backgrounds", "primary.png"),
    "High School Tutor": os.path.join(ASSET_PATH, "backgrounds", "highschool.png"),
    "Gym Coach": os.path.join(ASSET_PATH, "backgrounds", "gym.png"),
    "Story Teller": os.path.join(ASSET_PATH, "backgrounds", "story.png"),
    "Science Explorer": os.path.join(ASSET_PATH, "backgrounds", "science.png"),
    "Edge Hill University": os.path.join(ASSET_PATH, "backgrounds", "edgehill.png")
}

# Fallback colors
SCENARIO_COLORS = {
    "Home": "#9CADCE",
    "Friendly Conversation": "#9CADCE",
    "Primary School Teacher": "#FFD700",
    "High School Tutor": "#4682B4",
    "Gym Coach": "#DC143C",
    "Story Teller": "#9370DB",
    "Science Explorer": "#32CD32",
    "Edge Hill University": "#9CADCE",
}

# Scenario robot folders
SCENARIO_ROBOT_FOLDERS = {
    "Home": "friendly",  # Home uses friendly robot
    "Friendly Conversation": "friendly",
    "Primary School Teacher": "primary",
    "High School Tutor": "highschool",
    "Gym Coach": "friendly",  # Same as Friendly Conversation
    "Story Teller": "story",
    "Science Explorer": "science",
    "Edge Hill University": "edgehill"
}

# Expression filenames for each scenario
ROBOT_EXPRESSIONS = {
    'happy': 'happy.png',
    'sad': 'sad.png',
    'surprised': 'surprised.png',
    'neutral': 'neutral.png',
    'listening': 'listening.png',
    'blink': 'blink.png'
}

# --- Face behavior ---
FACE_LOST_TIMEOUT_SEC = float(os.getenv("VR_FACE_LOST_TIMEOUT", "8"))
FACE_REAPPEAR_GREETING_COOLDOWN = float(os.getenv("VR_REAPPEAR_COOLDOWN", "10"))
NO_FACE_LINE_COOLDOWN_SEC = float(os.getenv("VR_NO_FACE_COOLDOWN", "20"))

# --- Greeting + name collection ---
REASK_NAME_INTERVAL_SEC = float(os.getenv("VR_REASK_NAME_SECONDS", "120"))

# --- STT backend (Whisper) ---
STT_BACKEND = os.getenv("VR_STT_BACKEND", "groq") # groq | openai
WHISPER_MODEL_SIZE = os.getenv("WHISPER_MODEL_SIZE", "tiny")  # tiny for speed

# --- TTS backend ---
TTS_BACKEND = os.getenv("VR_TTS_BACKEND", "sapi")  # Windows SAPI default
TTS_MODEL = os.getenv("TTS_MODEL", "default")

# Emotion detection keywords
POS = {
    "love","great","awesome","nice","good","wonderful","amazing","cool",
    "fun","haha","lol","yay","happy","excellent","perfect"
}
NEG = {
    "bad","sad","upset","angry","annoyed","tired","hate","terrible",
    "awful","boring","ugh","dislike","horrible"
}
SUR = {"wow","whoa","really","no way","surprised","unbelievable","oh my","incredible"}

EXPR_TO_ASSET = {
    "happy": "happy.png",
    "sad": "sad.png",
    "angry": "angry.png",
    "surprised": "surprised.png",
    "neutral": "neutral.png",
    "listening": "listening.png",
}

# Emotion to TTS parameters mapping
def tts_params_for_emotion(emotion: str):
    if emotion == "happy": return (1, 0.0, 0.05)
    if emotion == "sad": return (-1, 0.0, -0.03)
    if emotion == "angry": return (2, 0.0, 0.08)
    if emotion == "surprised": return (3, 0.0, 0.1)
    return (0, 0.0, 0.0)  # neutral 

# Words that look like names but aren't ("I am tired", "I'm fine", or just "yes")
_NOT_NAMES = {
    "a", "an", "the", "yes", "no", "yeah", "yep", "nope", "okay", "ok", "hello", "hi", "hey",
    "fine", "good", "great", "well", "tired", "sad", "happy", "hungry", "bored", "sorry",
    "thanks", "thank", "please", "maybe", "sure", "nothing", "what", "why", "how", "stop",
    "help", "bye", "goodbye", "here", "back", "ready", "not", "just", "so", "cool", "nice",
    "bad", "sick", "excited", "angry", "scared", "confused", "busy", "alright", "fantastic",
    "awesome", "amazing", "wonderful", "terrible", "going", "looking", "trying", "new",
    "from", "in", "at", "to", "very", "really", "feeling", "doing", "wondering", "thinking",
    "learning", "studying", "working", "also", "still", "again", "already", "only",
}


# Name extraction
def extract_name(text: str):
    if not text:
        return None
    import re
    t = text.strip().strip(".!?,")
    patterns = (
        r"my name is ([a-zA-Z\-']+)",
        r"call me ([a-zA-Z\-']+)",
        r"i\s*am\s+([a-zA-Z\-']+)",
        r"i'm\s+([a-zA-Z\-']+)",
    )
    for pattern in patterns:
        m = re.search(pattern, t, re.IGNORECASE)
        if m:
            name = m.group(1).strip()
            if len(name) >= 2 and name.lower() not in _NOT_NAMES:
                return name.title()
    if re.match(r"^[a-zA-Z\-']{2,}$", t) and t.lower() not in _NOT_NAMES:
        return t.title()
    return None


# Emotion detection
def detect_emotion(text: str):
    if not text:
        return "neutral"

    import re
    t = text.lower()
    words = set(re.findall(r"[a-z']+", t))

    if any(w in t for w in SUR):
        return "surprised"
    if words & {"angry", "mad", "furious", "frustrated"}:
        return "angry"

    pos = sum(1 for w in POS if w in words)
    neg = sum(1 for w in NEG if w in words)

    if pos > neg and pos > 0:
        return "happy"
    if neg > pos and neg > 0:
        return "sad"
    return "neutral"

UNIVERSITY_WEBSITES = {
    "Edge Hill University": {
        "name": "Edge Hill University",
        "base_url": "https://www.edgehill.ac.uk/",
        "search_pages": [
            "https://www.edgehill.ac.uk/course/",
            "https://www.edgehill.ac.uk/study/",
            "https://www.edgehill.ac.uk/departments/academic/computerscience/",
            "https://www.edgehill.ac.uk/departments/academic/engineering/",
            "https://www.edgehill.ac.uk/study/student-experience/",
            "https://www.edgehill.ac.uk/departments/support/international/",
            "https://www.edgehill.ac.uk/study/campus-and-facilities/"
        ],
        "important_info": {
            "location": "Ormskirk, Lancashire, UK",
            "established": "1885",
            "students": "≈15,000",
            "courses": "Undergraduate, Postgraduate, Research",
            "specialties": ["Computer Science", "Engineering", "Education", "Health", "Arts"]
        }
    }
}
