
import streamlit as st
import sqlite3
import json
from datetime import date, datetime, timedelta
from urllib.parse import quote

st.set_page_config(
    page_title="TripGenius AI",
    page_icon="✈️",
    layout="wide"
)

DB_PATH = "trips.db"


def get_db():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_db():
    with get_db() as db:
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
                created_at TEXT NOT NULL
            )
        """)


def make_itinerary(destination, start_date, end_date,
                   travelers, budget, interests):

    days = (end_date - start_date).days + 1

    interest_list = [
        item.strip() for item in interests.split(",")
        if item.strip()
    ]

    if not interest_list:
        interest_list = ["Sightseeing", "Local food", "Culture"]

    suggestions = [
        ("Arrival & orientation",
         "Arrive, check in, explore the nearby area and enjoy local dinner."),
        ("Discover the highlights",
         "Visit famous landmarks and explore the central district."),
        ("Local culture & food",
         "Explore museums, markets and try local specialities."),
        ("Nature & hidden gems",
         "Visit scenic viewpoints, gardens, parks or waterfronts."),
        ("Flexible exploration",
         "Explore another neighbourhood and enjoy a relaxed evening."),
        ("Departure",
         "Enjoy breakfast, check out and prepare for your journey.")
    ]

    itinerary = []

    for index in range(days):

        if index < len(suggestions):
            title, description = suggestions[index]
        else:
            title = f"Explore {destination}"
            description = f"Explore more attractions in {destination}."

        itinerary.append({
            "day": index + 1,
            "date": (start_date + timedelta(days=index)).isoformat(),
            "title": title,
            "description": description,
            "focus": interest_list[index % len(interest_list)].title()
        })

    daily_per_person = max(
        45,
        min(budget / max(days * travelers, 1), 350)
    )

    estimated_total = round(
        daily_per_person * days * travelers, 2
    )

    return itinerary, estimated_total


init_db()

st.title("✈️ TripGenius AI")
st.subheader("Your Smart Travel Planner")
st.write("Plan your next adventure with a personalised demo itinerary.")

plan_tab, saved_tab, about_tab = st.tabs(
    ["🧳 Plan Your Trip", "📌 My Trips", "ℹ️ About"]
)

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
            st.error("Return date must be on or after departure date.")

        else:
            itinerary, estimated_total = make_itinerary(
                destination,
                start_date,
                end_date,
                travelers,
                budget,
                interests
            )

            st.session_state["trip_data"] = {
                "destination": destination.strip(),
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat(),
                "travelers": travelers,
                "budget": budget,
                "interests": interests,
                "itinerary": itinerary,
                "estimated_total": estimated_total
            }

    if "trip_data" in st.session_state:

        trip = st.session_state["trip_data"]

        st.divider()
        st.header("🌍 Your Travel Itinerary")

        st.subheader(trip["destination"])

        col1, col2, col3 = st.columns(3)

        col1.metric("Travellers", trip["travelers"])
        col2.metric("Budget", f"${trip['budget']:,.2f}")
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
                st.write(f"**Focus:** {day['focus']}")

        map_url = (
            "https://www.openstreetmap.org/search?query="
            + quote(trip["destination"])
        )

        st.markdown(
            f"[🗺️ Explore destination on OpenStreetMap]({map_url})"
        )

        if st.button("💾 Save This Trip"):

            with get_db() as db:
                db.execute("""
                    INSERT INTO trips (
                        destination, start_date, end_date,
                        travelers, budget, interests,
                        itinerary, estimated_total, created_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    trip["destination"],
                    trip["start_date"],
                    trip["end_date"],
                    trip["travelers"],
                    trip["budget"],
                    trip["interests"],
                    json.dumps(trip["itinerary"]),
                    trip["estimated_total"],
                    datetime.now().isoformat(timespec="seconds")
                ))

            st.success("Your trip has been saved successfully!")

with saved_tab:

    st.header("📌 My Saved Trips")

    with get_db() as db:
        trips = db.execute(
            "SELECT * FROM trips ORDER BY id DESC"
        ).fetchall()

    if not trips:
        st.info("You have not saved any trips yet.")

    else:
        for trip in trips:

            with st.expander(
                f"🌍 {trip['destination']} - {trip['start_date']}"
            ):

                st.write(f"Return date: {trip['end_date']}")
                st.write(f"Travellers: {trip['travelers']}")
                st.write(f"Budget: ${trip['budget']:,.2f}")
                st.write(
                    f"Estimated cost: ${trip['estimated_total']:,.2f}"
                )

                itinerary = json.loads(trip["itinerary"])

                for day in itinerary:
                    st.write(
                        f"**Day {day['day']}: {day['title']}**"
                    )
                    st.write(day["description"])

                if st.button(
                    "Delete Trip",
                    key=f"delete_{trip['id']}"
                ):
                    with get_db() as db:
                        db.execute(
                            "DELETE FROM trips WHERE id = ?",
                            (trip["id"],)
                        )
                    st.rerun()

with about_tab:

    st.header("About TripGenius AI")

    st.write("""
    TripGenius AI is a smart travel planning application.

    Its purpose is to help travellers organise their journeys,
    create sample itineraries, estimate travel budgets
    and save their travel plans.

    **Current version:** Rule-based demo itinerary and
    illustrative budget estimation.
    """)
