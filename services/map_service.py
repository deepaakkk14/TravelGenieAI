import requests
import folium
from typing import List, Dict, Tuple, Optional
from database.db_manager import update_attraction_coords, get_connection

PHOTON_URL = "https://photon.komoot.io/api/"
WIKI_GEO_URL = "https://en.wikipedia.org/w/api.php"
OVERPASS_URL = "https://overpass-api.de/api/interpreter"
HEADERS = {"User-Agent": "TravelGenie-CollegeAIProject/1.0"}

# Center coordinates + expected Indian State for strict anti-drift validation
DESTINATION_META = {
    "Coorg": {"center": (12.4244, 75.7382), "state": "Karnataka"},
    "Chikmagalur": {"center": (13.3161, 75.7720), "state": "Karnataka"},
    "Ooty": {"center": (11.4102, 76.6950), "state": "Tamil Nadu"},
    "Mysuru": {"center": (12.2958, 76.6394), "state": "Karnataka"},
    "Gokarna": {"center": (14.5479, 74.3188), "state": "Karnataka"},
}

VERIFIED_SEED_COORDS = {
    "Mandalpatti Peak": (12.5489, 75.7008),
    "Chelavara Falls": (12.2155, 75.6582),
    "Kote Betta Trek": (12.5294, 75.7647),
    "Nalknad Palace": (12.2219, 75.6475),
    "Abbey Falls": (12.4586, 75.7165),
    "Namdroling Monastery (Golden Temple)": (12.4326, 75.9669),
    "Z Point (Kemmangundi)": (13.5396, 75.7592),
    "Jhari Falls (Buttermilk Falls)": (13.4285, 75.7362),
    "Hirekolale Lake": (13.3372, 75.7176),
    "Kyatanamakki Hill Station": (13.2104, 75.3492),
    "Mullayanagiri Peak": (13.3909, 75.7214),
    "Coffee Yatra Museum": (13.3268, 75.7865),
    "Avalanche Lake & Upper Bhavani": (11.2981, 76.5936),
    "Needle Rock Viewpoint (Gudalur)": (11.4742, 76.4945),
    "Cairn Hill Reserve Forest": (11.3879, 76.6871),
    "Catherine Falls (Kotagiri)": (11.4116, 76.8906),
    "Nilgiri Mountain Railway (Toy Train)": (11.4064, 76.6932),
    "Government Botanical Gardens": (11.4191, 76.7115),
    "Venugopala Swamy Temple (KRS Backwaters)": (12.4239, 76.5567),
    "Karanji Lake & Butterfly Park": (12.3027, 76.6736),
    "Balmuri & Edmuri Falls": (12.4087, 76.6631),
    "Folklore Museum (Manasagangotri)": (12.3133, 76.6214),
    "Mysore Palace (Amba Vilas)": (12.3052, 76.6552),
    "Devaraja Market": (12.3125, 76.6512),
    "Yana Caves": (14.5889, 74.5606),
    "Mirjan Fort": (14.4864, 74.4178),
    "Vibhooti Falls": (14.6242, 74.5761),
    "Belekan to Paradise Secret Cove": (14.5162, 74.3361),
    "Five-Beach Cliff Trek (Kudle to Paradise)": (14.5284, 74.3218),
    "Om Beach Sunset Point": (14.5208, 74.3235),
}


def get_destination_center(destination: str) -> Optional[Tuple[float, float]]:
    if destination in DESTINATION_META:
        return DESTINATION_META[destination]["center"]
    try:
        resp = requests.get(
            PHOTON_URL,
            params={"q": f"{destination}, India", "limit": 1},
            headers=HEADERS,
            timeout=4,
        )
        if resp.status_code == 200:
            feats = resp.json().get("features", [])
            if feats:
                lon, lat = feats[0]["geometry"]["coordinates"]
                return float(lat), float(lon)
    except Exception:
        pass
    return None


def _photon_strict_lookup(query_text: str, c_lat: float, c_lon: float, expected_state: str = "") -> Optional[Tuple[float, float]]:
    """
    Queries Komoot Photon and enforces BOTH:
    1) Within ~55 km (0.50 deg) of destination center
    2) Matching Indian state (prevents cross-border pins in Kerala/TN/Goa)
    """
    try:
        resp = requests.get(
            PHOTON_URL,
            params={"q": query_text, "lat": c_lat, "lon": c_lon, "limit": 5},
            headers=HEADERS,
            timeout=3,
        )
        if resp.status_code == 200:
            for feat in resp.json().get("features", []):
                lon, lat = feat["geometry"]["coordinates"]
                props = feat.get("properties", {})
                state = str(props.get("state", "")).lower()

                if abs(lat - c_lat) > 0.52 or abs(lon - c_lon) > 0.52:
                    continue
                if expected_state and state and expected_state.lower() not in state:
                    continue
                return float(lat), float(lon)
    except Exception:
        pass
    return None


def verify_place_with_base(
    place_name: str,
    destination: str,
    nearest_village: str = ""
) -> Optional[Tuple[float, float, str]]:
    """
    Two-tier verification:
    1) Checks exact spot name inside the destination's state & 55 km radius.
    2) If unmapped forest waterfall/trail, falls back to its nearest base village
       so real hidden gems still appear with an accurate trailhead pin.
    Returns (lat, lon, precision_label) or None.
    """
    if place_name in VERIFIED_SEED_COORDS:
        lat, lon = VERIFIED_SEED_COORDS[place_name]
        return lat, lon, "Exact GPS"

    meta = DESTINATION_META.get(destination)
    center = meta["center"] if meta else get_destination_center(destination)
    expected_state = meta["state"] if meta else ""
    if not center:
        return None

    c_lat, c_lon = center
    clean_name = place_name.split("(")[0].strip()

    # Tier 1: Exact landmark lookup
    exact = _photon_strict_lookup(f"{clean_name} {destination}", c_lat, c_lon, expected_state)
    if exact:
        return exact[0], exact[1], "Exact GPS"

    # Tier 2: Nearest motorable village / town trailhead anchor
    if nearest_village:
        base = _photon_strict_lookup(f"{nearest_village} {destination}", c_lat, c_lon, expected_state)
        if base:
            return base[0], base[1], f"Base Village ({nearest_village})"

    return None


def _fetch_fast_overpass_nodes(lat: float, lon: float) -> List[Dict]:
    spots = []
    query = f"""
    [out:json][timeout:8];
    (
      node["waterway"="waterfall"]["name"](around:32000,{lat},{lon});
      node["tourism"~"viewpoint|attraction|museum"]["name"](around:32000,{lat},{lon});
      node["natural"~"peak|cave_entrance|beach"]["name"](around:32000,{lat},{lon});
      node["historic"~"fort|ruins|monument"]["name"](around:32000,{lat},{lon});
    );
    out body 30;
    """
    try:
        resp = requests.post(OVERPASS_URL, data={"data": query}, headers=HEADERS, timeout=9)
        if resp.status_code == 200:
            for el in resp.json().get("elements", []):
                tags = el.get("tags", {})
                name = (tags.get("name:en") or tags.get("name") or "").strip()
                if len(name) < 3:
                    continue
                if tags.get("waterway") == "waterfall":
                    cat = "Waterfall"
                elif tags.get("tourism") == "viewpoint":
                    cat = "Viewpoint"
                elif tags.get("natural") == "peak":
                    cat = "Adventure & Trek"
                elif tags.get("historic") or tags.get("tourism") == "museum":
                    cat = "Culture & Photography"
                else:
                    cat = "Nature & Photography"

                spots.append({
                    "place_name": name,
                    "category": cat,
                    "lat": float(el["lat"]),
                    "lon": float(el["lon"]),
                    "has_wiki": bool(tags.get("wikipedia") or tags.get("wikidata")),
                })
    except Exception:
        pass
    return spots


def fetch_real_osm_spots(destination: str, radius_meters: int = 32000, limit: int = 30) -> Tuple[List[Dict], Optional[str]]:
    center = get_destination_center(destination)
    if not center:
        return [], f"Could not resolve coordinates for '{destination}'."
    lat, lon = center
    spots = _fetch_fast_overpass_nodes(lat, lon)
    return spots[:limit], None


def purge_unverified_spots() -> int:
    conn = get_connection()
    cur = conn.execute("DELETE FROM attractions WHERE latitude IS NULL OR longitude IS NULL")
    deleted = cur.rowcount
    for pname, (lat, lon) in VERIFIED_SEED_COORDS.items():
        conn.execute("UPDATE attractions SET latitude = ?, longitude = ? WHERE place_name = ?", (lat, lon, pname))
    conn.commit()
    conn.close()
    return deleted


def build_attractions_map(
    attractions: List[Dict],
    selected_destination: str = "All"
) -> folium.Map:
    center = get_destination_center(selected_destination) if selected_destination != "All" else (12.65, 75.85)
    center_lat, center_lon = center or (12.65, 75.85)
    zoom = 10 if selected_destination != "All" else 7

    m = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=zoom,
        tiles="https://tile.openstreetmap.org/{z}/{x}/{y}.png",
        attr="OpenStreetMap",
    )

    plotted_coords = []

    for spot in attractions:
        sid = spot.get("id")
        pname = spot["place_name"]
        dest_name = spot.get("destination_name", selected_destination)

        if pname in VERIFIED_SEED_COORDS:
            lat, lon = VERIFIED_SEED_COORDS[pname]
            if sid and (spot.get("latitude") != lat or spot.get("longitude") != lon):
                update_attraction_coords(sid, lat, lon)
        else:
            lat, lon = spot.get("latitude"), spot.get("longitude")
            if lat is None or lon is None:
                verified = verify_place_with_base(pname, dest_name)
                if verified:
                    lat, lon, _ = verified
                    if sid:
                        update_attraction_coords(sid, lat, lon)
                else:
                    continue

        plotted_coords.append((lat, lon))

        is_gem = spot.get("is_hidden_gem", 0) == 1
        needs_permit = spot.get("booking_required", 0) == 1

        if needs_permit:
            pin_color = "red"
            badge = "🏛️ Govt Permit / Booking Required"
        elif is_gem:
            pin_color = "orange"
            badge = "💎 Hidden Gem"
        else:
            pin_color = "blue"
            badge = "📍 Popular Attraction"

        encoded_q = requests.utils.quote(f"{pname}, {dest_name}, India")
        gmaps_url = f"https://www.google.com/maps/search/?api=1&query={encoded_q}"

        popup_html = f"""
        <div style="font-family:sans-serif; width:230px;">
            <div style="font-size:11px; font-weight:700; color:#E86F3A;">{badge}</div>
            <div style="font-size:14px; font-weight:800; margin:3px 0;">{pname}</div>
            <div style="font-size:12px; color:#555;"><b>Category:</b> {spot['category']}</div>
            <div style="font-size:12px; color:#555;"><b>Entry:</b> {spot['entry_fee']}</div>
            <div style="font-size:12px; color:#555;"><b>GPS:</b> {lat:.4f}, {lon:.4f}</div>
            <div style="margin-top:6px;">
                <a href="{gmaps_url}" target="_blank" style="font-size:12px; font-weight:700; color:#1A73E8;">
                    Open in Google Maps ↗
                </a>
            </div>
        </div>
        """

        folium.Marker(
            location=[lat, lon],
            popup=folium.Popup(popup_html, max_width=260),
            tooltip=f"{pname} ({dest_name})",
            icon=folium.Icon(color=pin_color, icon="info-sign"),
        ).add_to(m)

    if len(plotted_coords) >= 2:
        m.fit_bounds(plotted_coords, padding=(30, 30))

    return m