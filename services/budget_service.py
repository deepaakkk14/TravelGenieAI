from typing import Dict, List


def evaluate_budget(
    user_budget: int,
    estimated_breakdown: Dict[str, int],
    travellers: int,
    days: int
) -> Dict:
    """
    Validates AI or fallback cost estimates against the user's budget
    and calculates category percentages and status flags.
    """
    categories = [
        "Transportation",
        "Accommodation",
        "Food",
        "Entry Tickets",
        "Activities",
        "Miscellaneous"
    ]

    cleaned_breakdown = {}
    for cat in categories:
        val = estimated_breakdown.get(cat, 0)
        try:
            cleaned_breakdown[cat] = max(0, int(val))
        except (ValueError, TypeError):
            cleaned_breakdown[cat] = 0

    total_estimated = sum(cleaned_breakdown.values())
    difference = user_budget - total_estimated
    per_person_cost = round(total_estimated / max(1, travellers))
    per_day_cost = round(total_estimated / max(1, days))

    if total_estimated <= user_budget * 0.92:
        status = "Within Budget"
        status_color = "#1E7E34"
        status_bg = "#E8F5E9"
        advice = f"Comfortable plan! You have roughly ₹{difference:,} left as a safety buffer."
    elif total_estimated <= user_budget:
        status = "Tight Fit (Within Budget)"
        status_color = "#B26A00"
        status_bg = "#FFF8E1"
        advice = f"Fits your ₹{user_budget:,} limit with ₹{difference:,} to spare. Book stays early."
    else:
        status = "Over Budget"
        status_color = "#C62828"
        status_bg = "#FFEBEE"
        advice = (
            f"Estimated cost exceeds your budget by ₹{abs(difference):,}. "
            "Consider KSRTC/train travel, hostel/homestay options, or free viewpoints."
        )

    percentages = {}
    for cat, amount in cleaned_breakdown.items():
        percentages[cat] = round((amount / total_estimated) * 100) if total_estimated > 0 else 0

    return {
        "user_budget": user_budget,
        "total_estimated": total_estimated,
        "difference": difference,
        "per_person_cost": per_person_cost,
        "per_day_cost": per_day_cost,
        "status": status,
        "status_color": status_color,
        "status_bg": status_bg,
        "advice": advice,
        "breakdown": cleaned_breakdown,
        "percentages": percentages,
    }


def generate_offline_fallback_plan(
    origin: str,
    destination: str,
    days: int,
    travellers: int,
    budget: int,
    daily_cost_per_person: int,
    local_attractions: List[Dict]
) -> Dict:
    """
    Deterministic offline fallback planner using local SQLite records
    when Groq AI is unavailable or offline.
    """
    base_total = daily_cost_per_person * days * travellers
    target_total = min(base_total, int(budget * 0.95)) if budget > 0 else base_total
    target_total = max(target_total, 1500 * travellers)

    breakdown = {
        "Transportation": round(target_total * 0.30),
        "Accommodation": round(target_total * 0.32),
        "Food": round(target_total * 0.20),
        "Entry Tickets": round(target_total * 0.06),
        "Activities": round(target_total * 0.07),
        "Miscellaneous": round(target_total * 0.05),
    }

    day_plans = []
    attr_pool = local_attractions if local_attractions else []
    idx = 0

    for d in range(1, days + 1):
        activities = []
        slots = [
            ("08:30 AM", "Morning Exploration", "30–45 mins from town center"),
            ("01:30 PM", "Afternoon Scenic Stop", "25 mins from previous stop"),
            ("04:45 PM", "Sunset & Local Walk", "20 mins local transit"),
        ]
        for time_str, default_title, travel_time in slots:
            if attr_pool:
                spot = attr_pool[idx % len(attr_pool)]
                idx += 1
                gem_tag = " [Hidden Gem]" if spot.get("is_hidden_gem") else ""
                activities.append({
                    "time": time_str,
                    "place_name": f"{spot['place_name']}{gem_tag}",
                    "activity": spot["description"],
                    "travel_time": travel_time,
                    "estimated_cost": spot["entry_fee"],
                })
            else:
                activities.append({
                    "time": time_str,
                    "place_name": f"{destination} {default_title}",
                    "activity": f"Explore popular viewpoints and local streets in {destination}.",
                    "travel_time": travel_time,
                    "estimated_cost": "Free – ₹100",
                })

        day_plans.append({
            "day": d,
            "theme": f"Day {d}: Discovering {destination}",
            "food_recommendation": f"Try authentic regional thali and local filter coffee/snacks in {destination} (~₹250/person).",
            "activities": activities,
        })

    return {
        "trip_title": f"{days}-Day {destination} Getaway from {origin}",
        "overview": f"Offline SQLite-curated itinerary for {travellers} traveller(s) exploring {destination}.",
        "days": day_plans,
        "budget_breakdown": breakdown,
        "packing_tips": [
            "Comfortable walking shoes with good grip",
            "Light jacket or windcheater for cool mornings/evenings",
            "Reusable water bottle, power bank, and small cash notes for rural entry gates",
        ],
    }