from __future__ import annotations


def user_scope_for(user_id: str | None, session_id: str) -> str:
    clean_user = (user_id or "").strip()
    if clean_user:
        return f"user:{clean_user}"
    return f"anon:{session_id}"


def infer_persona_label(message: str) -> str:
    text = message.lower()
    if any(term in text for term in ["pet", "dog", "dogs", "cat", "fenced"]):
        return "Pet-Friendly"
    if any(term in text for term in ["anniversary", "romantic", "couple", "honeymoon"]):
        return "Romantic Getaway"
    if any(term in text for term in ["grandparents", "multi", "multigenerational", "all ages"]):
        return "Multigenerational"
    if any(term in text for term in ["reunion", "family", "kids", "children"]):
        return "Family Reunion"
    if any(term in text for term in ["hike", "boating", "fishing", "adventure", "outdoor"]):
        return "Outdoor Adventure"
    return "Unknown"

