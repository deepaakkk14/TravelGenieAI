import sqlite3
import json
import os
import hashlib
from typing import List, Dict, Optional

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "data", "travelgenie.db")
SEED_PATH = os.path.join(BASE_DIR, "data", "seed_data.json")

# Verified Government Permit & Booking Rules for Regulated Spots
GOVT_PERMIT_REGISTRY = {
    "Mandalpatti Peak": {
        "booking_required": 1,
        "booking_portal": "https://aranyavihaara.karnataka.gov.in/",
        "required_docs": "Original Govt Photo ID (Voter ID / Driving License / Passport)",
        "rules_guidelines": "Pushpagiri Reserve buffer zone. Entry 6:00 AM–6:00 PM; only authorized 4x4 jeeps allowed on final stretch; single-use plastic banned."
    },
    "Kote Betta Trek": {
        "booking_required": 1,
        "booking_portal": "https://aranyavihaara.karnataka.gov.in/",
        "required_docs": "Original Govt Photo ID + Digital Trek Permit Receipt",
        "rules_guidelines": "Slots open at 12:00 AM up to 30 days ahead; must book at least 1 day prior; report at forest checkpost before 9:00 AM."
    },
    "Mullayanagiri Peak": {
        "booking_required": 0,
        "booking_portal": "https://chikmagalur.nic.in/",
        "required_docs": "Valid Vehicle RC & Driving License (if self-driving ghat road)",
        "rules_guidelines": "Traffic regulated on weekends/holidays; vehicles restricted past Seethalayangiri during peak rush; plastic-free zone."
    },
    "Avalanche Lake & Upper Bhavani": {
        "booking_required": 1,
        "booking_portal": "https://epass.tnega.org/",
        "required_docs": "TN Nilgiris Vehicle e-Pass QR + Original Govt Photo ID",
        "rules_guidelines": "Outside vehicles require free TN e-Pass; private cars stopped at Avalanche checkpost—only Forest Dept safari buses (8:30 AM–2:30 PM) permitted inside."
    },
    "Nilgiri Mountain Railway (Toy Train)": {
        "booking_required": 1,
        "booking_portal": "https://www.irctc.co.in/",
        "required_docs": "IRCTC E-Ticket + Original Govt Photo ID (Voter ID / Driving License / Passport)",
        "rules_guidelines": "Bookings open 120 days in advance; arrive 30 mins early; no pantry car on board—carry water & snacks; single-use plastic banned in Nilgiris."
    },
    "Mysore Palace (Amba Vilas)": {
        "booking_required": 0,
        "booking_portal": "https://mysorepalace.karnataka.gov.in/",
        "required_docs": "Valid ID for audio-guide deposit (optional)",
        "rules_guidelines": "Open 10:00 AM–5:30 PM; footwear must be deposited outside; photography prohibited inside main palace halls; Sunday illumination 7:00 PM–7:45 PM."
    },
    "Yana Caves": {
        "booking_required": 0,
        "booking_portal": "https://aranyavihaara.karnataka.gov.in/",
        "required_docs": "Govt Photo ID for forest gate logbook entry",
        "rules_guidelines": "Open 7:30 AM–5:00 PM; 1 km forest trek; avoid venturing into deep cave crevices during heavy monsoon; eco-sensitive zone."
    }
}


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Creates tables, runs safe schema migrations, and seeds initial data."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS destinations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            region TEXT NOT NULL,
            tagline TEXT NOT NULL,
            best_time TEXT NOT NULL,
            avg_daily_cost_per_person INTEGER NOT NULL,
            weather TEXT NOT NULL,
            image_url TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS attractions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            destination_id INTEGER NOT NULL,
            place_name TEXT NOT NULL,
            category TEXT NOT NULL,
            is_hidden_gem INTEGER NOT NULL DEFAULT 0,
            description TEXT NOT NULL,
            entry_fee TEXT NOT NULL,
            best_time_to_visit TEXT NOT NULL,
            travel_tip TEXT NOT NULL,
            latitude REAL,
            longitude REAL,
            booking_required INTEGER NOT NULL DEFAULT 0,
            booking_portal TEXT DEFAULT '',
            required_docs TEXT DEFAULT 'Standard Govt Photo ID',
            rules_guidelines TEXT DEFAULT 'Follow local eco-tourism timings and keep the area plastic-free.',
            FOREIGN KEY (destination_id) REFERENCES destinations (id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chat_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT UNIQUE,
            phone TEXT UNIQUE,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS saved_trips (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            destination TEXT NOT NULL,
            trip_title TEXT NOT NULL,
            days_count INTEGER NOT NULL,
            travellers INTEGER NOT NULL,
            user_budget INTEGER NOT NULL,
            plan_json TEXT NOT NULL,
            budget_eval_json TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    """)

    existing_cols = {
        row[1] for row in cursor.execute("PRAGMA table_info(attractions)").fetchall()
    }
    migrations = {
        "latitude": "REAL",
        "longitude": "REAL",
        "booking_required": "INTEGER NOT NULL DEFAULT 0",
        "booking_portal": "TEXT DEFAULT ''",
        "required_docs": "TEXT DEFAULT 'Standard Govt Photo ID'",
        "rules_guidelines": "TEXT DEFAULT 'Follow local eco-tourism timings and keep the area plastic-free.'"
    }
    for col_name, col_def in migrations.items():
        if col_name not in existing_cols:
            cursor.execute(f"ALTER TABLE attractions ADD COLUMN {col_name} {col_def}")

    cursor.execute("SELECT COUNT(*) FROM destinations")
    if cursor.fetchone()[0] == 0 and os.path.exists(SEED_PATH):
        with open(SEED_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)

        for dest in data.get("destinations", []):
            cursor.execute("""
                INSERT INTO destinations (
                    name, region, tagline, best_time,
                    avg_daily_cost_per_person, weather, image_url
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                dest["name"],
                dest["region"],
                dest["tagline"],
                dest["best_time"],
                dest["avg_daily_cost_per_person"],
                dest["weather"],
                dest["image_url"]
            ))
            dest_id = cursor.lastrowid

            for attr in dest.get("attractions", []):
                p_name = attr["place_name"]
                permit = GOVT_PERMIT_REGISTRY.get(p_name, {})
                cursor.execute("""
                    INSERT INTO attractions (
                        destination_id, place_name, category, is_hidden_gem,
                        description, entry_fee, best_time_to_visit, travel_tip,
                        booking_required, booking_portal, required_docs, rules_guidelines
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    dest_id,
                    p_name,
                    attr["category"],
                    attr["is_hidden_gem"],
                    attr["description"],
                    attr["entry_fee"],
                    attr["best_time_to_visit"],
                    attr["travel_tip"],
                    permit.get("booking_required", 0),
                    permit.get("booking_portal", ""),
                    permit.get("required_docs", "Standard Govt Photo ID"),
                    permit.get("rules_guidelines", "Follow local eco-tourism timings and keep the area plastic-free.")
                ))

    for p_name, permit in GOVT_PERMIT_REGISTRY.items():
        cursor.execute("""
            UPDATE attractions
            SET booking_required = ?, booking_portal = ?, required_docs = ?, rules_guidelines = ?
            WHERE place_name = ?
        """, (
            permit["booking_required"],
            permit["booking_portal"],
            permit["required_docs"],
            permit["rules_guidelines"],
            p_name
        ))

    conn.commit()
    conn.close()


def update_attraction_coords(attraction_id: int, lat: float, lon: float) -> None:
    """Caches geocoded latitude/longitude in SQLite so future map loads are instant."""
    conn = get_connection()
    conn.execute(
        "UPDATE attractions SET latitude = ?, longitude = ? WHERE id = ?",
        (lat, lon, attraction_id)
    )
    conn.commit()
    conn.close()


def get_all_destinations() -> List[Dict]:
    init_db()
    conn = get_connection()
    rows = conn.execute("SELECT * FROM destinations ORDER BY id ASC").fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_attractions(
    destination_name: Optional[str] = None,
    category: Optional[str] = None,
    only_hidden_gems: bool = False
) -> List[Dict]:
    init_db()
    conn = get_connection()

    query = """
        SELECT a.*, d.name AS destination_name, d.region
        FROM attractions a
        JOIN destinations d ON a.destination_id = d.id
        WHERE 1=1
    """
    params = []

    if destination_name and destination_name != "All":
        query += " AND d.name = ?"
        params.append(destination_name)

    if category and category != "All":
        query += " AND a.category = ?"
        params.append(category)

    if only_hidden_gems:
        query += " AND a.is_hidden_gem = 1"

    query += " ORDER BY a.booking_required DESC, a.is_hidden_gem DESC, a.id ASC"
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def add_attraction(
    destination_name: str,
    place_name: str,
    category: str,
    description: str,
    entry_fee: str,
    best_time_to_visit: str,
    travel_tip: str,
    is_hidden_gem: bool = True,
    booking_required: bool = False,
    booking_portal: str = "",
    required_docs: str = "Standard Govt Photo ID",
    rules_guidelines: str = "Follow local eco-tourism timings and keep the area plastic-free."
) -> bool:
    init_db()
    conn = get_connection()
    row = conn.execute(
        "SELECT id FROM destinations WHERE name = ?", (destination_name,)
    ).fetchone()

    if not row:
        conn.close()
        return False

    conn.execute("""
        INSERT INTO attractions (
            destination_id, place_name, category, is_hidden_gem,
            description, entry_fee, best_time_to_visit, travel_tip,
            booking_required, booking_portal, required_docs, rules_guidelines
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        row["id"],
        place_name.strip(),
        category,
        1 if is_hidden_gem else 0,
        description.strip(),
        entry_fee.strip() or "Free",
        best_time_to_visit.strip() or "Morning / Evening",
        travel_tip.strip() or "Check local weather before visiting.",
        1 if booking_required else 0,
        booking_portal.strip(),
        required_docs.strip() or "Standard Govt Photo ID",
        rules_guidelines.strip() or "Follow local eco-tourism timings and keep the area plastic-free."
    ))
    conn.commit()
    conn.close()
    return True


def get_chat_history() -> List[Dict]:
    init_db()
    conn = get_connection()
    rows = conn.execute("SELECT role, content FROM chat_messages ORDER BY id ASC").fetchall()
    conn.close()
    if not rows:
        return [{
            "role": "assistant",
            "content": "Hi! I'm **TravelGenie AI** 🧭 Your chat is saved automatically in SQLite. Ask me about hidden waterfalls, packing lists, budgets, or tweaks to your generated trip!"
        }]
    return [dict(r) for r in rows]


def save_chat_message(role: str, content: str) -> None:
    init_db()
    conn = get_connection()
    conn.execute("INSERT INTO chat_messages (role, content) VALUES (?, ?)", (role, content))
    conn.commit()
    conn.close()


def clear_chat_history() -> None:
    init_db()
    conn = get_connection()
    conn.execute("DELETE FROM chat_messages")
    conn.commit()
    conn.close()
def _hash_password(password: str) -> str:
    return hashlib.sha256(password.strip().encode("utf-8")).hexdigest()


def register_user(full_name: str, contact: str, password: str) -> tuple[bool, str, Optional[Dict]]:
    init_db()
    clean_name = full_name.strip()
    clean_contact = contact.strip()

    if not clean_name or not clean_contact or len(password.strip()) < 4:
        return False, "Please fill all fields (password must be at least 4 characters).", None

    is_email = "@" in clean_contact
    email_val = clean_contact.lower() if is_email else None
    phone_val = None if is_email else clean_contact

    if not is_email and (not phone_val.isdigit() or len(phone_val) < 8):
        return False, "Enter a valid email address or phone number (at least 8 digits).", None

    conn = get_connection()
    # Recreate users table if an older NOT NULL schema exists with 0 rows
    cols = {r[1]: r[3] for r in conn.execute("PRAGMA table_info(users)").fetchall()}
    if cols.get("email") == 1 or cols.get("phone") == 1:
        count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        if count == 0:
            conn.execute("DROP TABLE users")
            conn.execute("""
                CREATE TABLE users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    full_name TEXT NOT NULL,
                    email TEXT UNIQUE,
                    phone TEXT UNIQUE,
                    password_hash TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

    if email_val:
        existing = conn.execute("SELECT id FROM users WHERE lower(email) = ?", (email_val,)).fetchone()
    else:
        existing = conn.execute("SELECT id FROM users WHERE phone = ?", (phone_val,)).fetchone()

    if existing:
        conn.close()
        return False, "An account with this email or phone number already exists.", None

    cur = conn.execute(
        "INSERT INTO users (full_name, email, phone, password_hash) VALUES (?, ?, ?, ?)",
        (clean_name, email_val, phone_val, _hash_password(password))
    )
    conn.commit()
    user_id = cur.lastrowid
    conn.close()
    return True, "Account created successfully!", {
        "id": user_id,
        "full_name": clean_name,
        "email": email_val or "",
        "phone": phone_val or ""
    }


def authenticate_user(identifier: str, password: str) -> tuple[bool, str, Optional[Dict]]:
    init_db()
    clean_id = identifier.strip()
    if not clean_id or not password.strip():
        return False, "Enter your email/phone and password.", None

    conn = get_connection()
    row = conn.execute(
        "SELECT id, full_name, email, phone, password_hash FROM users WHERE lower(email) = ? OR phone = ?",
        (clean_id.lower(), clean_id)
    ).fetchone()
    conn.close()

    if not row or row["password_hash"] != _hash_password(password):
        return False, "Invalid email/phone or password.", None

    return True, f"Welcome back, {row['full_name']}!", {
        "id": row["id"],
        "full_name": row["full_name"],
        "email": row["email"] or "",
        "phone": row["phone"] or ""
    }

def save_user_trip(
    user_id: int,
    destination: str,
    trip_title: str,
    days_count: int,
    travellers: int,
    user_budget: int,
    plan_data: Dict,
    budget_eval_data: Dict
) -> bool:
    init_db()
    conn = get_connection()
    conn.execute("""
        INSERT INTO saved_trips (
            user_id, destination, trip_title, days_count,
            travellers, user_budget, plan_json, budget_eval_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        user_id,
        destination,
        trip_title,
        days_count,
        travellers,
        user_budget,
        json.dumps(plan_data),
        json.dumps(budget_eval_data)
    ))
    conn.commit()
    conn.close()
    return True


def get_user_trips(user_id: int) -> List[Dict]:
    init_db()
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM saved_trips WHERE user_id = ? ORDER BY id DESC",
        (user_id,)
    ).fetchall()
    conn.close()
    trips = []
    for r in rows:
        item = dict(r)
        item["plan_data"] = json.loads(item["plan_json"])
        item["budget_eval_data"] = json.loads(item["budget_eval_json"])
        trips.append(item)
    return trips


def delete_user_trip(trip_id: int, user_id: int) -> None:
    init_db()
    conn = get_connection()
    conn.execute("DELETE FROM saved_trips WHERE id = ? AND user_id = ?", (trip_id, user_id))
    conn.commit()
    conn.close()