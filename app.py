from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3
import json
import os
from datetime import date, datetime
from urllib.parse import quote

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key")
DB_PATH = os.path.join(os.path.dirname(__file__), "trips.db")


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
        db.commit()


def make_itinerary(destination, start_date, end_date, travelers, budget, interests):
    """Creates a useful demo itinerary. Replace this function with an AI API later."""
    start = date.fromisoformat(start_date)
    end = date.fromisoformat(end_date)
    days = (end - start).days + 1

    interest_list = [item.strip() for item in interests.split(",") if item.strip()]
    if not interest_list:
        interest_list = ["sightseeing", "local food", "culture"]

    suggestions = [
        ("Arrival & orientation", "Arrive, check in, explore the nearby area, and enjoy a relaxed local dinner."),
        ("Discover the highlights", "Visit the destination's best-known landmark, explore its historic or central district, and take photos."),
        ("Local culture & food", "Explore a museum, market, cultural attraction, or neighborhood. Try a local specialty for lunch."),
        ("Nature & hidden gems", "Spend time at a scenic viewpoint, garden, waterfront, park, or less-crowded local attraction."),
        ("Flexible exploration", "Choose an activity based on your interests, shop for souvenirs, and enjoy a relaxed evening."),
        ("Departure", "Enjoy breakfast, check out, and leave enough time for your onward journey.")
    ]

    itinerary = []
    for index in range(days):
        title, description = suggestions[min(index, len(suggestions) - 1)]
        if index >= len(suggestions):
            title = f"Explore {destination}"
            description = f"Use this day to explore another neighborhood or attraction in {destination}."
        chosen_interest = interest_list[index % len(interest_list)]
        itinerary.append({
            "day": index + 1,
            "date": (start.replace(day=start.day) if index == 0 else start).isoformat(),
            "title": title,
            "description": description,
            "focus": chosen_interest.title()
        })
        # Correct date arithmetic for month/year boundaries.
        itinerary[-1]["date"] = (start + __import__("datetime").timedelta(days=index)).isoformat()

    # Simple planning estimate, not live pricing or a booking quote.
    daily_per_person = max(45, min(float(budget) / max(days * travelers, 1), 350))
    estimated_total = round(daily_per_person * days * travelers, 2)

    return itinerary, estimated_total


@app.route("/")
def home():
    today = date.today().isoformat()
    return render_template("index.html", today=today)


@app.route("/plan", methods=["POST"])
def plan():
    destination = request.form.get("destination", "").strip()
    start_date = request.form.get("start_date", "")
    end_date = request.form.get("end_date", "")
    interests = request.form.get("interests", "sightseeing, food").strip()
    try:
        travelers = int(request.form.get("travelers", "1"))
        budget = float(request.form.get("budget", "1000"))
        if not destination or not start_date or not end_date:
            raise ValueError("Please complete all required fields.")
        start = date.fromisoformat(start_date)
        end = date.fromisoformat(end_date)
        if end < start:
            raise ValueError("Return date must be on or after the departure date.")
        if travelers < 1 or travelers > 20:
            raise ValueError("Travelers must be between 1 and 20.")
        if budget <= 0:
            raise ValueError("Budget must be greater than zero.")
    except ValueError as error:
        flash(str(error) or "Please check your trip details.", "error")
        return redirect(url_for("home"))

    itinerary, estimated_total = make_itinerary(
        destination, start_date, end_date, travelers, budget, interests
    )
    map_url = "https://www.openstreetmap.org/search?query=" + quote(destination)
    return render_template(
        "result.html",
        destination=destination,
        start_date=start_date,
        end_date=end_date,
        travelers=travelers,
        budget=budget,
        interests=interests,
        itinerary=itinerary,
        estimated_total=estimated_total,
        map_url=map_url
    )


@app.route("/save", methods=["POST"])
def save_trip():
    try:
        destination = request.form["destination"]
        start_date = request.form["start_date"]
        end_date = request.form["end_date"]
        travelers = int(request.form["travelers"])
        budget = float(request.form["budget"])
        interests = request.form["interests"]
        itinerary = json.loads(request.form["itinerary"])
        estimated_total = float(request.form["estimated_total"])
        with get_db() as db:
            db.execute("""
                INSERT INTO trips
                (destination, start_date, end_date, travelers, budget, interests,
                 itinerary, estimated_total, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                destination, start_date, end_date, travelers, budget, interests,
                json.dumps(itinerary), estimated_total, datetime.now().isoformat(timespec="seconds")
            ))
            db.commit()
        flash("Your trip has been saved to My Trips.", "success")
    except (KeyError, ValueError, TypeError, json.JSONDecodeError):
        flash("The trip could not be saved. Please generate it again.", "error")
    return redirect(url_for("my_trips"))


@app.route("/trips")
def my_trips():
    with get_db() as db:
        trips = db.execute("SELECT * FROM trips ORDER BY id DESC").fetchall()
    return render_template("trips.html", trips=trips)


@app.route("/trips/<int:trip_id>")
def trip_detail(trip_id):
    with get_db() as db:
        trip = db.execute("SELECT * FROM trips WHERE id = ?", (trip_id,)).fetchone()
    if trip is None:
        flash("Trip not found.", "error")
        return redirect(url_for("my_trips"))
    return render_template(
        "saved_trip.html",
        trip=trip,
        itinerary=json.loads(trip["itinerary"]),
        map_url="https://www.openstreetmap.org/search?query=" + quote(trip["destination"])
    )


@app.post("/trips/<int:trip_id>/delete")
def delete_trip(trip_id):
    with get_db() as db:
        db.execute("DELETE FROM trips WHERE id = ?", (trip_id,))
        db.commit()
    flash("Trip deleted.", "success")
    return redirect(url_for("my_trips"))


@app.route("/about")
def about():
    return render_template("about.html")


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
