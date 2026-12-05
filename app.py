import urllib.parse
import streamlit as st
import streamlit.components.v1 as components
from streamlit_folium import st_folium
from database.db_manager import (
    get_all_destinations,
    get_attractions,
    add_attraction,
    update_attraction_coords,
    get_chat_history,
    save_chat_message,
    clear_chat_history,
    register_user,
    authenticate_user,
    save_user_trip,
    get_user_trips,
    delete_user_trip,
)
from services.ai_service import (
    discover_hidden_gems_ai,
    generate_itinerary_ai,
    ask_travel_assistant,
    check_govt_permits_ai,
)
from services.budget_service import evaluate_budget, generate_offline_fallback_plan
from services.map_service import (
    build_attractions_map,
    purge_unverified_spots,
    verify_place_with_base,
)

# ---------------------------------------------------------
# 1. PAGE CONFIGURATION & GLOBAL SPRING-POP BENTO CSS
# ---------------------------------------------------------
st.set_page_config(
    page_title="TravelGenie | AI Travel Planner",
    page_icon="🧭",
    layout="wide",
    initial_sidebar_state="collapsed"
)

st.markdown("""
<style>
    .stApp {
        background-color: #F5F4F0;
        color: #141414;
    }
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    .block-container {
        padding-top: 1.4rem;
        padding-bottom: 2rem;
        max-width: 1380px;
    }
    .bento-card {
        background-color: #FFFFFF;
        border-radius: 24px;
        padding: 22px;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.03);
        border: 1px solid #ECEAE4;
        margin-bottom: 16px;
        transition: transform 0.28s cubic-bezier(0.22, 1, 0.36, 1),
                    box-shadow 0.28s cubic-bezier(0.22, 1, 0.36, 1),
                    border-color 0.28s ease;
    }
    .bento-card:hover {
        transform: translateY(-4px) scale(1.012);
        box-shadow: 0 14px 32px rgba(20, 20, 20, 0.08);
        border-color: rgba(232, 111, 58, 0.35);
    }
    .bento-card:active {
        transform: scale(0.992);
    }
    .pill-badge {
        display: inline-block;
        background-color: #F5F4F0;
        color: #141414;
        padding: 5px 13px;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 600;
        border: 1px solid #E5E2DC;
        margin-right: 6px;
    }
    .pill-accent {
        display: inline-block;
        background-color: #FFF0E8;
        color: #E86F3A;
        padding: 5px 13px;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 600;
    }
    .pill-gem {
        display: inline-block;
        background-color: #141414;
        color: #FFFFFF;
        padding: 4px 12px;
        border-radius: 999px;
        font-size: 0.76rem;
        font-weight: 600;
    }
    div.stButton > button {
        background-color: #141414;
        color: #FFFFFF;
        border-radius: 999px;
        border: none;
        padding: 0.48rem 0.6rem;
        font-size: 0.82rem;
        font-weight: 600;
        white-space: nowrap;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
        transition: transform 0.22s cubic-bezier(0.22, 1, 0.36, 1),
                    background-color 0.2s ease,
                    box-shadow 0.22s ease;
    }
    div.stButton > button:hover {
        background-color: #E86F3A;
        color: #FFFFFF;
        transform: translateY(-2px) scale(1.035);
        box-shadow: 0 8px 20px rgba(232, 111, 58, 0.32);
    }
    div.stButton > button:active {
        transform: scale(0.96);
        box-shadow: 0 2px 6px rgba(232, 111, 58, 0.2);
    }
    .timeline-row {
        display: flex;
        align-items: center;
        justify-content: space-between;
        background-color: #F8F7F4;
        border: 1px solid #ECEAE4;
        border-radius: 999px;
        padding: 10px 16px;
        margin-bottom: 8px;
        font-size: 0.88rem;
        transition: transform 0.22s cubic-bezier(0.22, 1, 0.36, 1),
                    background-color 0.2s ease,
                    box-shadow 0.2s ease;
    }
    .timeline-row:hover {
        transform: translateX(4px) scale(1.015);
        background-color: #FFF8F4;
        border-color: rgba(232, 111, 58, 0.35);
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.04);
    }
    .timeline-time {
        color: #78756E;
        font-weight: 600;
        font-size: 0.8rem;
    }
    .timeline-title {
        font-weight: 600;
        color: #141414;
    }
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------
# 2. LOAD DESTINATIONS & DISTINCT REAL-PLACE SLIDESHOW DATA
# ---------------------------------------------------------
DESTINATIONS_LIST = get_all_destinations()
DEST_MAP = {d["name"]: d for d in DESTINATIONS_LIST}

DESTINATION_SLIDES = {
    "Coorg": [
        {
            "title": "Abbey Falls, Madikeri",
            "subtitle": "70-ft cascade surrounded by private coffee & spice plantations",
            "image": "https://images.unsplash.com/photo-1593693397690-362cb9666fc2?auto=format&fit=crop&w=1000&q=80"
        },
        {
            "title": "Mandalpatti Peak (Pushpagiri Reserve)",
            "subtitle": "360° misty Western Ghats grassland ridge • 4x4 Jeep Trail",
            "image": "https://images.unsplash.com/photo-1506744038136-46273834b3fb?auto=format&fit=crop&w=1000&q=80"
        },
        {
            "title": "Namdroling Monastery (Golden Temple)",
            "subtitle": "Bylakuppe's iconic Tibetan Buddhist golden statues & prayer halls",
            "image": "https://images.unsplash.com/photo-1544735716-392fe2489ffa?auto=format&fit=crop&w=1000&q=80"
        },
        {
            "title": "Raja's Seat & Coffee Estates",
            "subtitle": "Panoramic valley views over misty Kodagu hills at dusk",
            "image": "https://images.unsplash.com/photo-1501785888041-af3ef285b470?auto=format&fit=crop&w=1000&q=80"
        },
    ],
    "Chikmagalur": [
        {
            "title": "Mullayanagiri Peak (1,930 m)",
            "subtitle": "Highest peak in Karnataka with cloud-level ridge views",
            "image": "https://images.unsplash.com/photo-1464822759023-fed622ff2c3b?auto=format&fit=crop&w=1000&q=80"
        },
        {
            "title": "Hirekolale Lake",
            "subtitle": "Serene mountain-framed reservoir with Baba Budangiri backdrop",
            "image": "https://images.unsplash.com/photo-1439066615861-d1af74d74000?auto=format&fit=crop&w=1000&q=80"
        },
        {
            "title": "Hebbe & Jhari Forest Waterfalls",
            "subtitle": "Two-tiered coffee-estate waterfalls tucked inside Bhadra reserve",
            "image": "https://images.unsplash.com/photo-1432405972618-c60b225b8f9?auto=format&fit=crop&w=1000&q=80"
        },
    ],
    "Ooty": [
        {
            "title": "Nilgiri Mountain Railway & Tea Hills",
            "subtitle": "UNESCO World Heritage mountain route through misty tea estates",
            "image": "https://images.unsplash.com/photo-1589182373726-e4f658ab50f0?auto=format&fit=crop&w=1000&q=80"
        },
        {
            "title": "Government Botanical Gardens",
            "subtitle": "55-acre terraced hillside gardens established in 1848",
            "image": "https://images.unsplash.com/photo-1585320806297-9794b3e4eeae?auto=format&fit=crop&w=1000&q=80"
        },
        {
            "title": "Avalanche & Emerald Lakes",
            "subtitle": "Protected Nilgiri biosphere shola forest & tranquil waters",
            "image": "https://images.unsplash.com/photo-1501785888041-af3ef285b470?auto=format&fit=crop&w=1000&q=80"
        },
    ],
    "Mysuru": [
        {
            "title": "Mysore Palace (Amba Vilas)",
            "subtitle": "Indo-Saracenic royal residence illuminated by 97,000 bulbs",
            "image": "https://images.unsplash.com/photo-1590766940554-634a7ed41450?auto=format&fit=crop&w=1000&q=80"
        },
        {
            "title": "Venugopala Swamy Temple (KRS Backwaters)",
            "subtitle": "12th-century Hoysala stone architecture beside calm waters",
            "image": "https://images.unsplash.com/photo-1582510003544-4d00b7f74220?auto=format&fit=crop&w=1000&q=80"
        },
        {
            "title": "Balmuri Falls & Brindavan Gardens",
            "subtitle": "Scenic Cauvery river cascades and terraced evening fountains",
            "image": "https://images.unsplash.com/photo-1470071459604-3b5ec3a7fe05?auto=format&fit=crop&w=1000&q=80"
        },
    ],
    "Gokarna": [
        {
            "title": "Om Beach & Kudle Cliff Trail",
            "subtitle": "Naturally Om-shaped shoreline & scenic coastal trekking route",
            "image": "https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=1000&q=80"
        },
        {
            "title": "Yana Caves (Sahyadri Forest)",
            "subtitle": "Towering 120-meter black crystalline karst rock monoliths",
            "image": "https://images.unsplash.com/photo-1518709268805-4e9042af9f23?auto=format&fit=crop&w=1000&q=80"
        },
        {
            "title": "Mirjan Fort & Paradise Cove",
            "subtitle": "16th-century moss-covered laterite fort & hidden coastal coves",
            "image": "https://images.unsplash.com/photo-1519046904884-53103b34b206?auto=format&fit=crop&w=1000&q=80"
        },
    ],
}

SAMPLE_SCHEDULES = {
    "Coorg": {
        "budget": {"total": "₹9,000", "transport": 32, "stay": 35, "food": 21, "entry": 12},
        "days": {
            1: [("08:30 AM", "Abbey Falls • ₹50"), ("01:00 PM", "Coorg Cuisine Lunch • ₹450"), ("04:30 PM", "Raja's Seat Sunset • ₹20")],
            2: [("06:30 AM", "Mandalpatti Jeep Trail • ₹600"), ("12:30 PM", "Coffee Plantation Walk • ₹200"), ("04:00 PM", "Chelavara Falls • ₹30")],
            3: [("09:00 AM", "Namdroling Monastery • Free"), ("01:30 PM", "Kushalnagar Spice Market"), ("05:00 PM", "Return Drive to Bengaluru")]
        }
    },
    "Chikmagalur": {
        "budget": {"total": "₹8,400", "transport": 30, "stay": 36, "food": 22, "entry": 12},
        "days": {
            1: [("07:00 AM", "Mullayanagiri Peak Trek • Free"), ("01:00 PM", "Malnad Estate Lunch • ₹400"), ("04:30 PM", "Hirekolale Lake Sunset • Free")],
            2: [("08:30 AM", "Jhari Falls Jeep Safari • ₹500"), ("01:30 PM", "Baba Budangiri Hills • Free"), ("04:30 PM", "Z Point Ridge Trail • ₹50")],
            3: [("09:30 AM", "Coffee Museum • ₹50"), ("12:30 PM", "Local Filter Coffee Stop"), ("04:00 PM", "Return Journey")]
        }
    },
    "Ooty": {
        "budget": {"total": "₹10,500", "transport": 34, "stay": 34, "food": 20, "entry": 12},
        "days": {
            1: [("09:00 AM", "Botanical Gardens • ₹50"), ("01:00 PM", "Nilgiri Bakery & Tea • ₹350"), ("04:00 PM", "Ooty Lake Boating • ₹250")],
            2: [("08:30 AM", "Avalanche Lake Safari • ₹200"), ("01:30 PM", "Pine Forest Trail • ₹20"), ("04:00 PM", "Needle Rock Viewpoint • ₹30")],
            3: [("09:15 AM", "Nilgiri Toy Train Ride • ₹200"), ("01:30 PM", "Coonoor Tea Estate • ₹50"), ("05:00 PM", "Return Trip")]
        }
    },
    "Mysuru": {
        "budget": {"total": "₹7,200", "transport": 26, "stay": 34, "food": 25, "entry": 15},
        "days": {
            1: [("09:30 AM", "Mysore Palace Tour • ₹100"), ("01:00 PM", "Mylari Masala Dosa • ₹200"), ("05:00 PM", "Venugopala Swamy Temple • Free")],
            2: [("08:30 AM", "Karanji Lake Aviary • ₹50"), ("12:30 PM", "Devaraja Spice Market • Free"), ("04:30 PM", "Chamundi Hills Sunset • Free")],
            3: [("09:00 AM", "St. Philomena's Cathedral • Free"), ("12:30 PM", "Silk Weaving Factory • Free"), ("04:30 PM", "Return Train")]
        }
    },
    "Gokarna": {
        "budget": {"total": "₹9,600", "transport": 35, "stay": 33, "food": 24, "entry": 8},
        "days": {
            1: [("08:30 AM", "Kudle Beach Walk • Free"), ("01:00 PM", "Cliffside Shack Lunch • ₹500"), ("05:00 PM", "Om Beach Sunset • Free")],
            2: [("07:30 AM", "Five-Beach Cliff Trek • Free"), ("01:30 PM", "Boat Ride Return • ₹300"), ("04:30 PM", "Mirjan Fort • ₹25")],
            3: [("08:30 AM", "Yana Caves Forest Trail • ₹50"), ("01:30 PM", "Coastal Thali Lunch • ₹300"), ("06:00 PM", "Overnight Bus Return")]
        }
    }
}

# ---------------------------------------------------------
# 3. SESSION STATE INITIALIZATION
# ---------------------------------------------------------
if "current_user" not in st.session_state:
    st.session_state.current_user = None
if "page" not in st.session_state:
    st.session_state.page = "Home"
if "selected_dest" not in st.session_state:
    st.session_state.selected_dest = "Coorg"
if "gems_filter_dest" not in st.session_state:
    st.session_state.gems_filter_dest = "All"
if "preview_day" not in st.session_state:
    st.session_state.preview_day = 1
if "prefill_prompt" not in st.session_state:
    st.session_state.prefill_prompt = ""
if "generated_plan" not in st.session_state:
    st.session_state.generated_plan = None
if "generated_budget_eval" not in st.session_state:
    st.session_state.generated_budget_eval = None
if "plan_source_mode" not in st.session_state:
    st.session_state.plan_source_mode = "AI"
if "active_plan_dest" not in st.session_state:
    st.session_state.active_plan_dest = "Coorg"
if "scout_round" not in st.session_state:
    st.session_state.scout_round = 0
if "chat_history" not in st.session_state:
    st.session_state.chat_history = get_chat_history()


def set_page(page_name: str):
    st.session_state.page = page_name


# ---------------------------------------------------------
# 3B. LOGIN / SIGN-UP GATE (NEW USER & EXISTING USER)
# ---------------------------------------------------------
if st.session_state.current_user is None:
    _, auth_col, _ = st.columns([1.0, 1.4, 1.0])
    with auth_col:
        st.markdown(
            '<div class="bento-card" style="text-align:center; margin-top:20px;">'
            '<div style="background:#141414; color:#FFF; width:46px; height:46px; border-radius:14px;'
            'display:inline-flex; align-items:center; justify-content:center; font-weight:800; font-size:1.3rem;">TG</div>'
            '<h2 style="margin:12px 0 4px 0;">Welcome to TravelGenie</h2>'
            '<p style="color:#6E6B64; font-size:0.88rem; margin:0;">'
            'Sign in or create an account to save custom trip itineraries, budgets & hidden gems.</p></div>',
            unsafe_allow_html=True
        )

        tab_login, tab_signup = st.tabs(["🔑 Existing User Login", "✨ New User Sign Up"])

        with tab_login:
            with st.form("login_form"):
                login_id = st.text_input("Email Address or Phone Number", placeholder="e.g., deepak@gmail.com or 9876543210")
                login_pw = st.text_input("Password", type="password", placeholder="Enter your password")
                login_submit = st.form_submit_button("Sign In to TravelGenie →", use_container_width=True)
                if login_submit:
                    ok, msg, user_obj = authenticate_user(login_id, login_pw)
                    if ok:
                        st.session_state.current_user = user_obj
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)

        with tab_signup:
            with st.form("signup_form"):
                reg_name = st.text_input("Full Name *", placeholder="e.g., Deepak J")
                reg_contact = st.text_input("Email Address or Phone Number *", placeholder="e.g., deepak@gmail.com or 9876543210")
                reg_pw = st.text_input("Create Password *", type="password", placeholder="Minimum 4 characters")
                reg_submit = st.form_submit_button("Create Account & Continue →", use_container_width=True)
                if reg_submit:
                    ok, msg, user_obj = register_user(reg_name, reg_contact, reg_pw)
                    if ok:
                        st.session_state.current_user = user_obj
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)

    st.stop()


# ---------------------------------------------------------
# 4. TOP NAVIGATION BAR
# ---------------------------------------------------------
user = st.session_state.current_user
nav_left, nav_mid, nav_right = st.columns([2.0, 5.0, 2.3])

with nav_left:
    st.markdown(
        '<div style="display:flex; align-items:center; gap:10px; padding-top:4px;">'
        '<div style="background:#141414; color:#FFF; width:36px; height:36px; border-radius:10px;'
        'display:flex; align-items:center; justify-content:center; font-weight:800; font-size:1.1rem;">TG</div>'
        '<div><div style="font-weight:800; font-size:1.15rem; line-height:1.1;">TravelGenie</div>'
        '<div style="font-size:0.72rem; color:#78756E;">AI Trip & Discovery Engine</div></div></div>',
        unsafe_allow_html=True
    )

with nav_mid:
    b1, b2, b3, b4, b5 = st.columns(5)
    with b1:
        if st.button("Home", key="nav_home", use_container_width=True):
            set_page("Home")
    with b2:
        if st.button("Trip Planner", key="nav_planner", use_container_width=True):
            set_page("Planner")
    with b3:
        if st.button("Saved Trips", key="nav_saved", use_container_width=True):
            set_page("Saved Trips")
    with b4:
        if st.button("Hidden Gems", key="nav_gems", use_container_width=True):
            set_page("Hidden Gems")
    with b5:
        if st.button("AI Assistant", key="nav_assistant", use_container_width=True):
            set_page("Assistant")

with nav_right:
    u_col1, u_col2 = st.columns([1.4, 0.9])
    with u_col1:
        st.markdown(
            f'<div style="text-align:right; padding-top:6px;">'
            f'<span class="pill-accent">👤 {user["full_name"].split()[0]}</span></div>',
            unsafe_allow_html=True
        )
    with u_col2:
        if st.button("Logout", key="nav_logout", use_container_width=True):
            st.session_state.current_user = None
            st.session_state.generated_plan = None
            st.rerun()

st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)

# ---------------------------------------------------------
# 5. PAGE 1: BENTO COMMAND-CENTER HOMEPAGE
# ---------------------------------------------------------
if st.session_state.page == "Home":
    dest_name_curr = st.session_state.selected_dest
    dest_info = DEST_MAP[dest_name_curr]
    sample_info = SAMPLE_SCHEDULES[dest_name_curr]

    col_left, col_center, col_right = st.columns([1.02, 1.52, 1.02], gap="medium")

    # === LEFT COLUMN ===
    with col_left:
        st.markdown(
            '<div class="bento-card">'
            '<span class="pill-badge">✨ AI Concierge</span>'
            '<h2 style="margin:14px 0 6px 0; font-size:1.7rem; line-height:1.2;">Hello!<br>Where to next?</h2>'
            '<p style="color:#6E6B64; font-size:0.88rem; margin-bottom:4px;">'
            'Build a custom itinerary, uncover hidden waterfalls, or optimize your student budget in seconds.</p>'
            '</div>',
            unsafe_allow_html=True
        )

        st.caption("Quick AI Prompt Starters:")
        q1, q2 = st.columns(2)
        with q1:
            if st.button("🌊 Waterfalls", use_container_width=True):
                st.session_state.prefill_prompt = "Suggest hidden waterfalls near Coorg and Chikmagalur."
                set_page("Assistant")
                st.rerun()
        with q2:
            if st.button("💸 Under ₹10k", use_container_width=True):
                st.session_state.prefill_prompt = "Plan a 3-day budget trip from Bengaluru under ₹10,000 for 2 people."
                set_page("Assistant")
                st.rerun()

        st.markdown("<div style='height:10px;'></div>", unsafe_allow_html=True)

        st.markdown(
            f'<div class="bento-card">'
            f'<div style="display:flex; justify-content:space-between; align-items:center;">'
            f'<span style="font-weight:700; font-size:1.05rem;">3 Days in {dest_info["name"]}</span>'
            f'<span class="pill-accent">Top Pick</span></div>'
            f'<p style="color:#78756E; font-size:0.84rem; margin:6px 0 10px 0;">{dest_info["tagline"]}</p>'
            f'<div style="font-size:0.84rem; color:#333; line-height:1.75;">'
            f'• Curated Local Stay & Transport<br>'
            f'• Offbeat Viewpoints & Govt Permits<br>'
            f'• Smart Student Budget Split</div></div>',
            unsafe_allow_html=True
        )

        if st.button("🚀 Plan Your Trip Now →", use_container_width=True):
            set_page("Planner")
            st.rerun()

    # === CENTER COLUMN: HOVER-ELEVATED MATTE GLASS ATTRACTION SLIDESHOW ===
    with col_center:
        dest_cols = st.columns([1.0, 1.35, 0.9, 1.0, 1.05], gap="small")
        for idx, d_obj in enumerate(DESTINATIONS_LIST):
            d_name = d_obj["name"]
            with dest_cols[idx]:
                if st.button(d_name, key=f"dest_{d_name}", use_container_width=True):
                    st.session_state.selected_dest = d_name
                    st.session_state.preview_day = 1
                    st.rerun()

        curr_slides = DESTINATION_SLIDES.get(dest_name_curr, [{
            "title": dest_name_curr,
            "subtitle": dest_info["tagline"],
            "image": dest_info["image_url"]
        }])

        slides_html = ""
        dots_html = ""
        for s_idx, s in enumerate(curr_slides):
            s_gmaps = f"https://www.google.com/maps/search/?api=1&query={urllib.parse.quote(s['title'] + ', ' + dest_name_curr + ', India')}"
            s_opacity = "1" if s_idx == 0 else "0"
            s_z = "2" if s_idx == 0 else "1"
            dot_bg = "#E86F3A" if s_idx == 0 else "#D6D3CC"

            slides_html += f"""
            <div class="tg-place-slide" style="position:absolute; inset:0; opacity:{s_opacity}; z-index:{s_z}; transition:opacity 0.65s ease-in-out;">
                <img src="{s['image']}" onerror="this.src='{dest_info['image_url']}'"
                     style="width:100%; height:248px; object-fit:cover; display:block;">
                <div class="tg-matte-caption">
                    <div style="display:flex; justify-content:space-between; align-items:center; gap:8px;">
                        <span style="font-weight:700; font-size:0.94rem; color:#FFFFFF;">📍 {s['title']}</span>
                        <a href="{s_gmaps}" target="_blank"
                           style="color:#FFB088; font-size:0.76rem; font-weight:700; text-decoration:none;
                                  background:rgba(255,255,255,0.14); padding:3px 9px; border-radius:999px; white-space:nowrap;">
                            Google Maps ↗
                        </a>
                    </div>
                    <div style="font-size:0.78rem; color:#EFECE6; margin-top:4px; line-height:1.35;">
                        {s['subtitle']}
                    </div>
                </div>
            </div>
            """
            dots_html += f'<span class="tg-photo-dot" onclick="jumpToPhoto({s_idx})" style="display:inline-block; width:8px; height:8px; border-radius:50%; background:{dot_bg}; margin-left:5px; cursor:pointer; transition:all 0.3s;"></span>'

        interactive_card_html = f"""
        <style>
            * {{ box-sizing: border-box; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }}
            body {{ margin: 0; padding: 18px 16px; background: transparent; }}
            #tg-center-card {{
                background: #FFFFFF;
                border-radius: 24px;
                padding: 16px;
                border: 1px solid #ECEAE4;
                box-shadow: 0 4px 18px rgba(0, 0, 0, 0.04);
                transition: transform 0.35s cubic-bezier(0.22, 1, 0.36, 1),
                            box-shadow 0.35s cubic-bezier(0.22, 1, 0.36, 1),
                            background 0.35s ease,
                            border-color 0.35s ease;
                transform-origin: center center;
            }}
            #tg-center-card:hover {{
                transform: scale(1.055) translateY(-6px);
                background: rgba(255, 255, 255, 0.82);
                backdrop-filter: blur(16px);
                -webkit-backdrop-filter: blur(16px);
                border-color: rgba(232, 111, 58, 0.55);
                box-shadow: 0 26px 52px rgba(20, 20, 20, 0.18);
            }}
            .tg-matte-caption {{
                position: absolute;
                bottom: 10px;
                left: 10px;
                right: 10px;
                padding: 11px 14px;
                border-radius: 16px;
                background: rgba(22, 22, 22, 0.56);
                backdrop-filter: blur(12px) saturate(140%);
                -webkit-backdrop-filter: blur(12px) saturate(140%);
                border: 1px solid rgba(255, 255, 255, 0.18);
                opacity: 0.90;
                transform: translateY(3px);
                transition: opacity 0.3s ease, transform 0.3s ease, background 0.3s ease;
            }}
            #tg-center-card:hover .tg-matte-caption {{
                opacity: 1;
                transform: translateY(0);
                background: rgba(18, 18, 18, 0.68);
            }}
            #tg-hover-pill {{
                position: absolute;
                top: 12px;
                right: 12px;
                z-index: 5;
                background: rgba(20, 20, 20, 0.55);
                backdrop-filter: blur(10px);
                -webkit-backdrop-filter: blur(10px);
                color: #FFFFFF;
                font-size: 0.72rem;
                font-weight: 600;
                padding: 4px 10px;
                border-radius: 999px;
                border: 1px solid rgba(255, 255, 255, 0.2);
                transition: background 0.3s ease;
            }}
            #tg-center-card:hover #tg-hover-pill {{
                background: rgba(232, 111, 58, 0.90);
            }}
        </style>

        <div id="tg-center-card">
            <div style="position:relative; width:100%; height:248px; border-radius:18px; overflow:hidden; background:#EAE7E1;">
                <div id="tg-hover-pill">✨ Hover to preview spots</div>
                {slides_html}
            </div>

            <div style="display:flex; justify-content:space-between; align-items:center; margin-top:10px;">
                <span id="tg-slide-counter" style="font-size:0.75rem; color:#78756E; font-weight:600;">
                    Featured Spot 1 of {len(curr_slides)}
                </span>
                <div>{dots_html}</div>
            </div>

            <div style="display:flex; justify-content:space-between; align-items:flex-end; margin-top:8px;">
                <div>
                    <h2 style="margin:0; font-size:1.55rem; color:#141414;">{dest_info['name']}</h2>
                    <span style="color:#78756E; font-size:0.86rem;">{dest_info['region']}</span>
                </div>
                <span style="background:rgba(245,244,240,0.9); color:#141414; padding:5px 13px; border-radius:999px;
                             font-size:0.78rem; font-weight:600; border:1px solid #E5E2DC;">
                    Best: {dest_info['best_time']}
                </span>
            </div>

            <hr style="border:none; border-top:1px solid #ECEAE4; margin:12px 0;">

            <div style="display:grid; grid-template-columns:1fr 1fr; gap:10px; font-size:0.86rem;">
                <div style="background:rgba(248,247,244,0.85); padding:10px 14px; border-radius:14px;">
                    <div style="color:#78756E; font-size:0.74rem;">Est. Avg Cost</div>
                    <div style="font-weight:700; color:#141414;">₹{dest_info['avg_daily_cost_per_person'] * 3:,} / person (3d)</div>
                </div>
                <div style="background:rgba(248,247,244,0.85); padding:10px 14px; border-radius:14px;">
                    <div style="color:#78756E; font-size:0.74rem;">Typical Weather</div>
                    <div style="font-weight:700; color:#141414;">{dest_info['weather']}</div>
                </div>
            </div>
        </div>

        <script>
            const card = document.getElementById('tg-center-card');
            const slides = document.querySelectorAll('.tg-place-slide');
            const dots = document.querySelectorAll('.tg-photo-dot');
            const counter = document.getElementById('tg-slide-counter');
            const pill = document.getElementById('tg-hover-pill');
            let idx = 0;
            let slideTimer = null;

            function showSlide(nextIdx) {{
                slides[idx].style.opacity = '0';
                slides[idx].style.zIndex = '1';
                dots[idx].style.background = '#D6D3CC';
                dots[idx].style.transform = 'scale(1)';

                idx = nextIdx;
                slides[idx].style.opacity = '1';
                slides[idx].style.zIndex = '2';
                dots[idx].style.background = '#E86F3A';
                dots[idx].style.transform = 'scale(1.25)';
                counter.textContent = 'Featured Spot ' + (idx + 1) + ' of ' + slides.length;
            }}

            function jumpToPhoto(targetIdx) {{
                showSlide(targetIdx);
            }}

            card.addEventListener('mouseenter', () => {{
                pill.textContent = '▶ Sliding Famous Spots';
                if (slides.length > 1 && !slideTimer) {{
                    showSlide((idx + 1) % slides.length);
                    slideTimer = setInterval(() => {{
                        showSlide((idx + 1) % slides.length);
                    }}, 2400);
                }}
            }});

            card.addEventListener('mouseleave', () => {{
                pill.textContent = '✨ Hover to preview spots';
                if (slideTimer) {{
                    clearInterval(slideTimer);
                    slideTimer = null;
                }}
            }});
        </script>
        """

        components.html(interactive_card_html, height=495, scrolling=False)

        if st.button(f"🔍 Explore All {dest_info['name']} Spots & Map", use_container_width=True):
            st.session_state.gems_filter_dest = dest_info["name"]
            set_page("Hidden Gems")
            st.rerun()

    # === RIGHT COLUMN ===
    with col_right:
        b = sample_info["budget"]
        st.markdown(
            f'<div class="bento-card">'
            f'<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">'
            f'<span style="font-weight:700; font-size:1.05rem;">Budget Details</span>'
            f'<span class="pill-accent">2 Travellers</span></div>'
            f'<div style="text-align:center; background:#F8F7F4; padding:14px; border-radius:18px; margin-bottom:12px;">'
            f'<div style="font-size:0.78rem; color:#78756E;">Estimated 3-Day Total</div>'
            f'<div style="font-size:1.75rem; font-weight:800; color:#141414;">{b["total"]}</div></div>'
            f'<div style="font-size:0.82rem; color:#4A4843;">'
            f'<div style="display:flex; justify-content:space-between;"><span>🟠 Stay</span><b>{b["stay"]}%</b></div>'
            f'<div style="background:#ECEAE4; height:6px; border-radius:99px; margin:4px 0 8px 0;">'
            f'<div style="background:#E86F3A; width:{b["stay"]}%; height:6px; border-radius:99px;"></div></div>'
            f'<div style="display:flex; justify-content:space-between;"><span>⚫ Transport</span><b>{b["transport"]}%</b></div>'
            f'<div style="background:#ECEAE4; height:6px; border-radius:99px; margin:4px 0 8px 0;">'
            f'<div style="background:#141414; width:{b["transport"]}%; height:6px; border-radius:99px;"></div></div>'
            f'<div style="display:flex; justify-content:space-between;"><span>🟡 Food & Entry</span><b>{b["food"] + b["entry"]}%</b></div>'
            f'<div style="background:#ECEAE4; height:6px; border-radius:99px; margin-top:4px;">'
            f'<div style="background:#F2A65A; width:{b["food"] + b["entry"]}%; height:6px; border-radius:99px;"></div></div>'
            f'</div></div>',
            unsafe_allow_html=True
        )

        st.markdown(
            '<div class="bento-card" style="padding-bottom:12px;">'
            '<div style="font-weight:700; font-size:1.05rem; margin-bottom:8px;">Sample Travel Plan</div>',
            unsafe_allow_html=True
        )

        d1, d2, d3 = st.columns(3)
        with d1:
            if st.button("Day 1", use_container_width=True):
                st.session_state.preview_day = 1
        with d2:
            if st.button("Day 2", use_container_width=True):
                st.session_state.preview_day = 2
        with d3:
            if st.button("Day 3", use_container_width=True):
                st.session_state.preview_day = 3

        day_items = sample_info["days"][st.session_state.preview_day]
        rows_html = f'<div style="font-size:0.82rem; color:#78756E; margin:8px 0;">Day {st.session_state.preview_day} Schedule</div>'
        for time_str, activity in day_items:
            rows_html += (
                f'<div class="timeline-row">'
                f'<span class="timeline-time">{time_str}</span>'
                f'<span class="timeline-title">{activity}</span>'
                f'</div>'
            )
        rows_html += "</div>"
        st.markdown(rows_html, unsafe_allow_html=True)

# ---------------------------------------------------------
# 6. PAGE 2: HIDDEN GEMS, INTERACTIVE MAP & GOVT PERMITS
# ---------------------------------------------------------
elif st.session_state.page == "Hidden Gems":
    st.markdown(
        '<div class="bento-card">'
        '<span class="pill-accent">SQLite + OpenStreetMap + Groq AI</span>'
        '<h2 style="margin:8px 0 4px 0;">💎 Hidden Gems, Interactive Map & Govt Permits</h2>'
        '<p style="color:#6E6B64; margin:0; font-size:0.92rem;">'
        'Explore offbeat viewpoints, check live map pins, verify mandatory government booking portals, or scout new spots with AI.</p></div>',
        unsafe_allow_html=True
    )

    ai_col1, ai_col2, ai_col3 = st.columns([2.0, 1.3, 0.9])
    with ai_col1:
        ai_target_dest = st.selectbox(
            "Select Destination for Map-Verified Discovery",
            [d["name"] for d in DESTINATIONS_LIST],
            key="ai_gem_dest_select"
        )
    with ai_col2:
        st.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
        if st.button(f"✨ Scout New Hidden Gems in {ai_target_dest}", use_container_width=True):
            existing_items = get_attractions(destination_name=ai_target_dest)
            existing_names = [a["place_name"] for a in existing_items]
            existing_lower = {name.lower() for name in existing_names}

            with st.spinner(f"Scouting new offbeat waterfalls & peaks in {ai_target_dest}..."):
                ai_gems, ai_err = discover_hidden_gems_ai(
                    destination=ai_target_dest,
                    existing_places=existing_names,
                    count=6,
                    subregion_index=st.session_state.scout_round
                )
                st.session_state.scout_round += 1

            if ai_err:
                st.error(ai_err)
            else:
                saved_gems = 0
                for g in ai_gems:
                    pname = g["place_name"].strip()
                    if any(pname.lower() in ex or ex in pname.lower() for ex in existing_lower):
                        continue

                    verified = verify_place_with_base(
                        place_name=pname,
                        destination=ai_target_dest,
                        nearest_village=g.get("nearest_village", "")
                    )
                    if not verified:
                        continue

                    lat, lon, precision = verified
                    desc_with_loc = g["description"]
                    if "Base Village" in precision:
                        desc_with_loc += f" (📍 {precision})"

                    ok = add_attraction(
                        destination_name=ai_target_dest,
                        place_name=pname,
                        category=g["category"],
                        description=desc_with_loc,
                        entry_fee=g["entry_fee"],
                        best_time_to_visit=g["best_time_to_visit"],
                        travel_tip=g["travel_tip"],
                        is_hidden_gem=True
                    )
                    if ok:
                        for row in get_attractions(destination_name=ai_target_dest):
                            if row["place_name"] == pname:
                                update_attraction_coords(row["id"], lat, lon)
                        existing_lower.add(pname.lower())
                        saved_gems += 1

                st.session_state.gems_filter_dest = ai_target_dest
                if saved_gems > 0:
                    st.success(f"💎 Discovered & GPS-verified {saved_gems} brand-new hidden gems in {ai_target_dest}!")
                    st.rerun()
                else:
                    st.info("Click once more to scout the next sub-region zone!")
    with ai_col3:
        st.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
        if st.button("🧹 Clean Old", help="Remove earlier unverified entries without GPS coordinates", use_container_width=True):
            removed = purge_unverified_spots()
            st.success(f"Cleaned {removed} unverified entries.")
            st.rerun()

    with st.expander("➕ Know an offbeat spot? Submit a Hidden Gem to the Database"):
        with st.form("add_gem_form", clear_on_submit=True):
            c1, c2, c3 = st.columns([1.2, 1, 1])
            with c1:
                new_place = st.text_input("Place Name *", placeholder="e.g., Honnamana Kere Lake")
            with c2:
                new_dest = st.selectbox("Destination *", [d["name"] for d in DESTINATIONS_LIST])
            with c3:
                new_cat = st.selectbox("Category *", [
                    "Waterfall", "Viewpoint", "Adventure & Trek",
                    "Nature & Photography", "Culture & Photography", "Local Experience"
                ])

            new_desc = st.text_area(
                "Why is this place special? *",
                placeholder="Describe the scenery, vibe, and what makes it worth visiting...",
                height=80
            )

            c4, c5, c6 = st.columns([1, 1, 1.4])
            with c4:
                new_fee = st.text_input("Approx. Entry Fee", placeholder="e.g., Free or ₹30")
            with c5:
                new_time = st.text_input("Best Time to Visit", placeholder="e.g., 6:30 AM – 9:00 AM")
            with c6:
                new_tip = st.text_input("Insider Travel Tip", placeholder="e.g., Carry cash; weak mobile signal")

            is_gem_check = st.checkbox("Tag as a 💎 Hidden Gem (uncheck if it's a mainstream landmark)", value=True)
            submitted = st.form_submit_button("💾 Save to TravelGenie Database")

            if submitted:
                if not new_place.strip() or not new_desc.strip():
                    st.error("Please enter both a Place Name and a Description.")
                else:
                    success = add_attraction(
                        destination_name=new_dest,
                        place_name=new_place,
                        category=new_cat,
                        description=new_desc,
                        entry_fee=new_fee,
                        best_time_to_visit=new_time,
                        travel_tip=new_tip,
                        is_hidden_gem=is_gem_check
                    )
                    if success:
                        st.success(f"Added '{new_place}' under {new_dest}! It is now stored in SQLite.")
                        st.rerun()
                    else:
                        st.error("Could not save spot. Please verify the destination.")

    f1, f2, f3 = st.columns([1.2, 1.2, 1.0])
    dest_options = ["All"] + [d["name"] for d in DESTINATIONS_LIST]
    default_idx = dest_options.index(st.session_state.gems_filter_dest) if st.session_state.gems_filter_dest in dest_options else 0

    with f1:
        selected_dest_filter = st.selectbox("Filter by Destination", dest_options, index=default_idx)
        st.session_state.gems_filter_dest = selected_dest_filter

    with f2:
        category_options = [
            "All",
            "Waterfall",
            "Viewpoint",
            "Adventure & Trek",
            "Nature & Photography",
            "Culture & Photography",
            "Local Experience"
        ]
        selected_cat_filter = st.selectbox("Filter by Category", category_options)

    with f3:
        st.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
        only_gems = st.toggle("💎 Show Hidden Gems Only", value=False)

    results = get_attractions(
        destination_name=selected_dest_filter,
        category=selected_cat_filter,
        only_hidden_gems=only_gems
    )

    st.markdown(f"<p style='color:#6E6B64; font-size:0.88rem; margin:8px 0 14px 4px;'>Showing <b>{len(results)}</b> curated places</p>", unsafe_allow_html=True)

    if not results:
        st.info("No attractions match that exact filter combination. Try switching Category to 'All'.")
    else:
        st.markdown("#### 🗺️ Interactive Location Map")
        st.caption("🟠 Orange = Hidden Gem  |  🔵 Blue = Popular Spot  |  🔴 Red = Govt Permit / Advance Booking Required")
        attr_map = build_attractions_map(results, selected_destination=selected_dest_filter)
        st_folium(attr_map, use_container_width=True, height=380, returned_objects=[])

        for i in range(0, len(results), 2):
            cols = st.columns(2, gap="medium")
            for j in range(2):
                if i + j < len(results):
                    item = results[i + j]
                    badge_html = (
                        '<span class="pill-gem">💎 Hidden Gem</span>'
                        if item["is_hidden_gem"] == 1
                        else '<span class="pill-badge">📍 Popular Spot</span>'
                    )
                    gmaps_link = f"https://www.google.com/maps/search/?api=1&query={urllib.parse.quote(item['place_name'] + ', ' + item['destination_name'] + ', India')}"

                    if item.get("booking_required") == 1 and item.get("booking_portal"):
                        permit_html = (
                            f'<div style="background:#FFEBEE; border-left:3px solid #C62828; padding:9px 12px; border-radius:8px; font-size:0.8rem; color:#2B2B2B; margin-top:8px;">'
                            f'<b>🏛️ Mandatory Govt Permit / Booking:</b> '
                            f'<a href="{item["booking_portal"]}" target="_blank" style="color:#C62828; font-weight:700;">Official Portal ↗</a><br>'
                            f'<b>🪪 Docs Required:</b> {item.get("required_docs", "Govt Photo ID")}<br>'
                            f'<b>📋 Rules & Timings:</b> {item.get("rules_guidelines", "")}</div>'
                        )
                    else:
                        permit_html = (
                            f'<div style="background:#F3F6FA; border-left:3px solid #5C80BC; padding:8px 12px; border-radius:8px; font-size:0.79rem; color:#4A4843; margin-top:8px;">'
                            f'<b>✅ Entry & Rules:</b> No prior govt permit needed • {item.get("rules_guidelines", "")}</div>'
                        )

                    with cols[j]:
                        st.markdown(
                            f'<div class="bento-card" style="height:100%;">'
                            f'<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">'
                            f'<div>{badge_html}<span class="pill-accent">{item["category"]}</span></div>'
                            f'<div><span style="font-weight:700; font-size:0.85rem; color:#78756E;">{item["destination_name"]}</span>'
                            f'<a href="{gmaps_link}" target="_blank" style="font-size:0.78rem; color:#1A73E8; font-weight:700; text-decoration:none; margin-left:6px;">📍 Maps ↗</a></div></div>'
                            f'<h3 style="margin:6px 0 8px 0; font-size:1.25rem;">{item["place_name"]}</h3>'
                            f'<p style="color:#4A4843; font-size:0.9rem; line-height:1.55; margin-bottom:14px;">{item["description"]}</p>'
                            f'<div style="display:grid; grid-template-columns:1fr 1fr; gap:8px; margin-bottom:12px; font-size:0.82rem;">'
                            f'<div style="background:#F8F7F4; padding:8px 12px; border-radius:12px;"><span style="color:#78756E;">Entry Fee:</span> <b>{item["entry_fee"]}</b></div>'
                            f'<div style="background:#F8F7F4; padding:8px 12px; border-radius:12px;"><span style="color:#78756E;">Best Time:</span> <b>{item["best_time_to_visit"]}</b></div></div>'
                            f'<div style="background:#FFF8F4; border-left:3px solid #E86F3A; padding:8px 12px; border-radius:8px; font-size:0.82rem; color:#4A4843;">'
                            f'<b>💡 Insider Tip:</b> {item["travel_tip"]}</div>'
                            f'{permit_html}</div>',
                            unsafe_allow_html=True
                        )

# ---------------------------------------------------------
# 7. PAGE 3: AI-POWERED TRIP PLANNER & BUDGET ESTIMATOR
# ---------------------------------------------------------
elif st.session_state.page == "Planner":
    st.markdown(
        '<div class="bento-card">'
        '<span class="pill-accent">AI + Local SQLite Grounding</span>'
        '<h2 style="margin:8px 0 4px 0;">🗺️ Personalized AI Trip Planner & Budget Estimator</h2>'
        '<p style="color:#6E6B64; margin:0; font-size:0.92rem;">'
        'Enter your trip details below. TravelGenie combines your local hidden-gems database with AI to craft a day-by-day plan, INR cost breakdown, and govt permit checklist.</p></div>',
        unsafe_allow_html=True
    )

    with st.form("trip_planner_form"):
        r1c1, r1c2, r1c3 = st.columns([1.2, 1.2, 1.2])
        with r1c1:
            origin = st.text_input("Starting Location", value="Bengaluru")
        with r1c2:
            dest_choices = [d["name"] for d in DESTINATIONS_LIST] + ["Other (Custom Destination)"]
            default_dest_idx = dest_choices.index(st.session_state.selected_dest) if st.session_state.selected_dest in dest_choices else 0
            chosen_dest = st.selectbox("Destination", dest_choices, index=default_dest_idx)
        with r1c3:
            custom_dest = st.text_input(
                "Custom Destination (if 'Other' selected)",
                placeholder="e.g., Wayanad, Hampi, Munnar"
            )

        r2c1, r2c2, r2c3 = st.columns([1, 1, 1])
        with r2c1:
            duration_days = st.slider("Trip Duration (Days)", min_value=1, max_value=7, value=3)
        with r2c2:
            total_budget = st.number_input("Total Group Budget (₹ INR)", min_value=1000, max_value=500000, value=10000, step=500)
        with r2c3:
            num_travellers = st.number_input("Number of Travellers", min_value=1, max_value=20, value=2, step=1)

        interests = st.multiselect(
            "Preferred Activities & Travel Style",
            [
                "Nature & Scenic Views",
                "Hidden Waterfalls",
                "Photography",
                "Adventure & Trekking",
                "Culture & Heritage",
                "Local Food & Cafes",
                "Budget / Backpacking",
                "Family Friendly"
            ],
            default=["Nature & Scenic Views", "Hidden Waterfalls", "Photography"]
        )

        generate_btn = st.form_submit_button("✨ Generate Personalized Itinerary & Budget", use_container_width=True)

    if generate_btn:
        target_destination = custom_dest.strip() if chosen_dest == "Other (Custom Destination)" else chosen_dest
        if not target_destination:
            st.error("Please enter a custom destination name or pick one from the dropdown.")
        else:
            st.session_state.active_plan_dest = target_destination
            local_spots = get_attractions(destination_name=target_destination)
            with st.spinner(f"Crafting your {duration_days}-day {target_destination} itinerary & calculating expenses..."):
                ai_plan, ai_error = generate_itinerary_ai(
                    origin=origin,
                    destination=target_destination,
                    days=duration_days,
                    budget=total_budget,
                    travellers=num_travellers,
                    interests=interests,
                    local_attractions=local_spots
                )

            if ai_plan:
                st.session_state.generated_plan = ai_plan
                st.session_state.generated_budget_eval = evaluate_budget(
                    user_budget=total_budget,
                    estimated_breakdown=ai_plan["budget_breakdown"],
                    travellers=num_travellers,
                    days=duration_days
                )
                st.session_state.plan_source_mode = "AI-Generated (Grounded in SQLite)"
            else:
                st.warning(f"⚠️ {ai_error} Showing structured offline itinerary from local SQLite database.")
                dest_meta = DEST_MAP.get(target_destination, {"avg_daily_cost_per_person": 1500})
                fallback_plan = generate_offline_fallback_plan(
                    origin=origin,
                    destination=target_destination,
                    days=duration_days,
                    travellers=num_travellers,
                    budget=total_budget,
                    daily_cost_per_person=dest_meta["avg_daily_cost_per_person"],
                    local_attractions=local_spots
                )
                st.session_state.generated_plan = fallback_plan
                st.session_state.generated_budget_eval = evaluate_budget(
                    user_budget=total_budget,
                    estimated_breakdown=fallback_plan["budget_breakdown"],
                    travellers=num_travellers,
                    days=duration_days
                )
                st.session_state.plan_source_mode = "Offline Local Database Mode"

    if st.session_state.get("generated_plan") and st.session_state.get("generated_budget_eval"):
        plan = st.session_state.generated_plan
        b_eval = st.session_state.generated_budget_eval
        plan_dest = st.session_state.get("active_plan_dest", "Coorg")

        st.markdown("<div style='height:10px;'></div>", unsafe_allow_html=True)

        badge_style = "pill-accent" if "AI" in st.session_state.plan_source_mode else "pill-badge"
        st.markdown(
            f'<div class="bento-card">'
            f'<div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">'
            f'<span class="{badge_style}">✨ {st.session_state.plan_source_mode}</span>'
            f'<span class="pill-badge">Approx. Estimates • Not Live Booking Prices</span></div>'
            f'<h2 style="margin:10px 0 6px 0;">{plan.get("trip_title", "Your Custom Itinerary")}</h2>'
            f'<p style="color:#4A4843; margin:0; font-size:0.95rem;">{plan.get("overview", "")}</p></div>',
            unsafe_allow_html=True
        )

        if st.button("💾 Save This Trip Itinerary to My Account", use_container_width=True):
            save_user_trip(
                user_id=user["id"],
                destination=plan_dest,
                trip_title=plan.get("trip_title", f"{plan_dest} Trip"),
                days_count=len(plan.get("days", [])),
                travellers=b_eval.get("travellers", 2),
                user_budget=b_eval.get("user_budget", 10000),
                plan_data=plan,
                budget_eval_data=b_eval
            )
            st.success("✅ Trip itinerary & budget saved! View it anytime in the 'Saved Trips' tab.")

        itinerary_col, budget_col = st.columns([1.65, 1.05], gap="medium")

        with itinerary_col:
            for day_obj in plan.get("days", []):
                day_num = day_obj.get("day", 1)
                theme = day_obj.get("theme", f"Day {day_num}")
                food_rec = day_obj.get("food_recommendation", "")

                activities_html = ""
                for act in day_obj.get("activities", []):
                    activities_html += (
                        f'<div style="background:#F8F7F4; border:1px solid #ECEAE4; border-radius:16px; padding:14px 16px; margin-bottom:10px;">'
                        f'<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;">'
                        f'<span style="font-weight:700; color:#E86F3A; font-size:0.84rem;">🕒 {act.get("time", "")}</span>'
                        f'<span class="pill-badge" style="margin:0;">{act.get("estimated_cost", "Free")}</span></div>'
                        f'<div style="font-weight:700; font-size:1.05rem; color:#141414; margin-bottom:4px;">{act.get("place_name", "")}</div>'
                        f'<div style="color:#4A4843; font-size:0.88rem; line-height:1.5; margin-bottom:6px;">{act.get("activity", "")}</div>'
                        f'<div style="font-size:0.78rem; color:#78756E;">🚗 Travel Time: <b>{act.get("travel_time", "Local transit")}</b></div></div>'
                    )

                st.markdown(
                    f'<div class="bento-card">'
                    f'<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">'
                    f'<h3 style="margin:0; font-size:1.25rem;">📅 {theme}</h3>'
                    f'<span class="pill-gem">Day {day_num}</span></div>'
                    f'{activities_html}'
                    f'<div style="background:#FFF8F4; border-left:3px solid #E86F3A; padding:10px 14px; border-radius:8px; font-size:0.85rem; color:#333; margin-top:8px;">'
                    f'<b>🍽️ Recommended Food Experience:</b> {food_rec}</div></div>',
                    unsafe_allow_html=True
                )

        with budget_col:
            bars_html = ""
            bar_colors = {
                "Transportation": "#141414",
                "Accommodation": "#E86F3A",
                "Food": "#F2A65A",
                "Entry Tickets": "#5C80BC",
                "Activities": "#4A9079",
                "Miscellaneous": "#8E8B82",
            }
            for cat, amount in b_eval["breakdown"].items():
                pct = b_eval["percentages"].get(cat, 0)
                color = bar_colors.get(cat, "#141414")
                bars_html += (
                    f'<div style="margin-bottom:10px;">'
                    f'<div style="display:flex; justify-content:space-between; font-size:0.84rem;">'
                    f'<span>{cat}</span><span><b>₹{amount:,}</b> ({pct}%)</span></div>'
                    f'<div style="background:#ECEAE4; height:7px; border-radius:99px; margin-top:4px;">'
                    f'<div style="background:{color}; width:{min(pct, 100)}%; height:7px; border-radius:99px;"></div></div></div>'
                )

            st.markdown(
                f'<div class="bento-card">'
                f'<div style="font-weight:700; font-size:1.1rem; margin-bottom:12px;">💰 Smart Budget Breakdown</div>'
                f'<div style="background:{b_eval["status_bg"]}; color:{b_eval["status_color"]}; padding:10px 14px; border-radius:14px; font-weight:700; font-size:0.88rem; margin-bottom:12px;">{b_eval["status"]}</div>'
                f'<div style="display:grid; grid-template-columns:1fr 1fr; gap:8px; margin-bottom:14px;">'
                f'<div style="background:#F8F7F4; padding:12px; border-radius:14px; text-align:center;">'
                f'<div style="font-size:0.75rem; color:#78756E;">Your Budget</div>'
                f'<div style="font-weight:800; font-size:1.25rem;">₹{b_eval["user_budget"]:,}</div></div>'
                f'<div style="background:#F8F7F4; padding:12px; border-radius:14px; text-align:center;">'
                f'<div style="font-size:0.75rem; color:#78756E;">Est. Total Cost</div>'
                f'<div style="font-weight:800; font-size:1.25rem; color:#E86F3A;">₹{b_eval["total_estimated"]:,}</div></div></div>'
                f'<div style="font-size:0.82rem; color:#6E6B64; margin-bottom:14px;">'
                f'• Per Person: <b>₹{b_eval["per_person_cost"]:,}</b> &nbsp;|&nbsp; Per Day: <b>₹{b_eval["per_day_cost"]:,}</b></div>'
                f'{bars_html}'
                f'<div style="background:#F8F7F4; padding:10px 12px; border-radius:12px; font-size:0.82rem; color:#4A4843; margin-top:12px;">'
                f'💡 {b_eval["advice"]}</div></div>',
                unsafe_allow_html=True
            )

            tips = plan.get("packing_tips", [])
            if tips:
                tips_list = "".join([f"<li style='margin-bottom:6px;'>{t}</li>" for t in tips])
                st.markdown(
                    f'<div class="bento-card">'
                    f'<div style="font-weight:700; font-size:1.02rem; margin-bottom:8px;">🎒 Smart Packing & Prep Tips</div>'
                    f'<ul style="padding-left:18px; margin:0; font-size:0.85rem; color:#4A4843;">{tips_list}</ul></div>',
                    unsafe_allow_html=True
                )

            permit_spots = [s for s in get_attractions(destination_name=plan_dest) if s.get("booking_required") == 1]
            permit_cards_html = ""
            if permit_spots:
                for ps in permit_spots:
                    permit_cards_html += (
                        f'<div style="background:#FFEBEE; border-radius:12px; padding:10px 12px; margin-bottom:8px; font-size:0.8rem;">'
                        f'<div style="font-weight:700; color:#C62828;">{ps["place_name"]}</div>'
                        f'<div><b>Portal:</b> <a href="{ps["booking_portal"]}" target="_blank">{ps["booking_portal"]}</a></div>'
                        f'<div><b>Docs:</b> {ps["required_docs"]}</div>'
                        f'<div style="color:#4A4843; margin-top:3px;">{ps["rules_guidelines"]}</div></div>'
                    )
            else:
                permit_cards_html = '<div style="font-size:0.82rem; color:#78756E; margin-bottom:8px;">No pre-registered forest/e-pass restrictions in local DB for this destination.</div>'

            st.markdown(
                f'<div class="bento-card">'
                f'<div style="font-weight:700; font-size:1.02rem; margin-bottom:6px;">🏛️ Govt Permits & Booking Rules</div>'
                f'<p style="font-size:0.8rem; color:#6E6B64; margin-bottom:10px;">Mandatory permits, accepted ID documents, and official booking portals:</p>'
                f'{permit_cards_html}</div>',
                unsafe_allow_html=True
            )

            if st.button("🔍 Check Live AI Permit & ID Rules", use_container_width=True):
                planned_names = [
                    act.get("place_name", "")
                    for d in plan.get("days", [])
                    for act in d.get("activities", [])
                ]
                with st.spinner("Checking govt permit, e-pass & ID requirements..."):
                    ai_permits, p_err = check_govt_permits_ai(plan_dest, planned_names)
                if p_err:
                    st.warning(p_err)
                elif ai_permits:
                    for ap in ai_permits:
                        st.info(
                            f"**{ap.get('place_or_zone')}** ({'Mandatory' if ap.get('mandatory') else 'Recommended'})\n\n"
                            f"• **Portal:** {ap.get('official_portal')}\n"
                            f"• **Required Docs:** {ap.get('required_documents')}\n"
                            f"• **Rules & Timings:** {ap.get('timings_and_rules')}"
                        )

# ---------------------------------------------------------
# 7B. PAGE 3B: SAVED USER TRIP ITINERARIES
# ---------------------------------------------------------
elif st.session_state.page == "Saved Trips":
    user_contact_label = user.get("email") or user.get("phone") or "Member"
    st.markdown(
        f'<div class="bento-card">'
        f'<span class="pill-accent">SQLite User Vault • {user_contact_label}</span>'
        f'<h2 style="margin:8px 0 4px 0;">📂 {user["full_name"]}\'s Saved Trip Plans</h2>'
        f'<p style="color:#6E6B64; margin:0; font-size:0.92rem;">'
        f'Open any saved itinerary back in the Trip Planner or remove old plans.</p></div>',
        unsafe_allow_html=True
    )

    my_trips = get_user_trips(user["id"])
    if not my_trips:
        st.info("You haven't saved any trip plans yet. Go to **Trip Planner**, generate an itinerary, and click **💾 Save This Trip Itinerary**!")
        if st.button("🗺️ Go to Trip Planner →"):
            set_page("Planner")
            st.rerun()
    else:
        for t in my_trips:
            p_data = t["plan_data"]
            b_data = t["budget_eval_data"]
            st.markdown(
                f'<div class="bento-card">'
                f'<div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">'
                f'<div><span class="pill-gem">{t["destination"]}</span>'
                f'<span class="pill-badge">{t["days_count"]} Days • {t["travellers"]} Travellers</span>'
                f'<span class="pill-accent">Est. ₹{b_data.get("total_estimated", 0):,} / Budget ₹{t["user_budget"]:,}</span></div>'
                f'<span style="font-size:0.78rem; color:#78756E;">Saved on {t["created_at"][:10]}</span></div>'
                f'<h3 style="margin:10px 0 4px 0;">{t["trip_title"]}</h3>'
                f'<p style="color:#4A4843; font-size:0.88rem; margin:0;">{p_data.get("overview", "")}</p></div>',
                unsafe_allow_html=True
            )
            tc1, tc2, _ = st.columns([1.2, 1.0, 2.5])
            with tc1:
                if st.button("📖 Open Full Itinerary", key=f"open_trip_{t['id']}", use_container_width=True):
                    st.session_state.generated_plan = p_data
                    st.session_state.generated_budget_eval = b_data
                    st.session_state.active_plan_dest = t["destination"]
                    st.session_state.plan_source_mode = "Saved User Itinerary (SQLite)"
                    set_page("Planner")
                    st.rerun()
            with tc2:
                if st.button("🗑️ Delete", key=f"del_trip_{t['id']}", use_container_width=True):
                    delete_user_trip(t["id"], user["id"])
                    st.rerun()

# ---------------------------------------------------------
# 8. PAGE 4: AI TRAVEL ASSISTANT CHATBOT (SQLITE PERSISTENT)
# ---------------------------------------------------------
elif st.session_state.page == "Assistant":
    chat_col, side_col = st.columns([2.35, 1.0], gap="medium")

    with side_col:
        active_plan_badge = (
            f'<div style="background:#E8F5E9; color:#1E7E34; padding:8px 12px; border-radius:12px; font-size:0.8rem; font-weight:600; margin-bottom:12px;">'
            f'✅ Linked Trip: {st.session_state.generated_plan.get("trip_title", "Active Plan")}</div>'
            if st.session_state.get("generated_plan")
            else '<div style="background:#F8F7F4; color:#6E6B64; padding:8px 12px; border-radius:12px; font-size:0.8rem; margin-bottom:12px;">ℹ️ No active trip generated yet. Generate one in Trip Planner to ask trip-specific questions!</div>'
        )

        st.markdown(
            f'<div class="bento-card">'
            f'<span class="pill-accent">SQLite Persistent Memory</span>'
            f'<h3 style="margin:10px 0 6px 0;">💬 AI Concierge</h3>'
            f'<p style="color:#6E6B64; font-size:0.84rem; margin-bottom:12px;">'
            f'Your conversation is automatically stored in <code>travelgenie.db</code> and grounded in your saved destinations & itinerary.</p>'
            f'{active_plan_badge}</div>',
            unsafe_allow_html=True
        )

        st.caption("Quick Starter Prompts:")
        sample_questions = [
            ("🎒 3-Day Packing List", "What should I pack for a 3-day hill station trip to Coorg or Chikmagalur?"),
            ("💸 Weekend Trips < ₹8k", "Suggest 3 budget-friendly weekend destinations near Bengaluru under ₹8,000."),
            ("🌦️ Best Season for Ooty", "What is the best time to visit Ooty and what weather should I expect?"),
            ("📝 Review My Active Plan", "Review my currently generated itinerary and suggest any budget-saving tips or hidden spots to add.")
        ]
        for label, full_q in sample_questions:
            if st.button(label, use_container_width=True):
                st.session_state.prefill_prompt = full_q

        st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
        if st.button("🗑️ Clear Saved Chat History", use_container_width=True):
            clear_chat_history()
            st.session_state.chat_history = get_chat_history()
            st.rerun()

    with chat_col:
        st.markdown(
            '<div class="bento-card" style="padding:16px 22px; margin-bottom:12px;">'
            '<div style="display:flex; justify-content:space-between; align-items:center;">'
            '<span style="font-weight:800; font-size:1.15rem;">🧭 TravelGenie AI Assistant</span>'
            '<span class="pill-badge">History Saved in SQLite</span></div></div>',
            unsafe_allow_html=True
        )

        for msg in st.session_state.chat_history:
            with st.chat_message(msg["role"]):
                clean_text = msg["content"].replace("<br>", "  \n").replace("<br/>", "  \n").replace("<br />", "  \n")
                st.markdown(clean_text)

        typed_input = st.chat_input("Ask TravelGenie anything about destinations, packing, or your trip...")
        active_prompt = None

        if st.session_state.prefill_prompt:
            active_prompt = st.session_state.prefill_prompt
            st.session_state.prefill_prompt = ""
        elif typed_input:
            active_prompt = typed_input

        if active_prompt:
            st.session_state.chat_history.append({"role": "user", "content": active_prompt})
            save_chat_message("user", active_prompt)
            with st.chat_message("user"):
                st.markdown(active_prompt)

            all_spots = get_attractions()
            db_context = ", ".join([f"{s['place_name']} ({s['destination_name']})" for s in all_spots[:30]])

            active_plan_text = ""
            if st.session_state.get("generated_plan"):
                p = st.session_state.generated_plan
                active_plan_text = f"Title: {p.get('trip_title')} | Overview: {p.get('overview')}"

            with st.chat_message("assistant"):
                with st.spinner("TravelGenie is thinking..."):
                    reply, _ = ask_travel_assistant(
                        user_message=active_prompt,
                        chat_history=st.session_state.chat_history[:-1],
                        db_summary=db_context,
                        active_plan_summary=active_plan_text
                    )
                st.markdown(reply)

            st.session_state.chat_history.append({"role": "assistant", "content": reply})
            save_chat_message("assistant", reply)
            st.rerun()