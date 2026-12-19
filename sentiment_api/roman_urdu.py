"""Small Roman Urdu add-on for VADER (valence scale -4..+4).
Starter lexicon - extend it with your own words; it is the easiest way to improve accuracy."""
import re

LEXICON = {
    # positive
    "acha": 1.9, "achha": 1.9, "accha": 1.9, "achi": 1.9, "acchi": 1.9, "zabardast": 3.0, "kamaal": 2.8,
    "behtareen": 3.2, "behtar": 2.0, "shandar": 3.0, "lajawab": 3.0, "mast": 2.0, "pyara": 2.3, "pyari": 2.3,
    "khush": 2.4, "khushi": 2.4, "maza": 2.0, "mazedar": 2.2, "shukriya": 2.0, "mubarak": 2.4,
    "mashallah": 2.5, "wah": 2.0, "umda": 2.6, "kamyab": 2.6, "pasand": 1.8, "mohabbat": 2.8, "dilchasp": 2.2,
    # negative
    "bura": -2.3, "buri": -2.3, "bakwas": -2.8, "ghatia": -2.8, "kharab": -2.4, "bekar": -2.4,
    "dukh": -2.2, "udaas": -2.0, "ghussa": -2.0, "nafrat": -3.0, "pareshan": -2.0, "afsos": -2.0,
    "zalim": -2.7, "jhoot": -2.2, "dhoka": -3.0, "nakaam": -2.5, "mushkil": -1.5, "rona": -1.8,
    "bewakoof": -2.6, "faltu": -2.2, "gandi": -2.4, "ganda": -2.4,
}

# words that flip meaning (VADER only looks at words BEFORE the target word)
NEGATORS = {"nahi", "nhi", "nahin", "nai", "mat"}

_AFTER_NEG = re.compile(r"\b(\w+)\s+(nahi|nhi|nahin|nai)\b", re.I)


def normalize(text: str) -> str:
    """Urdu puts the negation AFTER the word ('acha nahi'); move it before ('nahi acha')."""
    return _AFTER_NEG.sub(r"\2 \1", text)
