# Phrases that mean "I want a human". Matched against the lowercase message.
HUMAN_REQUEST_PHRASES = [
    "talk to a person", "talk to a human", "talk to an agent", "talk to someone",
    "talk to somebody", "talk to a real", "talk to a manager",
    "speak to a person", "speak to a human", "speak to an agent", "speak to someone",
    "speak to a manager", "speak with a", "real person", "live agent", "live person",
    "human agent", "representative", "supervisor", "a human",
]

# Words and phrases that signal a frustrated customer.
FRUSTRATION_PHRASES = [
    "angry", "furious", "ridiculous", "unacceptable", "useless", "terrible",
    "worst", "awful", "horrible", "scam", "fed up", "sick of", "third time",
    "second time", "again and again", "waste of time", "pathetic", "disgusted",
]


def asks_for_human(message):
    text = message.lower()
    return any(phrase in text for phrase in HUMAN_REQUEST_PHRASES)


def is_frustrated(message):
    text = message.lower()
    if any(phrase in text for phrase in FRUSTRATION_PHRASES):
        return True
    if "!!" in message:
        return True
    # ALL CAPS shouting: more than 70% of the letters are uppercase
    letters = [c for c in message if c.isalpha()]
    if len(letters) >= 8 and sum(c.isupper() for c in letters) / len(letters) > 0.7:
        return True
    return False


def check_before_answering(message):
    """Return an escalation reason, or None if the bot should try to answer."""
    if asks_for_human(message):
        return "user_requested_human"
    if is_frustrated(message):
        return "frustrated"
    return None