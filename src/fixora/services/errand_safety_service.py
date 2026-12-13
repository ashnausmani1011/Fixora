
import re

# Conservative examples only; this is a product safety gate, not legal advice.
_BLOCKED_PATTERNS = (
    r"\b(weapon|firearm|gun|ammunition|explosives?|bomb)\b",
    r"\b(illegal drugs?|narcotics?|controlled substances?)\b",
    r"\b(stolen goods?|smuggle|contraband)\b",
    r"\b(collect|deliver|pick up).{0,30}\b(passwords?|bank otps?|one[- ]time passwords?)\b",
    r"\b(passports?|aadhaar|pan cards?|government id|bank cards?)\b",
)


def validate_personal_errand(description: str) -> None:
    text = description.casefold()
    if any(re.search(pattern, text) for pattern in _BLOCKED_PATTERNS):
        raise ValueError(
            "This errand cannot be accepted because it may involve unsafe or restricted items."
        )
