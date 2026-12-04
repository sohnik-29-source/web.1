# TripGenius AI

A Flask-based travel-planning capstone prototype.

## Features in this version
- Premium responsive landing page
- Trip form with destination, dates, travellers, budget and interests
- Demo day-by-day itinerary generator
- Illustrative budget estimate
- Save, view and delete trips using SQLite
- Destination search links through OpenStreetMap

## Requirements
- Python 3.10+
- Internet connection for Google Fonts and destination photos (the app itself runs locally)

## Setup on Windows
Open a terminal in this folder and run:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe app.py
```

Open http://127.0.0.1:5000 in your browser.

If PowerShell blocks activation, you do not need to activate the virtual environment. Use the `.venv\Scripts\python.exe` commands above.

## Notes
This is a working MVP/demo, not a live travel booking service. The current itinerary and cost calculation are rule-based examples. Hotel inventory, live prices, live weather, route planning and generative AI are not connected yet. Do not present sample estimates as verified quotes.

## Suggested next development steps
1. Add a generative AI provider with an API key stored in an environment variable.
2. Add geocoding and interactive map markers.
3. Integrate trusted hotel/activity data providers.
4. Add user accounts and secure authentication.
5. Add PDF export and automated tests.
