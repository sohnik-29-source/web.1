
import streamlit as st
import sqlite3
import json
import hashlib
import hmac
import secrets
from pathlib import Path
from datetime import date, datetime, timedelta
from urllib.parse import quote

# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="TripGenius AI | Travel Beautifully",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="expanded"
)

DB_PATH = Path(__file__).parent / "trips.db"


# --------------------------------------------------
# TRAVEL PHOTOGRAPHS
# --------------------------------------------------

HERO_IMAGE = (
    "https://images.unsplash.com/photo-1530789253388-582c481c54b0"
    "?auto=format&fit=crop&w=2000&q=90"
)

LOGIN_IMAGE = (
    "https://images.unsplash.com/photo-1516483638261-f4dbaf036963"
    "?auto=format&fit=crop&w=1400&q=85"
)

PARIS_IMAGE = (
    "https://images.unsplash.com/photo-1502602898657-3e91760cbb34"
    "?auto=format&fit=crop&w=900&q=85"
)

BEACH_IMAGE = (
    "https://images.unsplash.com/photo-1507525428034-b723cf961d3e"
    "?auto=format&fit=crop&w=900&q=85"
)

MOUNTAIN_IMAGE = (
    "https://images.unsplash.com/photo-1464822759023-fed622ff2c3b"
    "?auto=format&fit=crop&w=900&q=85"
)


# --------------------------------------------------
# DATABASE
# --------------------------------------------------

def get_db():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_db():

    with get_db() as db:

        db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_salt TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS trips (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                destination TEXT NOT NULL,
                start_date TEXT NOT NULL,
                end_date TEXT NOT NULL,
                travelers INTEGER NOT NULL,
                budget REAL NOT NULL,
                interests TEXT NOT NULL,
                itinerary TEXT NOT NULL,
                estimated_total REAL NOT NULL,
                created_at TEXT NOT NULL,
                user_id INTEGER
            )
        """)

        columns = [
            row["name"]
            for row in db.execute(
                "PRAGMA table_info(trips)"
            ).fetchall()
        ]

        if "user_id" not in columns:
            db.execute(
                "ALTER TABLE trips ADD COLUMN user_id INTEGER"
            )

        db.commit()


# --------------------------------------------------
# PASSWORD SECURITY
# --------------------------------------------------

def hash_password(password, salt=None):

    if salt is None:
        salt = secrets.token_bytes(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        200000
    )

    return salt.hex(), password_hash.hex()


def verify_password(password, salt_hex, stored_hash):

    salt = bytes.fromhex(salt_hex)

    _, entered_hash = hash_password(
        password,
        salt
    )

    return hmac.compare_digest(
        entered_hash,
        stored_hash
    )


# --------------------------------------------------
# USER REGISTRATION
# --------------------------------------------------

def register_user(name, email, password):

    name = name.strip()
    email = email.strip().lower()

    if not name or not email or not password:
        return False, "Please fill in all fields."

    if "@" not in email or "." not in email.split("@")[-1]:
        return False, "Enter a valid email address."

    if len(password) < 8:
        return False, "Password must contain at least 8 characters."

    salt, password_hash = hash_password(password)

    try:

        with get_db() as db:

            db.execute("""
                INSERT INTO users (
                    name,
                    email,
                    password_salt,
                    password_hash,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                name,
                email,
                salt,
                password_hash,
                datetime.now().isoformat(timespec="seconds")
            ))

            db.commit()

        return True, "Your account has been created successfully."

    except sqlite3.IntegrityError:

        return False, "An account with this email already exists."


# --------------------------------------------------
# USER LOGIN
# --------------------------------------------------

def authenticate_user(email, password):

    email = email.strip().lower()

    with get_db() as db:

        user = db.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        ).fetchone()

    if user is None:
        return None

    if verify_password(
        password,
        user["password_salt"],
        user["password_hash"]
    ):

        return {
            "id": user["id"],
            "name": user["name"],
            "email": user["email"]
        }

    return None


# --------------------------------------------------
# ITINERARY GENERATOR
# --------------------------------------------------

def make_itinerary(
    destination,
    start_date,
    end_date,
    travelers,
    budget,
    interests
):

    days = (end_date - start_date).days + 1

    interest_list = [
        item.strip()
        for item in interests.split(",")
        if item.strip()
    ]

    if not interest_list:

        interest_list = [
            "Sightseeing",
            "Food",
            "Culture"
        ]

    suggestions = [

        (
            "Arrival & First Impressions",
            "Arrive at your destination, check into your accommodation and enjoy a relaxed introduction to the city."
        ),

        (
            "Iconic Landmarks",
            "Discover famous landmarks, architectural highlights and the most beautiful locations."
        ),

        (
            "Culture & Culinary Experiences",
            "Explore local markets, museums and traditional restaurants."
        ),

        (
            "Nature & Scenic Discoveries",
            "Spend the day discovering gardens, beaches, viewpoints or beautiful natural surroundings."
        ),

        (
            "Shopping & Hidden Gems",
            "Explore stylish neighbourhoods, boutique shops and lesser-known attractions."
        ),

        (
            "A Beautiful Farewell",
            "Enjoy a final breakfast, take photographs and prepare for your departure."
        )
    ]

    itinerary = []

    for index in range(days):

        if index < len(suggestions):

            title, description = suggestions[index]

        else:

            title = f"Discover more of {destination}"

            description = (
                f"Enjoy another day exploring the attractions and experiences of {destination}."
            )

        itinerary.append({

            "day": index + 1,

            "date": (
                start_date + timedelta(days=index)
            ).isoformat(),

            "title": title,

            "description": description,

            "focus": interest_list[
                index % len(interest_list)
            ].title()

        })

    daily_cost = max(
        45,
        min(
            budget / max(days * travelers, 1),
            350
        )
    )

    estimated_total = round(
        daily_cost * days * travelers,
        2
    )

    return itinerary, estimated_total


# --------------------------------------------------
# CUSTOM LUXURY EDITORIAL CSS
# --------------------------------------------------

def load_css():

    st.markdown("""
    <style>

    @import url(
    'https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Playfair+Display:wght@400;500;600;700&display=swap'
    );

    /* GLOBAL */

    .stApp {
        background: #f8f5ef;
        color: #302b29;
        font-family: 'DM Sans', sans-serif;
    }

    .main .block-container {
        max-width: 1350px;
        padding-top: 2rem;
        padding-bottom: 4rem;
    }

    h1, h2, h3 {
        font-family: 'Playfair Display', serif !important;
        color: #332a29 !important;
    }

    h1 {
        font-size: 42px !important;
        font-weight: 500 !important;
    }

    h2 {
        font-size: 32px !important;
    }

    h3 {
        font-size: 23px !important;
    }

    p, label, li {
        color: #756c65;
    }

    /* SIDEBAR */

    [data-testid="stSidebar"] {
        background: #eee8df;
        border-right: 1px solid #e2d9cc;
    }

    [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3 {
        color: #483632 !important;
    }

    /* BUTTONS */

    div.stButton > button,
    div.stFormSubmitButton > button {
        background: #493632;
        color: white !important;
        border: 1px solid #493632;
        border-radius: 4px;
        min-height: 46px;
        font-family: 'DM Sans', sans-serif;
        font-weight: 600;
        letter-spacing: 0.4px;
        transition: 0.25s ease;
    }

    div.stButton > button:hover,
    div.stFormSubmitButton > button:hover {
        background: #80634f;
        border-color: #80634f;
        color: white !important;
        transform: translateY(-2px);
    }

    /* INPUT FIELDS */

    .stTextInput input,
    .stNumberInput input,
    .stDateInput input {
        background: #fffdf9;
        color: #493632;
        border: 1px solid #ded3c5;
        border-radius: 5px;
        min-height: 43px;
    }

    [data-baseweb="select"] > div {
        background: #fffdf9;
        border-color: #ded3c5;
        border-radius: 5px;
    }

    /* METRICS */

    [data-testid="stMetric"] {
        background: #fffdf9;
        padding: 20px;
        border: 1px solid #e8dfd3;
        border-radius: 5px;
        box-shadow: 0 5px 20px rgba(60, 42, 30, 0.04);
    }

    [data-testid="stMetricLabel"] {
        color: #8a7567;
    }

    [data-testid="stMetricValue"] {
        color: #493632;
    }

    /* EXPANDERS */

    [data-testid="stExpander"] {
        background: #fffdf9;
        border: 1px solid #e8dfd3;
        border-radius: 5px;
    }

    /* TABS */

    .stTabs [data-baseweb="tab-list"] {
        gap: 20px;
        border-bottom: 1px solid #e2d8cb;
    }

    .stTabs [data-baseweb="tab"] {
        color: #77675d;
        background: transparent;
        padding: 12px 8px;
        font-weight: 600;
    }

    .stTabs [aria-selected="true"] {
        color: #493632 !important;
        border-bottom: 2px solid #a57b5c !important;
    }

    /* HERO */

    .hero {
        position: relative;
        min-height: 420px;
        background-image:
            linear-gradient(
                90deg,
                rgba(25, 22, 20, 0.65),
                rgba(25, 22, 20, 0.08)
            ),
            url("https://images.unsplash.com/photo-1530789253388-582c481c54b0?auto=format&fit=crop&w=2000&q=90");

        background-size: cover;
        background-position: center;
        border-radius: 5px;
        display: flex;
        align-items: center;
        padding: 55px;
        margin-bottom: 35px;
        overflow: hidden;
    }

    .hero-content {
        max-width: 650px;
    }

    .hero-label {
        color: #f3dfc8;
        font-size: 12px;
        font-weight: 700;
        letter-spacing: 4px;
        text-transform: uppercase;
        margin-bottom: 18px;
    }

    .hero-title {
        font-family: 'Playfair Display', serif;
        font-size: 56px;
        line-height: 1.12;
        color: #fffaf3;
        font-weight: 500;
        margin-bottom: 18px;
    }

    .hero-description {
        color: #f5eee7;
        font-size: 16px;
        line-height: 1.8;
        max-width: 500px;
    }

    /* EDITORIAL SECTION */

    .eyebrow {
        font-size: 11px;
        letter-spacing: 3px;
        text-transform: uppercase;
        color: #a27c5d;
        font-weight: 700;
        margin-bottom: 10px;
    }

    .section-heading {
        font-family: 'Playfair Display', serif;
        color: #3d302b;
        font-size: 34px;
        margin-bottom: 8px;
    }

    .section-description {
        color: #897c72;
        font-size: 14px;
        margin-bottom: 25px;
    }

    /* LOGIN BRAND */

    .brand-title {
        font-family: 'Playfair Display', serif;
        font-size: 44px;
        color: #493632;
        text-align: center;
        font-weight: 500;
        margin-bottom: 5px;
    }

    .brand-subtitle {
        text-align: center;
        color: #9a8271;
        font-size: 14px;
        letter-spacing: 1px;
        margin-bottom: 30px;
    }

    .login-panel {
        background: #fffdf9;
        border: 1px solid #e8dfd3;
        padding: 25px;
        border-radius: 5px;
        box-shadow: 0 10px 35px rgba(55, 38, 25, 0.07);
    }

    /* LOGIN IMAGE */

    .login-photo {
        min-height: 560px;
        border-radius: 5px;
        background-image:
            linear-gradient(
                180deg,
                rgba(20, 15, 12, 0.05),
                rgba(20, 15, 12, 0.65)
            ),
            url("https://images.unsplash.com/photo-1516483638261-f4dbaf036963?auto=format&fit=crop&w=1400&q=85");
        background-position: center;
        background-size: cover;
        display: flex;
        align-items: end;
        padding: 35px;
    }

    .login-photo-title {
        color: white;
        font-family: 'Playfair Display', serif;
        font-size: 37px;
        line-height: 1.2;
    }

    .login-photo-text {
        color: #f4eee7;
        font-size: 14px;
    }

    /* DESTINATION IMAGE */

    .destination-image {
        border-radius: 4px;
        width: 100%;
        height: 170px;
        object-fit: cover;
    }

    /* DIVIDERS */

    hr {
        border-color: #e6ddd1;
    }

    /* LINKS */

    a {
        color: #94704f !important;
    }

    /* ALERTS */

    [data-testid="stAlert"] {
        border-radius: 5px;
    }

    /* FOOTER */

    .footer {
        text-align: center;
        color: #9a8b7e;
        font-size: 12px;
        letter-spacing: 1px;
        padding: 30px 0 10px;
    }

    </style>
    """, unsafe_allow_html=True)


# --------------------------------------------------
# SESSION STATE
# --------------------------------------------------

defaults = {
    "logged_in": False,
    "user_id": None,
    "user_name": "",
    "user_email": "",
    "trip_data": None
}

for key, value in defaults.items():

    if key not in st.session_state:
        st.session_state[key] = value


# --------------------------------------------------
# INITIALIZE
# --------------------------------------------------

init_db()
load_css()


# --------------------------------------------------
# AUTHENTICATION PAGE
# --------------------------------------------------

def show_auth_page():

    st.markdown("""
    <div class="brand-title">
        TRIPGENIUS
    </div>

    <div class="brand-subtitle">
        THE ART OF TRAVELLING BEAUTIFULLY
    </div>
    """, unsafe_allow_html=True)

    left, center, right = st.columns(
        [1.1, 1.3, 1.1],
        gap="large"
    )

    with left:

        st.markdown(f"""
        <div class="login-photo">
            <div>
                <div class="login-photo-title">
                    The world is<br>waiting for you.
                </div>
                <div class="login-photo-text">
                    Collect moments, not just destinations.
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

    with center:

        st.markdown(
            '<div class="login-panel">',
            unsafe_allow_html=True
        )

        login_tab, signup_tab = st.tabs([
            "SIGN IN",
            "CREATE ACCOUNT"
        ])

        with login_tab:

            st.markdown(
                "### Welcome back"
            )

            st.caption(
                "Your next beautiful journey starts here."
            )

            with st.form("login_form"):

                email = st.text_input(
                    "Email Address",
                    placeholder="you@example.com"
                )

                password = st.text_input(
                    "Password",
                    type="password",
                    placeholder="Enter your password"
                )

                submitted = st.form_submit_button(
                    "SIGN IN",
                    use_container_width=True
                )

            if submitted:

                user = authenticate_user(
                    email,
                    password
                )

                if user:

                    st.session_state.logged_in = True
                    st.session_state.user_id = user["id"]
                    st.session_state.user_name = user["name"]
                    st.session_state.user_email = user["email"]
                    st.session_state.trip_data = None

                    st.rerun()

                else:

                    st.error(
                        "Incorrect email or password."
                    )

        with signup_tab:

            st.markdown(
                "### Begin your story"
            )

            st.caption(
                "Create your account and start exploring."
            )

            with st.form("signup_form"):

                name = st.text_input(
                    "Full Name",
                    placeholder="Your name"
                )

                new_email = st.text_input(
                    "Email Address",
                    placeholder="you@example.com"
                )

                new_password = st.text_input(
                    "Create Password",
                    type="password"
                )

                confirm_password = st.text_input(
                    "Confirm Password",
                    type="password"
                )

                signup = st.form_submit_button(
                    "CREATE ACCOUNT",
                    use_container_width=True
                )

            if signup:

                if new_password != confirm_password:

                    st.error(
                        "Passwords do not match."
                    )

                else:

                    success, message = register_user(
                        name,
                        new_email,
                        new_password
                    )

                    if success:

                        st.success(message)

                        st.info(
                            "Please open the Sign In tab."
                        )

                    else:

                        st.error(message)

        st.markdown(
            '</div>',
            unsafe_allow_html=True
        )

    st.markdown("""
    <div class="footer">
        TRIPGENIUS AI &nbsp; | &nbsp;
        DISCOVER MORE. EXPERIENCE MORE.
    </div>
    """, unsafe_allow_html=True)


# --------------------------------------------------
# HOME DASHBOARD
# --------------------------------------------------

def show_home():

    st.markdown("""
    <div class="hero">
        <div class="hero-content">
            <div class="hero-label">
                YOUR NEXT CHAPTER STARTS HERE
            </div>

            <div class="hero-title">
                Travel beyond<br>the ordinary.
            </div>

            <div class="hero-description">
                Discover extraordinary destinations,
                create meaningful experiences and plan
                your next journey with TripGenius AI.
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("""
    <div class="eyebrow">
        A WORLD OF POSSIBILITIES
    </div>

    <div class="section-heading">
        Find your next escape.
    </div>

    <div class="section-description">
        A little inspiration for your next adventure.
    </div>
    """, unsafe_allow_html=True)

    col1, col2, col3 = st.columns(3)

    with col1:

        st.image(
            PARIS_IMAGE,
            use_container_width=True
        )

        st.markdown("### Paris, France")

        st.caption(
            "Romantic streets, timeless architecture and unforgettable evenings."
        )

    with col2:

        st.image(
            BEACH_IMAGE,
            use_container_width=True
        )

        st.markdown("### Tropical Escapes")

        st.caption(
            "Beautiful coastlines, peaceful beaches and turquoise waters."
        )

    with col3:

        st.image(
            MOUNTAIN_IMAGE,
            use_container_width=True
        )

        st.markdown("### Mountain Retreats")

        st.caption(
            "Scenic landscapes, fresh air and unforgettable views."
        )

    st.divider()

    st.markdown("""
    <div class="eyebrow">
        YOUR TRAVEL EXPERIENCE
    </div>

    <div class="section-heading">
        Thoughtfully planned. Beautifully experienced.
    </div>
    """, unsafe_allow_html=True)

    col1, col2, col3 = st.columns(3)

    with col1:

        st.markdown("### ✦ Personalised Plans")

        st.write(
            "Create a travel plan around your interests and budget."
        )

    with col2:

        st.markdown("### ✦ Smart Itineraries")

        st.write(
            "Organise your journey with a simple day-by-day itinerary."
        )

    with col3:

        st.markdown("### ✦ Your Saved Journeys")

        st.write(
            "Keep your travel plans together in one personal space."
        )


# --------------------------------------------------
# TRIP PLANNER
# --------------------------------------------------

def show_trip_planner():

    st.markdown("""
    <div class="eyebrow">
        DESIGN YOUR NEXT JOURNEY
    </div>

    <div class="section-heading">
        Where will life take you?
    </div>

    <div class="section-description">
        Tell us a little about your dream trip.
    </div>
    """, unsafe_allow_html=True)

    with st.form("trip_form"):

        destination = st.text_input(
            "Destination",
            placeholder="Example: Kyoto, Japan"
        )

        col1, col2 = st.columns(2)

        with col1:

            start_date = st.date_input(
                "Departure Date",
                value=date.today()
            )

        with col2:

            end_date = st.date_input(
                "Return Date",
                value=date.today() + timedelta(days=5)
            )

        col3, col4 = st.columns(2)

        with col3:

            travelers = st.number_input(
                "Number of Travellers",
                min_value=1,
                max_value=20,
                value=1
            )

        with col4:

            budget = st.number_input(
                "Total Budget (USD)",
                min_value=1.0,
                value=1000.0,
                step=100.0
            )

        interests = st.text_input(
            "Travel Interests",
            value="Sightseeing, Food, Culture",
            help="Separate interests with commas."
        )

        submitted = st.form_submit_button(
            "CREATE MY ITINERARY  →",
            use_container_width=True
        )

    if submitted:

        if not destination.strip():

            st.error(
                "Please enter your destination."
            )

        elif end_date < start_date:

            st.error(
                "Return date must be on or after departure date."
            )

        else:

            itinerary, estimated_total = make_itinerary(
                destination.strip(),
                start_date,
                end_date,
                travelers,
                budget,
                interests
            )

            st.session_state.trip_data = {

                "destination": destination.strip(),

                "start_date": start_date.isoformat(),

                "end_date": end_date.isoformat(),

                "travelers": int(travelers),

                "budget": float(budget),

                "interests": interests,

                "itinerary": itinerary,

                "estimated_total": estimated_total

            }

    # DISPLAY ITINERARY

    if st.session_state.trip_data:

        trip = st.session_state.trip_data

        st.divider()

        st.markdown("""
        <div class="eyebrow">
            YOUR JOURNEY AT A GLANCE
        </div>

        <div class="section-heading">
            Your travel story.
        </div>
        """, unsafe_allow_html=True)

        st.subheader(
            f"✦ {trip['destination']}"
        )

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "TRAVELLERS",
            trip["travelers"]
        )

        col2.metric(
            "YOUR BUDGET",
            f"${trip['budget']:,.2f}"
        )

        col3.metric(
            "ESTIMATED COST",
            f"${trip['estimated_total']:,.2f}"
        )

        st.caption(
            "Illustrative budget estimate, not live travel pricing."
        )

        for day in trip["itinerary"]:

            with st.expander(
                f"DAY {day['day']:02d}  |  {day['title']}",
                expanded=True
            ):

                st.markdown(
                    f"**{day['date']}**"
                )

                st.write(
                    day["description"]
                )

                st.caption(
                    f"TRAVEL FOCUS: {day['focus'].upper()}"
                )

        map_url = (
            "https://www.openstreetmap.org/search?query="
            + quote(trip["destination"])
        )

        st.markdown(
            f"[EXPLORE DESTINATION ON MAP ↗]({map_url})"
        )

        if st.button(
            "SAVE THIS JOURNEY",
            use_container_width=True
        ):

            with get_db() as db:

                db.execute("""
                    INSERT INTO trips (
                        destination,
                        start_date,
                        end_date,
                        travelers,
                        budget,
                        interests,
                        itinerary,
                        estimated_total,
                        created_at,
                        user_id
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    trip["destination"],
                    trip["start_date"],
                    trip["end_date"],
                    trip["travelers"],
                    trip["budget"],
                    trip["interests"],
                    json.dumps(trip["itinerary"]),
                    trip["estimated_total"],
                    datetime.now().isoformat(timespec="seconds"),
                    st.session_state.user_id
                ))

                db.commit()

            st.success(
                "Your journey has been saved successfully."
            )


# --------------------------------------------------
# SAVED TRIPS
# --------------------------------------------------

def show_saved_trips():

    st.markdown("""
    <div class="eyebrow">
        YOUR PERSONAL COLLECTION
    </div>

    <div class="section-heading">
        Journeys worth remembering.
    </div>

    <div class="section-description">
        All your saved travel plans, together in one place.
    </div>
    """, unsafe_allow_html=True)

    with get_db() as db:

        trips = db.execute(
            """
            SELECT * FROM trips
            WHERE user_id = ?
            ORDER BY id DESC
            """,
            (st.session_state.user_id,)
        ).fetchall()

    if not trips:

        st.info(
            "No saved journeys yet. Create your first travel plan!"
        )

        return

    for trip in trips:

        with st.expander(
            f"✦ {trip['destination']}  |  {trip['start_date']}"
        ):

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "TRAVELLERS",
                trip["travelers"]
            )

            col2.metric(
                "BUDGET",
                f"${trip['budget']:,.2f}"
            )

            col3.metric(
                "ESTIMATED COST",
                f"${trip['estimated_total']:,.2f}"
            )

            st.write(
                f"**Return date:** {trip['end_date']}"
            )

            st.write(
                f"**Interests:** {trip['interests']}"
            )

            itinerary = json.loads(
                trip["itinerary"]
            )

            for day in itinerary:

                st.markdown(
                    f"**Day {day['day']} — {day['title']}**"
                )

                st.caption(day["date"])

                st.write(day["description"])

            if st.button(
                "DELETE JOURNEY",
                key=f"delete_{trip['id']}"
            ):

                with get_db() as db:

                    db.execute(
                        """
                        DELETE FROM trips
                        WHERE id = ? AND user_id = ?
                        """,
                        (
                            trip["id"],
                            st.session_state.user_id
                        )
                    )

                    db.commit()

                st.success(
                    "Journey deleted."
                )

                st.rerun()


# --------------------------------------------------
# ABOUT PAGE
# --------------------------------------------------

def show_about():

    st.markdown("""
    <div class="eyebrow">
        OUR STORY
    </div>

    <div class="section-heading">
        Travel is more than reaching a destination.
    </div>
    """, unsafe_allow_html=True)

    st.image(
        HERO_IMAGE,
        use_container_width=True
    )

    st.write("""
    TripGenius AI is a travel planning application designed
    to help people organise their journeys and explore
    destinations with ease.

    Our goal is to make travel planning simple, organised
    and enjoyable.

    ### What you can do

    - Create an account and securely log in.
    - Plan trips to destinations around the world.
    - Generate sample day-by-day itineraries.
    - Estimate travel budgets.
    - Save and manage your travel plans.
    - Explore destinations through OpenStreetMap.

    ### Technology

    - Python
    - Streamlit
    - SQLite
    - HTML and CSS styling

    ### Current version

    Itinerary generation is rule-based. Budget calculations
    are illustrative and do not use live hotel, flight or
    transportation prices. Maps open through an external
    OpenStreetMap link.
    """)


# --------------------------------------------------
# MAIN APPLICATION
# --------------------------------------------------

if not st.session_state.logged_in:

    show_auth_page()

else:

    with st.sidebar:

        st.markdown(
            "# TRIPGENIUS"
        )

        st.caption(
            "THE ART OF TRAVELLING BEAUTIFULLY"
        )

        st.divider()

        st.markdown(
            f"### Welcome, {st.session_state.user_name}"
        )

        st.caption(
            st.session_state.user_email
        )

        st.divider()

        page = st.radio(
            "NAVIGATION",
            [
                "Home",
                "Plan Your Trip",
                "My Trips",
                "About"
            ],
            label_visibility="collapsed"
        )

        st.divider()

        st.markdown(
            "✦ Discover more. Experience more."
        )

        if st.button(
            "SIGN OUT",
            use_container_width=True
        ):

            st.session_state.logged_in = False
            st.session_state.user_id = None
            st.session_state.user_name = ""
            st.session_state.user_email = ""
            st.session_state.trip_data = None

            st.rerun()

    if page == "Home":

        show_home()

    elif page == "Plan Your Trip":

        show_trip_planner()

    elif page == "My Trips":

        show_saved_trips()

    elif page == "About":

        show_about()

    st.markdown("""
    <div class="footer">
        TRIPGENIUS AI &nbsp; • &nbsp;
        MADE FOR THE LOVE OF TRAVEL
    </div>
    """, unsafe_allow_html=True)
