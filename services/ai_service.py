import os
import json
from typing import List, Dict, Tuple
from dotenv import load_dotenv
from openai import OpenAI, AuthenticationError, RateLimitError, APIConnectionError, APIError

# Load environment variables from .env
load_dotenv()

GROQ_BASE_URL = "https://api.groq.com/openai/v1"
GROQ_MODEL = "openai/gpt-oss-120b"


# ---------------------------------------------------------
# SAFE CLIENT INITIALIZER
# ---------------------------------------------------------
def get_ai_client() -> Tuple[OpenAI | None, str | None]:
    """Validates Groq API key presence and returns (client, error_message)."""
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key or api_key == "gsk_your_copied_key_here":
        return None, "Groq API key is missing. Add GROQ_API_KEY to your .env file."
    client = OpenAI(api_key=api_key, base_url=GROQ_BASE_URL)
    return client, None


# ---------------------------------------------------------
# 1. FEATURE: AI HIDDEN GEM DISCOVERY
# ---------------------------------------------------------
SUBREGION_HINTS = {
    "Coorg": [
        "Somwarpet, Pushpagiri, Mallalli & Honnamana Kere belt",
        "Virajpet, Kabbe Hills, Iguthappa & Kakabe belt",
        "Kushalnagar, Dubare, Nisargadhama & Harangi backwaters",
        "Pollibetta, Gonikoppal, Iruppu & Brahmagiri foothills",
        "Napoklu, Tadiandamol, Abbey & Galibeedu ridge",
    ],
    "Chikmagalur": [
        "Kemmangundi, Kalhatti Falls, Hebbe Falls & Bababudangiri belt",
        "Mudigere, Devaramane, Ettina Bhuja & Charmadi Ghat belt",
        "Kudremukh, Kalasa, Horanadu & Hanumana Gundi Falls belt",
        "Aldur, Balehonnur, Bhadra River & Kavikal Gandi belt",
    ],
    "Ooty": [
        "Kotagiri, Kodanad Viewpoint, Elk Falls & Longwood Shola",
        "Coonoor, Lamb's Rock, Dolphin's Nose & Law's Falls",
        "Pykara, Wenlock Downs, Glenmorgan & Emerald Dam",
        "Gudalur, Mudumalai fringes, Frog Hill & Masinagudi",
    ],
    "Mysuru": [
        "Srirangapatna, Ranganathittu, Sangama & Gumbaz belt",
        "Nanjangud, Himavad Gopalaswamy Betta & Kabini backwaters",
        "Talakadu, Shivanasamudra (Gaganachukki/Bharachukki) & Somnathpur",
        "Hunsur, Bylakuppe Golden Temple & Nagarhole fringes",
    ],
    "Gokarna": [
        "Kumta, Kagal Fort, Aghanashini Estuary & Nirvana Beach",
        "Ankola, Belekeri, Honey Beach & Shedgeri",
        "Sirsi, Unchalli Falls, Sathodi Falls & Sahasralinga",
        "Honnavar, Eco Beach, Kasarkod & Apsarakonda Falls",
    ],
}


def discover_hidden_gems_ai(
    destination: str,
    existing_places: List[str],
    count: int = 6,
    subregion_index: int = 0
) -> Tuple[List[Dict], str | None]:
    """
    Uses Groq AI with sub-region rotation to discover genuine offbeat waterfalls,
    peaks, and hidden gems—returning nearest_village so remote trails still get
    accurate trailhead GPS pins.
    """
    client, err = get_ai_client()
    if err:
        return [], err

    avoid_str = ", ".join(existing_places) if existing_places else "None"
    zones = SUBREGION_HINTS.get(destination, [f"Outskirts and rural villages around {destination}"])
    focus_zone = zones[subregion_index % len(zones)]

    system_prompt = (
        "You are an expert local travel researcher specializing in genuine offbeat hidden gems "
        "across South India (secluded waterfalls, forest peaks, backwater temples, heritage ruins, quiet lakes). "
        "Focus specifically on the requested Sub-Region Zone so you uncover fresh places not yet listed. "
        "Never repeat places in the 'Already Known' list. "
        "For remote waterfalls or treks, provide the exact 'nearest_village' (motorable town/village in the same district) "
        "so travellers can navigate to the trailhead.\n"
        "Return ONLY valid JSON matching this exact schema:\n"
        '{"gems": [{"place_name": "...", "nearest_village": "Town/Village Name", '
        '"category": "Waterfall | Viewpoint | Adventure & Trek | Nature & Photography | Culture & Photography | Local Experience", '
        '"description": "2-sentence vivid description", "entry_fee": "e.g. Free or ₹30", '
        '"best_time_to_visit": "e.g. 6:30 AM - 9:00 AM", "travel_tip": "Practical local tip"}]}'
    )

    user_prompt = (
        f"Destination: {destination}, India\n"
        f"Target Sub-Region Zone to Explore Now: {focus_zone}\n"
        f"Find {count} genuine offbeat hidden gems in this zone.\n"
        f"Already Known Places (DO NOT repeat any of these): {avoid_str}\n"
        "Respond strictly with the JSON object."
    )

    try:
        completion = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0.75,
        )
        raw_content = completion.choices[0].message.content or "{}"
        data = json.loads(raw_content)
        gems = data.get("gems", [])

        if not gems:
            return [], "AI returned an empty list. Please try again."

        valid_categories = {
            "Waterfall", "Viewpoint", "Adventure & Trek",
            "Nature & Photography", "Culture & Photography", "Local Experience"
        }
        cleaned_gems = []
        for g in gems:
            cat = g.get("category", "Waterfall")
            if cat not in valid_categories:
                cat = "Viewpoint"
            cleaned_gems.append({
                "place_name": str(g.get("place_name", "Hidden Spot")).strip(),
                "nearest_village": str(g.get("nearest_village", destination)).strip(),
                "category": cat,
                "description": str(g.get("description", "")).strip(),
                "entry_fee": str(g.get("entry_fee", "Free")).strip(),
                "best_time_to_visit": str(g.get("best_time_to_visit", "Morning")).strip(),
                "travel_tip": str(g.get("travel_tip", "Check local weather before visiting.")).strip(),
            })

        return cleaned_gems, None

    except AuthenticationError:
        return [], "Invalid Groq API key. Please check GROQ_API_KEY in your .env file."
    except RateLimitError:
        return [], "Groq free rate limit reached. Wait a few seconds and try again."
    except APIConnectionError:
        return [], "Network error: Could not reach Groq AI. Offline database mode active."
    except APIError as e:
        return [], f"AI service error: {str(e)}"
    except Exception as e:
        return [], f"Unexpected error while fetching AI recommendations: {str(e)}"
# ---------------------------------------------------------
# 2. FEATURE: AI PERSONALIZED ITINERARY & BUDGET GENERATOR
# ---------------------------------------------------------
def generate_itinerary_ai(
    origin: str,
    destination: str,
    days: int,
    budget: int,
    travellers: int,
    interests: List[str],
    local_attractions: List[Dict]
) -> Tuple[Dict | None, str | None]:
    """
    Generates a structured day-by-day travel itinerary and 6-category
    INR budget estimate grounded in local SQLite destination data.
    """
    client, err = get_ai_client()
    if err:
        return None, err

    if local_attractions:
        spots_context = "\n".join([
            f"- {a['place_name']} ({a['category']}, {'Hidden Gem' if a['is_hidden_gem'] else 'Popular'}, "
            f"Fee: {a['entry_fee']}, Best Time: {a['best_time_to_visit']})"
            for a in local_attractions
        ])
    else:
        spots_context = "No pre-stored spots; suggest authentic, well-known and offbeat places."

    interests_str = ", ".join(interests) if interests else "Sightseeing, Nature, Local Food"

    system_prompt = (
        "You are TravelGenie, an expert Indian travel planner. Create realistic, geographically logical "
        "day-by-day itineraries tailored to the user's budget, group size, and interests. "
        "Prioritize including places from the provided Local Database Context (especially Hidden Gems matching user interests). "
        "All cost figures must be realistic approximate Indian Rupee (INR) integers for the ENTIRE group combined.\n"
        "Respond ONLY with valid JSON matching this exact structure:\n"
        "{\n"
        '  "trip_title": "Catchy title for the trip",\n'
        '  "overview": "2-sentence summary highlighting how it fits their interests and budget",\n'
        '  "days": [\n'
        "    {\n"
        '      "day": 1,\n'
        '      "theme": "Day 1 Theme",\n'
        '      "food_recommendation": "Specific local dish & eatery style to try with approx cost",\n'
        '      "activities": [\n'
        "        {\n"
        '          "time": "08:30 AM",\n'
        '          "place_name": "Attraction Name",\n'
        '          "activity": "What to do and why it matches their interest",\n'
        '          "travel_time": "Approx travel time from previous stop/town",\n'
        '          "estimated_cost": "e.g. ₹100 total or Free"\n'
        "        }\n"
        "      ]\n"
        "    }\n"
        "  ],\n"
        '  "budget_breakdown": {\n'
        '    "Transportation": 3000,\n'
        '    "Accommodation": 3200,\n'
        '    "Food": 2000,\n'
        '    "Entry Tickets": 400,\n'
        '    "Activities": 800,\n'
        '    "Miscellaneous": 600\n'
        "  },\n"
        '  "packing_tips": ["Tip 1", "Tip 2", "Tip 3"]\n'
        "}"
    )

    user_prompt = (
        f"Plan a {days}-day trip from {origin} to {destination} for {travellers} traveller(s).\n"
        f"Total Target Budget (for all {travellers} travellers combined): ₹{budget}\n"
        f"Traveller Interests: {interests_str}\n\n"
        f"Local Database Context (Curated & Hidden Gems in {destination}):\n{spots_context}\n\n"
        "Include 3 to 4 well-paced activities per day with realistic travel times between attractions. "
        "Return strictly the JSON object."
    )

    try:
        completion = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0.6,
        )
        raw_content = completion.choices[0].message.content or "{}"
        plan = json.loads(raw_content)

        if not plan.get("days") or not plan.get("budget_breakdown"):
            return None, "AI returned an incomplete itinerary structure."

        return plan, None

    except AuthenticationError:
        return None, "Invalid Groq API key. Switching to offline database planner."
    except RateLimitError:
        return None, "Groq rate limit reached. Switching to offline database planner."
    except APIConnectionError:
        return None, "Network offline. Switching to local SQLite planner."
    except APIError as e:
        return None, f"AI service error ({str(e)}). Switching to offline planner."
    except Exception as e:
        return None, f"Unexpected error ({str(e)}). Switching to offline planner."


# ---------------------------------------------------------
# 3. FEATURE: AI TRAVEL ASSISTANT CHATBOT
# ---------------------------------------------------------
def ask_travel_assistant(
    user_message: str,
    chat_history: List[Dict],
    db_summary: str = "",
    active_plan_summary: str = ""
) -> Tuple[str, str | None]:
    """Context-aware multi-turn travel assistant that uses compact bullets and 4096 max_tokens so replies never cut off."""
    client, err = get_ai_client()
    if err:
        return (
            "I'm currently in **Offline Mode** (Groq API unreachable). "
            "You can still explore all saved hidden gems, view maps, and generate offline SQLite itineraries!",
            err,
        )

    system_prompt = (
        "Never use Markdown tables or HTML tags like <br>. Always use clean bullet points and bold headings."
        "You are TravelGenie AI, a helpful, practical Indian travel assistant. "
        "Format itineraries and guides using concise, scannable bullet points and bold headings—avoid wide Markdown tables "
        "so responses stay compact, fast, and never get cut off mid-sentence. "
        "Always finish your complete thought and end with a clear closing summary.\n"
        f"Local SQLite Attractions Available: {db_summary}.\n"
        f"User's Currently Generated Trip Plan: {active_plan_summary or 'None yet'}."
    )

    messages = [{"role": "system", "content": system_prompt}]
    for msg in chat_history[-6:]:
        messages.append({"role": msg["role"], "content": msg["content"]})
    messages.append({"role": "user", "content": user_message})

    try:
        completion = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=messages,
            temperature=0.6,
            max_tokens=4096,
        )
        reply = (completion.choices[0].message.content or "").strip()
        reply = reply.replace("<br>", "\n").replace("<br/>", "\n").replace("<br />", "\n")
        return reply, None
    except RateLimitError:
        return "Groq free rate limit reached for a moment—wait 5 seconds and send your message again.", "RateLimitError"
    except Exception as e:
        return f"Could not reach Groq AI right now ({str(e)}). Try again in a few seconds.", str(e)
# ---------------------------------------------------------
# 4. FEATURE: AI GOVT PERMIT & BOOKING COMPLIANCE ADVISOR
# ---------------------------------------------------------
def check_govt_permits_ai(destination: str, places: List[str]) -> Tuple[List[Dict], str | None]:
    """
    Checks whether a destination or list of attractions requires official Indian
    government permits, e-passes, advance bookings, or specific ID documents.
    """
    client, err = get_ai_client()
    if err:
        return [], err

    places_str = ", ".join(places) if places else destination

    system_prompt = (
        "You are an Indian travel compliance and forest/heritage permit specialist. "
        "Identify any official government bookings, forest trek permits (e.g. Karnataka Forest Dept Aranya Vihaara), "
        "district vehicle e-passes (e.g. Tamil Nadu Nilgiris ePass), ASI monument tickets, or IRCTC bookings "
        "required for the requested destination/places. "
        "Return ONLY valid JSON matching this schema:\n"
        '{"permits": [{"place_or_zone": "...", "mandatory": true, '
        '"official_portal": "https://...", "required_documents": "Exact IDs needed", '
        '"timings_and_rules": "Slot opening hours, cutoff rules, plastic bans"}]}'
    )

    user_prompt = (
        f"Destination: {destination}\n"
        f"Planned Places: {places_str}\n"
        "List the key government permits, booking portals, required documents, and strict rules travellers must follow."
    )

    try:
        completion = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0.3,
        )
        data = json.loads(completion.choices[0].message.content or "{}")
        return data.get("permits", []), None
    except Exception as e:
        return [], f"Could not fetch live AI permit check: {str(e)}"
# ---------------------------------------------------------
# 5. FEATURE: AI CLASSIFICATION & ENRICHMENT OF OSM SPOTS
# ---------------------------------------------------------
def enrich_osm_spots_ai(
    destination: str,
    osm_candidates: List[Dict],
    count: int = 6
) -> Tuple[List[Dict], str | None]:
    """
    Evaluates real GPS-verified OpenStreetMap places, judges whether each is a
    'Hidden Gem' vs 'Popular Spot', and enriches them with descriptions and tips.
    """
    client, err = get_ai_client()
    if err:
        return [], err

    if not osm_candidates:
        return [], f"No new un-added OpenStreetMap points of interest found near {destination}."

    cand_lines = "\n".join([
        f"- {c['place_name']} (Category: {c['category']}, Has_Wikipedia: {c.get('has_wiki', False)})"
        for c in osm_candidates[:20]
    ])

    system_prompt = (
        "You are an Indian travel curator. You are given REAL GPS-verified places from OpenStreetMap. "
        "Select up to the requested count of worthwhile tourist/nature places (skip bus stops, ATMs, or shops). "
        "Judge each selected place honestly: set 'is_hidden_gem' to true ONLY if it is offbeat, quiet, and lesser-known "
        "(usually Has_Wikipedia=False), and false if it is a famous mainstream tourist landmark. "
        "Keep 'place_name' IDENTICAL to the input list.\n"
        "Return ONLY valid JSON:\n"
        '{"places": [{"place_name": "Exact Name", "is_hidden_gem": true, '
        '"category": "Waterfall | Viewpoint | Adventure & Trek | Nature & Photography | Culture & Photography | Local Experience", '
        '"description": "2-sentence vivid description", "entry_fee": "e.g. Free or ₹30", '
        '"best_time_to_visit": "e.g. 6:30 AM - 9:00 AM", "travel_tip": "Practical insider tip"}]}'
    )

    user_prompt = (
        f"Destination: {destination}\n"
        f"Classify and enrich up to {count} places from these verified map locations:\n{cand_lines}"
    )

    try:
        completion = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0.35,
        )
        data = json.loads(completion.choices[0].message.content or "{}")
        places = data.get("places", [])

        coord_lookup = {c["place_name"].lower(): (c["lat"], c["lon"]) for c in osm_candidates}
        enriched = []
        for g in places:
            pname = str(g.get("place_name", "")).strip()
            coords = coord_lookup.get(pname.lower())
            if not coords:
                continue
            enriched.append({
                "place_name": pname,
                "is_hidden_gem": bool(g.get("is_hidden_gem", True)),
                "category": g.get("category", "Viewpoint"),
                "description": str(g.get("description", "")).strip(),
                "entry_fee": str(g.get("entry_fee", "Free")).strip(),
                "best_time_to_visit": str(g.get("best_time_to_visit", "Morning")).strip(),
                "travel_tip": str(g.get("travel_tip", "Check local weather before visiting.")).strip(),
                "lat": coords[0],
                "lon": coords[1],
            })
        return enriched, None
    except Exception as e:
        return [], f"AI classification error: {str(e)}"
# ---------------------------------------------------------
# STANDALONE TERMINAL TEST
# ---------------------------------------------------------
if __name__ == "__main__":
    print("🔍 Testing Free Groq AI connection...")
    gems, error = discover_hidden_gems_ai(
        destination="Coorg",
        existing_places=["Abbey Falls", "Mandalpatti Peak", "Chelavara Falls"],
        count=2
    )
    if error:
        print(f"❌ Error: {error}")
    else:
        print(f"✅ Success! Groq AI discovered {len(gems)} new hidden gems:")
        for g in gems:
            print(f"  - {g['place_name']} ({g['category']}) | Fee: {g['entry_fee']}")
# ---------------------------------------------------------
# 5. FEATURE: AI EXACT GEO-COORDINATE RESOLVER
# ---------------------------------------------------------
def resolve_coordinates_ai(destination: str, place_names: List[str]) -> Dict[str, Tuple[float, float]]:
    """
    Uses Groq AI to fetch accurate real-world GPS coordinates (latitude, longitude)
    for rural Indian attractions missing from OpenStreetMap Nominatim.
    """
    client, err = get_ai_client()
    if err or not place_names:
        return {}

    places_list = "\n".join([f"- {p}" for p in place_names])
    system_prompt = (
        "You are an Indian GIS and geography specialist. Provide accurate real-world WGS84 "
        "latitude and longitude coordinates (4 decimal places) for tourist spots and hidden gems in India. "
        "Return ONLY valid JSON matching:\n"
        '{"coordinates": [{"place_name": "Exact Name", "lat": 12.4244, "lon": 75.7382}]}'
    )
    user_prompt = (
        f"Destination Region: {destination}, India\n"
        f"Places:\n{places_list}\n"
        "Return exact latitude and longitude for each place."
    )

    try:
        completion = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0.1,
        )
        data = json.loads(completion.choices[0].message.content or "{}")
        resolved = {}
        for item in data.get("coordinates", []):
            name = str(item.get("place_name", "")).strip()
            lat = float(item.get("lat", 0))
            lon = float(item.get("lon", 0))
            if name and -90 <= lat <= 90 and -180 <= lon <= 180 and lat != 0:
                resolved[name] = (lat, lon)
        return resolved
    except Exception:
        return {}