
import streamlit as st
import sqlite3
import json
import hashlib
import hmac
import secrets
from pathlib import Path
from datetime import date, datetime, timedelta
from urllib.parse import quote

# PAGE CONFIGURATION

st.set_page_config(
    page_title="TripGenius AI",
    page_icon="✈️",
    layout="wide"
)

DB_PATH = Path(__file__).parent / "trips.db"


# DATABASE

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


# PASSWORD HASHING

def hash_password(password, salt=None):
    if salt is None:
        salt = secrets.token_bytes(16)

    hashed = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        200000
    )

    return salt.hex(), hashed.hex()


def verify_password(password, salt_hex, stored_hash):
    salt = bytes.fromhex(salt_hex)
    _, entered_hash = hash_password(password, salt)

    return hmac.compare_digest(
        entered_hash,
        stored_hash
    )


# SIGN UP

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
            cursor = db.execute("""
                INSERT INTO users
                (name, email, password_salt, password_hash, created_at)
                VALUES (?, ?, ?, ?, ?)
            """, (
                name,
                email,
                salt,
                password_hash,
                datetime.now().isoformat(timespec="seconds")
            ))

            db.commit()

        return True, "Account created successfully!"

    except sqlite3.IntegrityError:
        return False, "This email is already registered."


# LOGIN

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


# ITINERARY GENERATION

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
            "Arrival & Relaxation",
            "Arrive at your destination, check in and explore nearby places."
        ),
        (
            "Explore Famous Attractions",
            "Visit popular landmarks and discover the beauty of the city."
        ),
        (
            "Food & Local Culture",
            "Explore local markets, museums and traditional food."
        ),
        (
            "Nature & Adventure",
            "Visit beautiful gardens, parks, beaches or scenic viewpoints."
        ),
        (
            "Shopping & Exploration",
            "Explore shopping streets and discover hidden places."
        ),
        (
            "Departure",
            "Enjoy breakfast, check out and prepare for your journey."
        )
    ]

    itinerary = []

    for index in range(days):

        if index < len(suggestions):
            title, description = suggestions[index]
        else:
            title = f"Explore {destination}"
            description = (
                f"Discover more attractions and experiences in {destination}."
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


# SESSION STATE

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


# PINK AND LAVENDER THEME

def load_css():
    st.markdown("""
    <style>

    @import url(
        'https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Playfair+Display:wght@500;600;700&display=swap'
    );

    /* MAIN BACKGROUND */

    .stApp {
        background: linear-gradient(
            135deg,
            #fff5f7 0%,
            #f8f0ff 50%,
            #fffaf2 100%
        );
        color: #493849;
        font-family: 'DM Sans', sans-serif;
    }

    .main .block-container {
        padding-top: 2rem;
        padding-bottom: 3rem;
        max-width: 1200px;
    }

    /* HEADINGS */

    h1, h2, h3 {
        font-family: 'Playfair Display', serif !important;
        color: #914f75 !important;
    }

    h1 {
        font-size: 42px !important;
    }

    p, label {
        color: #665365;
    }

    /* SIDEBAR */

    [data-testid="stSidebar"] {
        background: linear-gradient(
            180deg,
            #f9e5ef,
            #eee5fa
        );
        border-right: 1px solid #eed5e4;
    }

    /* BUTTONS */

    div.stButton > button,
    div.stFormSubmitButton > button {
        background: linear-gradient(
            90deg,
            #d77da5,
            #a985c9
        );
        color: white !important;
        border: none;
        border-radius: 14px;
        min-height: 45px;
        font-weight: 600;
        transition: 0.3s ease;
    }

    div.stButton > button:hover,
    div.stFormSubmitButton > button:hover {
        background: linear-gradient(
            90deg,
            #bd608d,
            #9167b7
        );
        transform: translateY(-2px);
        box-shadow: 0 5px 15px #d7b4ce;
    }

    /* INPUTS */

    .stTextInput input,
    .stNumberInput input,
    .stDateInput input {
        background-color: #fffafd;
        border: 1px solid #e8c8da;
        border-radius: 12px;
        color: #493849;
    }

    [data-baseweb="select"] > div {
        background-color: #fffafd;
        border-radius: 12px;
        border-color: #e8c8da;
    }

    /* METRIC CARDS */

    [data-testid="stMetric"] {
        background: rgba(255, 255, 255, 0.85);
        border: 1px solid #efd9e7;
        border-radius: 16px;
        padding: 15px;
        box-shadow: 0 4px 16px rgba(174, 117, 153, 0.08);
    }

    /* EXPANDERS */

    [data-testid="stExpander"] {
        background: rgba(255, 255, 255, 0.85);
        border: 1px solid #efd9e7;
        border-radius: 16px;
    }

    /* TABS */

    .stTabs [data-baseweb="tab-list"] {
        gap: 12px;
    }

    .stTabs [data-baseweb="tab"] {
        background-color: #f8eaf2;
        border-radius: 12px 12px 0 0;
        color: #914f75;
        padding: 10px 18px;
    }

    .stTabs [aria-selected="true"] {
        background-color: #e9c4d9 !important;
        color: #743c60 !important;
    }

    /* LOGIN BRAND */

    .brand-title {
        font-family: 'Playfair Display', serif;
        font-size: 48px;
        font-weight: 700;
        color: #a65381;
        text-align: center;
        margin-bottom: 8px;
    }

    .brand-subtitle {
        color: #92758f;
        text-align: center;
        font-size: 16px;
        margin-bottom: 30px;
    }

    /* LOGIN CARD */

    .login-card {
        background: rgba(255, 255, 255, 0.75);
        padding: 25px;
        border-radius: 22px;
        border: 1px solid #f0d6e6;
        box-shadow: 0 8px 30px rgba(180, 120, 160, 0.10);
    }

    /* DIVIDERS */

    hr {
        border-color: #ead5e3;
    }

    /* LINKS */

    a {
        color: #ad5d91 !important;
    }

    /* ALERTS */

    [data-testid="stAlert"] {
        border-radius: 14px;
    }

    </style>
    """, unsafe_allow_html=True)


load_css()
init_db()


# LOGIN AND SIGNUP PAGE

def show_auth_page():

    st.markdown(
        '<div class="brand-title">✈️ TripGenius AI</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="brand-subtitle">'
        'Discover places. Create memories. Plan smarter. 💗'
        '</div>',
        unsafe_allow_html=True
    )

    left, center, right = st.columns([1, 1.2, 1])

    with center:

        st.markdown(
            '<div class="login-card">',
            unsafe_allow_html=True
        )

        login_tab, signup_tab = st.tabs([
            "Login",
            "Create Account"
        ])

        with login_tab:

            st.subheader("Welcome Back!")

            st.write(
                "Sign in to continue planning your journeys."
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

                login_submitted = st.form_submit_button(
                    "Login",
                    use_container_width=True
                )

            if login_submitted:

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
                    st.error("Incorrect email or password.")

        with signup_tab:

            st.subheader("Start Your Journey 💕")

            st.write(
                "Create an account to save your travel plans."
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
                    type="password",
                    help="Use at least 8 characters."
                )

                confirm_password = st.text_input(
                    "Confirm Password",
                    type="password"
                )

                signup_submitted = st.form_submit_button(
                    "Create Account",
                    use_container_width=True
                )

            if signup_submitted:

                if new_password != confirm_password:

                    st.error("Passwords do not match.")

                else:

                    success, result = register_user(
                        name,
                        new_email,
                        new_password
                    )

                    if success:
                        st.success(result)
                        st.info(
                            "Open the Login tab to sign in."
                        )
                    else:
                        st.error(result)

        st.markdown(
            '</div>',
            unsafe_allow_html=True
        )

    st.caption(
        "TripGenius AI • Smart travel planning for your next adventure"
    )


# MAIN TRIP PLANNER

def show_trip_planner():

    st.title("✈️ TripGenius AI")

    st.subheader("Your Smart Travel Planner 💗")

    st.write(
        "Plan your next adventure with a personalised demo itinerary."
    )

    plan_tab, saved_tab, about_tab = st.tabs([
        "🧳 Plan Your Trip",
        "📌 My Trips",
        "ℹ️ About"
    ])

    # PLAN YOUR TRIP

    with plan_tab:

        st.header("Create Your Travel Plan")

        with st.form("trip_form"):

            destination = st.text_input(
                "Destination",
                placeholder="Example: Paris, France"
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
                "✨ Generate My Trip",
                use_container_width=True
            )

        if submitted:

            if not destination.strip():
                st.error("Please enter a destination.")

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

        # DISPLAY TRIP

        if st.session_state.trip_data:

            trip = st.session_state.trip_data

            st.divider()

            st.header("🌸 Your Travel Itinerary")

            st.subheader(trip["destination"])

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Travellers",
                trip["travelers"]
            )

            col2.metric(
                "Budget",
                f"${trip['budget']:,.2f}"
            )

            col3.metric(
                "Estimated Cost",
                f"${trip['estimated_total']:,.2f}"
            )

            for day in trip["itinerary"]:

                with st.expander(
                    f"Day {day['day']} - {day['title']}",
                    expanded=True
                ):

                    st.write(f"📅 {day['date']}")

                    st.write(day["description"])

                    st.write(
                        f"**Focus:** {day['focus']}"
                    )

            map_url = (
                "https://www.openstreetmap.org/search?query="
                + quote(trip["destination"])
            )

            st.markdown(
                f"[🗺️ Explore destination on OpenStreetMap]({map_url})"
            )

            if st.button(
                "💗 Save This Trip",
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
                    "Your trip has been saved successfully! 💕"
                )

    # MY TRIPS

    with saved_tab:

        st.header("📌 My Saved Trips")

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
                "You have not saved any trips yet."
            )

        else:

            for trip in trips:

                with st.expander(
                    f"🌷 {trip['destination']} - {trip['start_date']}"
                ):

                    st.write(
                        f"Return date: {trip['end_date']}"
                    )

                    st.write(
                        f"Travellers: {trip['travelers']}"
                    )

                    st.write(
                        f"Budget: ${trip['budget']:,.2f}"
                    )

                    st.write(
                        f"Estimated cost: ${trip['estimated_total']:,.2f}"
                    )

                    itinerary = json.loads(
                        trip["itinerary"]
                    )

                    for day in itinerary:

                        st.write(
                            f"**Day {day['day']}: {day['title']}**"
                        )

                        st.write(
                            f"📅 {day['date']}"
                        )

                        st.write(day["description"])

                        st.write(
                            f"Focus: {day['focus']}"
                        )

                    if st.button(
                        "Delete Trip",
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

                        st.success("Trip deleted.")

                        st.rerun()

    # ABOUT

    with about_tab:

        st.header("About TripGenius AI 🌸")

        st.write("""
        TripGenius AI is a smart travel planning application
        designed to help travellers organise their journeys.

        Features include:

        - User registration and login
        - Personalised demo itineraries
        - Travel budget estimation
        - Saving and managing trips
        - Exploring destinations through OpenStreetMap

        **Technology Used:**
        Python, Streamlit and SQLite.

        **Current Version:**
        This version uses rule-based itinerary generation.
        Budget estimates are illustrative and are not live travel prices.
        """)


# APPLICATION ENTRY POINT

if not st.session_state.logged_in:

    show_auth_page()

else:

    with st.sidebar:

        st.markdown("## ✈️ TripGenius AI")

        st.success(
            f"Welcome, {st.session_state.user_name}! 💗"
        )

        st.caption(
            st.session_state.user_email
        )

        st.divider()

        st.markdown(
            "### Your Travel Space 🌷"
        )

        st.write(
            "Plan beautiful journeys and save your memories."
        )

        if st.button(
            "Logout",
            use_container_width=True
        ):

            st.session_state.logged_in = False
            st.session_state.user_id = None
            st.session_state.user_name = ""
            st.session_state.user_email = ""
            st.session_state.trip_data = None

            st.rerun()

    show_trip_planner()
