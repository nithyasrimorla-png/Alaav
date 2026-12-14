import re
from ..domain.models import Report

LANDMARKS = [
    ("connaught place", 28.6139, 77.2090),
    ("red fort", 28.6562, 77.2410),
    ("rohini", 28.7041, 77.1025),
    ("akshardham", 28.6127, 77.2773),
]


def parse_rules(text: str) -> dict:
    text_lower = text.lower()
    numbers = [int(v) for v in re.findall(r"\b(\d{1,3})\b", text)]
    headcount = numbers[0] if numbers else None
    place_name = ""
    lat, lon = 28.6139, 77.2090
    for name, landmark_lat, landmark_lon in LANDMARKS:
        if name in text_lower:
            place_name, lat, lon = name.title(), landmark_lat, landmark_lon
            break
    if not place_name:
        place_name = "Unknown synthetic location"
    children = elderly = medical = None
    if re.search(r"\bchildren|bach|bacchon\b", text_lower):
        match = re.search(r"(?:\b)(\d{1,3})\s+(?:children|bach(?:e|chon)?)(?:\b)", text_lower)
        children = int(match.group(1)) if match else None
    if re.search(r"\belderly|buzurg\b", text_lower):
        match = re.search(r"(?:\b)(\d{1,3})\s+(?:elderly|buzurg)(?:\b)", text_lower)
        elderly = int(match.group(1)) if match else None
    if re.search(r"\bmedical|ill|dawai|bimar\b", text_lower):
        match = re.search(r"(?:\b)(\d{1,3})\s+(?:medical|ill|bimar)(?:\b)", text_lower)
        medical = int(match.group(1)) if match else None
    shelter = "none"
    if "no shelter" in text_lower or "bina shelter" in text_lower:
        shelter = "none"
    elif "partial" in text_lower or "adhoora" in text_lower:
        shelter = "partial"
    elif "adequate" in text_lower or "puri" in text_lower:
        shelter = "adequate"
    return {
        "draft": {"lat": lat, "lon": lon, "place_name": place_name, "headcount": headcount,
                  "children": children or 0, "elderly": elderly or 0, "medical": medical or 0,
                  "shelter": shelter, "source": "rules", "confidence": 0.55, "raw_text": text},
        "confidence": {"headcount": 0.8 if headcount is not None else 0.0,
                       "location": 0.8 if place_name != "Unknown synthetic location" else 0.2,
                       "children": 0.8 if children is not None else 0.0,
                       "elderly": 0.8 if elderly is not None else 0.0,
                       "medical": 0.8 if medical is not None else 0.0,
                       "shelter": 0.7},
        "parsed_by": "rules", "synthetic": True,
    }
