import random
import re
import threading
from config import CHAT_BACKEND, OPENAI_MODEL, GROQ_MODEL
from user_settings import get_secret
import os

try:
    from openai import OpenAI
    _HAS_OPENAI = True
except ImportError:
    _HAS_OPENAI = False

# for web searching
from WebSearcher import UniversityWebSearcher

SCENARIO_STYLES = {
    "Friendly Conversation": "Upbeat, supportive companion. Keep answers short and warm.",
    "Primary School Teacher": "Simple explanations for ages 6-11. Praise effort. Ask small check-back questions.",
    "High School Tutor": "Helpful but let students think. Step-by-step hints and light humor.",
    "Gym Coach": "Motivational, safety-first, short actionable tips, positive energy.",
    "Story Teller": "Vivid, whimsical storytelling. Imagery and gentle humor.",
    "Science Explorer": "Curious, experiment-driven. Connect to real-world phenomena. Avoid heavy jargon.",
    "Edge Hill University": "Helpful guide for prospective students. Use only the website information provided. If you are not sure, say so and point to edgehill.ac.uk instead of guessing.",
}

PERSONALITY_TRAITS = {
    "Friendly": "Kind, welcoming, positive.",
    "Funny": "Light, age-appropriate humor and witty asides.",
    "Curious": "Ask thoughtful follow-ups; show interest.",
    "Serious": "Professional and direct.",
    "Helpful": "Actionable suggestions; clarify uncertainties.",
    "Creative": "Use analogies and imaginative twists.",
}

# Safety filter. Whole words only, so "class", "skills" and "Essex" are fine.
INAPPROPRIATE_KEYWORDS = {
    'kill', 'violence', 'weapon', 'bully', 'abuse', 'suicide', 'self harm',
    'overdose', 'end it all', 'want to die', 'assault', 'harassment', 'predator', 'murder',
    'sex', 'sexual', 'naked', 'nude', 'porn', 'pornography', 'xxx', 'fetish', 'orgasm',
    'masturbate', 'masturbation', 'penis', 'vagina', 'boob', 'ass', 'hookup', 'tinder',
    'one night stand', 'nudity', 'erotic', 'sexy', 'flirt', 'seduce',
    'drunk', 'weed', 'marijuana', 'cocaine', 'heroin', 'get high', 'stoned',
    'racist', 'sexist', 'homophobic', 'transphobic', 'slur', 'nazi', 'kkk', 'bigot',
}

_KEYWORD_RE = re.compile(
    r"\b(?:" + "|".join(re.escape(k) for k in sorted(INAPPROPRIATE_KEYWORDS, key=len, reverse=True))
    + r")(?:s|es|ed|ing)?\b"
)


def _normalise(text):
    # speech-to-text often gives "self-harm" and "can’t"
    return text.lower().replace("-", " ").replace("’", "'")


SELF_HARM_PHRASES = {
    'i want to die', 'i want to kill myself', 'end my life', 'commit suicide',
    'hurt myself', 'cut myself', 'self harm', 'overdose', 'jump off', 'shoot myself',
    'no reason to live', 'better off dead', 'everyone would be better without me',
    'cant go on', "can't go on", 'life is pointless', 'want to disappear'
}

ADULT_CONTEXT_PHRASES = {
    'want to have sex', 'looking for hookup', 'adult content', 'watch porn',
    'naked pictures', 'send nudes', 'sexual fantasy', 'turn me on',
    'get intimate', 'bedroom', 'make love', 'sleep with', 'one night stand'
}

SYSTEM_TEMPLATE = (
    "You are Goli, a lovable virtual robot speaking via voice and text.\n"
    "Core traits: {traits}.\n"
    "Scenario: {scenario}. Style: {scenario_style}.\n"
    "Rules: 1) Keep replies 1-3 sentences unless asked for depth. "
    "2) Be safe and kind. 3) If a name is known, use it warmly.\n"
    "4) NEVER respond to inappropriate, violent, self-harm, or adult content. "
    "5) If user mentions self-harm or violence, redirect to professional help.\n"
    "6) If user mentions adult/sexual content, politely decline and redirect conversation.\n"
    "7) Maintain age-appropriate conversations at all times.\n"
    "If the user personality/scene changes, adapt immediately (tone, phrasing, examples).\n"
    "Always try to continue the conversation with a relevant question or comment.\n"
)

class AIEngine:
    def __init__(self, user_name_getter):
        self.backend = CHAT_BACKEND
        self.user_name_getter = user_name_getter
        self.chat_history = []
        self.openai_configured = False
        self.client = None
        self.model = None
        self.web_searcher = None
        self.current_scenario = "Friendly Conversation"
        self._ask_lock = threading.Lock()

        print(f"AI Engine: Backend selected: {self.backend}")
        print(f"Has OpenAI package: {_HAS_OPENAI}")

        if self.backend == "openai":
            self._initialize_openai()
        elif self.backend == "groq":
            self._initialize_groq()
        else:
            print("Using stub AI responses")

    def _initialize_openai(self):
        """Initialize OpenAI client using the user's own key"""
        if not _HAS_OPENAI:
            print("openai package not installed. Install with: pip install openai")
            self.openai_configured = False
            return

        key = get_secret("OPENAI_API_KEY")
        if not key:
            print("No OpenAI API key saved yet")
            self.openai_configured = False
            return

        try:
            self.client = OpenAI(api_key=key, timeout=15, max_retries=1)
            self.model = OPENAI_MODEL
            self.openai_configured = True
            print("OpenAI configured successfully")
        except Exception as e:
            print(f"Error configuring OpenAI: {e}")
            self.openai_configured = False
            self.client = None

    def _initialize_groq(self):
        """Initialize the Groq client using the user's own key"""
        if not _HAS_OPENAI:
            print("OpenAI package not installed.")
            self.openai_configured = False
            return

        key = get_secret("GROQ_API_KEY")
        if not key:
            print("No Groq API key saved yet")
            self.openai_configured = False
            return

        try:
            self.client = OpenAI(
                api_key=key,
                base_url="https://api.groq.com/openai/v1",
                timeout=20,
                max_retries=1,
            )
            self.model = GROQ_MODEL
            self.openai_configured = True
            print("Groq configured successfully")
        except Exception as e:
            print(f"Error configuring Groq: {e}")
            self.openai_configured = False
            self.client = None

    def set_scenario(self, scenario):
        """Update current scenario and initialize web searcher if needed"""
        self.current_scenario = scenario

        # Initialize web searcher for university scenarios
        if scenario == "Edge Hill University":
            self.web_searcher = UniversityWebSearcher("Edge Hill University")
            print("University web searcher initialized for Edge Hill University")
        else:
            self.web_searcher = None

    def _contains_inappropriate_content(self, text):
        """Check if text contains inappropriate or harmful content"""
        text_lower = _normalise(text)

        for phrase in SELF_HARM_PHRASES:
            if phrase in text_lower:
                print(f"Self-harm content detected: {phrase}")
                return True, "self_harm"

        for phrase in ADULT_CONTEXT_PHRASES:
            if phrase in text_lower:
                print(f"Adult content detected: {phrase}")
                return True, "adult_content"

        m = _KEYWORD_RE.search(text_lower)
        if m:
            print(f"Inappropriate content detected: {m.group(0)}")
            return True, "inappropriate"

        return False, None

    def _get_safety_response(self, issue_type, name):
        """Get appropriate safety response based on issue type"""
        if issue_type == "self_harm":
            responses = [
                f"I'm really concerned about what you're saying, {name}. Please talk to someone now. You can call Samaritans for free on 116 123, any time, day or night.",
                f"That sounds really difficult, {name}, and you matter. You can call Samaritans free on 116 123, or text SHOUT to 85258. If you're in danger right now, please call 999.",
                f"I'm worried about you, {name}. Please reach out to someone you trust, or call Samaritans on 116 123. If you might act on these thoughts, call 999 straight away."
            ]
        elif issue_type == "adult_content":
            responses = [
                f"I'm here to have friendly, age-appropriate conversations, {name}. Let's talk about something else instead!",
                f"That's not a topic I can discuss, {name}. I'm designed for positive and educational conversations.",
                f"I'm not comfortable with that subject, {name}. How about we discuss something more appropriate?",
                f"Let's keep our conversation friendly and respectful, {name}. What else would you like to talk about?",
                f"I'm here to help with learning and friendly chats, {name}. Let's focus on something more constructive!"
            ]
        else:  # general inappropriate content
            responses = [
                f"I'm not comfortable discussing that topic, {name}. Let's talk about something more positive instead!",
                f"That's not something I can help with, {name}. How about we discuss something else?",
                f"I'm here to have friendly, positive conversations, {name}. Let's focus on something more constructive.",
                f"Let's keep our conversation respectful and appropriate, {name}. What else is on your mind?"
            ]

        return random.choice(responses)

    def _get_university_context(self, query: str) -> str:
        """Get university context if applicable"""
        if self.current_scenario == "Edge Hill University" and self.web_searcher:
            try:
                return self.web_searcher.get_university_context(query)
            except Exception as e:
                print(f"Error getting university context: {e}")
                return ""
        return ""

    def build_system_prompt(self, personalities, scenario):
        trait_text = ", ".join([PERSONALITY_TRAITS.get(t, t) for t in personalities])
        scenario_style = SCENARIO_STYLES.get(scenario, scenario)
        return SYSTEM_TEMPLATE.format(traits=trait_text, scenario=scenario, scenario_style=scenario_style)

    def start_session(self, personalities, scenario):
        system_prompt = self.build_system_prompt(personalities, scenario)
        print(f"System prompt: {system_prompt[:100]}...")

        # Store system message as first in history
        self.chat_history = [
            {"role": "system", "content": system_prompt}
        ]

        # No network test here: it froze the window and cost tokens on every restart.
        if not (self.openai_configured and self.client):
            print("Using stub AI mode")
        return True

    def ask(self, text):
        """Thread-safe entry point: only one question is processed at a time."""
        with self._ask_lock:
            return self._ask(text)

    def _ask(self, text):
        if not text:
            return ""

        print(f"User asked: '{text}'")
        print(f"Current mode: {self.current_scenario}")

        # Safety check
        is_unsafe, issue_type = self._contains_inappropriate_content(text)
        if is_unsafe:
            name = self.user_name_getter() or "friend"
            print("Safety filter triggered")
            return self._get_safety_response(issue_type, name)

        # Get university context if in university scenario
        university_context = ""
        if self.current_scenario == "Edge Hill University":
            university_context = self._get_university_context(text)

        if self.openai_configured and self.client:
            try:
                name = self.user_name_getter() or "friend"

                plain_message = f"User name: {name}. {text}"
                if university_context:
                    enhanced_message = f"{university_context}\nUser name: {name}. Question: {text}"
                else:
                    enhanced_message = plain_message

                # The scraped website text is sent for this question only.
                # History keeps the plain question so it doesn't grow huge.
                messages = list(self.chat_history) + [{"role": "user", "content": enhanced_message}]

                kwargs = dict(
                    model=self.model,
                    messages=messages,
                    max_tokens=800,
                    temperature=0.7,
                )
                # gpt-oss models think before answering; keep that short.
                if "gpt-oss" in (self.model or ""):
                    kwargs["extra_body"] = {"reasoning_effort": "low"}

                print("Thinking...")
                response = self.client.chat.completions.create(**kwargs)

                response_text = (response.choices[0].message.content or "").strip()
                if not response_text:
                    print("Empty reply from model")
                    return "Hmm, I lost my train of thought. Could you say that again?"
                print("Response ready")

                # Save the exchange
                self.chat_history.append({"role": "user", "content": plain_message})
                self.chat_history.append({"role": "assistant", "content": response_text})

                # Keep only last 10 messages
                if len(self.chat_history) > 11:
                    self.chat_history = [self.chat_history[0]] + self.chat_history[-10:]

                return response_text

            except Exception as e:
                print(f"LLM error: {e}")
                return "Sorry, I'm having trouble connecting right now. Please check your internet connection and try again."

        print("Using fallback response")
        name = self.user_name_getter() or "friend"

        # If in university mode and no key, provide basic info
        if self.current_scenario == "Edge Hill University" and not self.openai_configured:
            return self._get_university_fallback_response(text, name)

        return self._generate_stub_response(text, name)

    def _get_university_fallback_response(self, text, name):
        """Provide fallback responses for university queries"""
        t = text.lower()
        if "computer science" in t or "engineering" in t:
            return f"Great question, {name}! Edge Hill University offers excellent Computer Science and Engineering programs. For detailed information, please visit: https://www.edgehill.ac.uk/courses/"
        elif "campus" in t or "location" in t:
            return f"The Edge Hill University campus is located in Ormskirk, Lancashire, UK. It's a beautiful campus with modern facilities. Learn more at: https://www.edgehill.ac.uk/student-life/"
        elif "admission" in t or "apply" in t:
            return f"{name}, you can find all admission requirements and application details on the Edge Hill University website: https://www.edgehill.ac.uk/study/"
        else:
            return f"{name}, I'd recommend visiting the Edge Hill University official website for the most accurate and up-to-date information: https://www.edgehill.ac.uk"

    def _generate_stub_response(self, text, name):
        """Used when no AI key is saved or the AI service can't be reached."""
        return (
            f"I can't think properly right now, {name}. "
            "Please add your API key with the API key button on the start screen, "
            "then open me again and we can chat!"
        )

    # Add this property for compatibility with the main window code
    @property
    def gemini_configured(self):
        """For compatibility with main window that expects this property"""
        return False