from __future__ import annotations

from typing import Any


class ReviewsTool:
    def __init__(self, mcp_client: Any) -> None:
        self._mcp_client = mcp_client

    def fetch(self, property_id: str, limit: int = 50) -> dict[str, list[dict[str, Any]]]:
        result = self._mcp_client.call_tool("mcp_reviews", {"property_id": property_id, "limit": limit})
        structured = result.get("structuredContent") or {}
        reviews = structured.get("reviews") or []
        return {"reviews": [self._normalize(review) for review in reviews]}

    def _normalize(self, review: dict[str, Any]) -> dict[str, Any]:
        normalized = dict(review)
        normalized["id"] = str(review.get("id"))
        normalized["rating"] = float(review.get("rating", 0))
        normalized["text"] = str(review.get("text") or "")
        normalized["source"] = "mcp_reviews"
        return normalized


def summarize_reviews(reviews: list[dict[str, Any]]) -> dict[str, Any]:
    highlights: dict[str, list[dict[str, str]]] = {}
    for review in reviews:
        review_id = str(review.get("id"))
        text = str(review.get("text") or "")
        lower = text.lower()
        if any(term in lower for term in ["clean", "spotless"]):
            highlights.setdefault("cleanliness", []).append({"claim": text, "source_review_id": review_id})
        if any(term in lower for term in ["amenity", "amenities", "dock", "kayak", "kitchen"]):
            highlights.setdefault("amenities", []).append({"claim": text, "source_review_id": review_id})
        if any(term in lower for term in ["experience", "kids", "family", "host"]):
            highlights.setdefault("guest_experience", []).append({"claim": text, "source_review_id": review_id})

    ratings = [float(review.get("rating", 0)) for review in reviews if review.get("rating") is not None]
    overall_rating = sum(ratings) / len(ratings) if ratings else 0.0
    return {
        "summary": "Guests highlight the most repeated supported themes from the fetched reviews.",
        "highlights": highlights,
        "overall_rating": overall_rating,
    }

