"""Detail extraction: Hindi/English free text -> structured JSON.

Rule-based keyword extraction so the demo runs offline with no API key.
If OPENAI_API_KEY is set, `extract_with_llm()` shows the LangChain
structured-output version (same JSON shape) - see README.
"""

APPLIANCES = {
    "fridge": ["fridge", "refrigerator", "फ्रिज"],
    "ac": ["ac", "air conditioner", "एसी"],
    "washing_machine": ["washing machine", "washer", "वॉशिंग मशीन"],
    "tv": ["tv", "television", "टीवी"],
    "microwave": ["microwave", "माइक्रोवेव"],
    "geyser": ["geyser", "water heater", "गीजर"],
}

PROBLEMS = {
    "not_cooling": ["not cooling", "cooling nahi", "ठंडा नहीं", "thanda nahi"],
    "not_working": ["not working", "band hai", "बंद है", "chal nahi", "not turning on"],
    "water_leakage": ["leak", "paani", "पानी", "water coming"],
    "noise": ["noise", "awaaz", "आवाज़", "sound"],
    "burning_smell": ["burning smell", "jalne ki smell", "जलने की", "smoke", "धुआं"],
}

# Exact slots we offer. Vague words map to a part of day, low confidence.
EXACT_SLOTS = {"9": "09:00", "09:00": "09:00", "11": "11:00", "11:00": "11:00",
               "1 baje": "13:00", "13:00": "13:00", "3 baje": "15:00",
               "15:00": "15:00", "5 baje": "17:00", "17:00": "17:00"}
VAGUE_SLOTS = {"morning": "morning", "subah": "morning", "सुबह": "morning",
               "afternoon": "afternoon", "dopahar": "afternoon", "दोपहर": "afternoon",
               "after lunch": "afternoon", "lunch ke baad": "afternoon",
               "evening": "evening", "shaam": "evening", "शाम": "evening",
               "sometime": "unspecified", "maybe": "unspecified", "kabhi bhi": "unspecified"}

URGENT_WORDS = ["burning", "smoke", "धुआं", "जलने", "sparks", "current lag", "shock"]
NOT_HOME = ["not be home", "ghar par nahi", "घर पर नहीं", "bahar hoon", "not home",
            "actually", "nahi aa paunga", "नहीं आ पाऊंगा"]
DO_NOT_CALL = ["do not call", "don't call", "call mat karo", "कॉल मत करो", "stop calling"]


def _find(text, table):
    import re
    text = text.lower()
    for label, words in table.items():
        for w in words:
            # word-boundary for English (so "ac" doesn't match "machine")
            if w.isascii():
                if re.search(r"\b" + re.escape(w) + r"\b", text):
                    return label
            elif w in text:
                return label
    return None


def extract_details(text: str) -> dict:
    """Free text -> {appliance, problem, landmark, preferred_slot, slot_confidence}"""
    t = (text or "").lower()

    slot, confidence = None, "none"
    for word, exact in EXACT_SLOTS.items():
        if word in t:
            slot, confidence = exact, "high"
            break
    if slot is None:
        for word, part_of_day in VAGUE_SLOTS.items():
            if word in t:
                slot, confidence = part_of_day, "low"
                break

    landmark = None
    if "ke paas" in t:  # Hindi order: "City Mall ke paas" = near City Mall
        before = t.split("ke paas", 1)[0].strip().split(",")[-1].strip()
        landmark = " ".join(before.split()[-3:])
    else:
        for marker in ("near ", "opposite ", "saamne "):
            if marker in t:
                landmark = t.split(marker, 1)[1].strip().split(".")[0].split(",")[0][:40]
                break

    return {
        "appliance": _find(t, APPLIANCES),
        "problem": _find(t, PROBLEMS),
        "landmark": landmark,
        "preferred_slot": slot,
        "slot_confidence": confidence,
        "urgent": any(w in t for w in URGENT_WORDS),
        "not_home": any(w in t for w in NOT_HOME),
        "do_not_call": any(w in t for w in DO_NOT_CALL),
    }


def extract_with_llm(text: str):  # pragma: no cover - needs an API key
    """LangChain structured-output version (used only if a key is set)."""
    from langchain_openai import ChatOpenAI
    from pydantic import BaseModel, Field

    class Details(BaseModel):
        appliance: str = Field(description="fridge/ac/washing_machine/tv/microwave/geyser")
        problem: str
        landmark: str
        preferred_slot: str = Field(description="HH:MM or morning/afternoon/evening")

    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
    return llm.with_structured_output(Details).invoke(
        f"Extract repair-visit details from this Hindi/English text: {text}")
