from __future__ import annotations

from typing import Any


def build_itinerary(attractions: list[dict[str, Any]], preferences: dict[str, Any]) -> dict[str, Any]:
    days_count = max(1, int(preferences.get("days", 1)))
    days: list[dict[str, Any]] = [{"day": day_number, "items": []} for day_number in range(1, days_count + 1)]

    for index, attraction in enumerate(attractions):
        day = days[index % days_count]
        items = day["items"]
        if not isinstance(items, list):
            raise ValueError("itinerary day items must be a list")
        items.append(
            {
                "time": "morning" if len(items) == 0 else "afternoon",
                "attraction_id": str(attraction.get("id") or attraction.get("place_id") or attraction.get("name")),
                "name": attraction.get("name", "Lake activity"),
                "notes": "Use this stop to shape the trip, then choose nearby accommodations.",
            }
        )

    return {"days": days, "suggested_next_action": "show_accommodations"}

