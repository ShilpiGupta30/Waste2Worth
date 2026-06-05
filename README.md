# Waste2Worth

Waste2Worth is a Python desktop application that connects surplus food, clothes, and essential items with nearby NGOs and volunteers using category-aware, expiry-aware, urgency-aware, and offline distance-based matching.

## Tech Stack

- Python
- Tkinter / CustomTkinter
- CSV storage for a simple hackathon demo

## Features

- Dashboard with donation and need summaries
- Entry page with a blue-themed platform introduction and hero image
- Add donor surplus items
- Add NGO needs
- Store donor and NGO contact details
- Generate smart matches with scoring
- Calculate approximate distance offline using latitude, longitude, and the Haversine formula
- Claim suggested donations for pickup/delivery coordination
- CSV-backed data storage

## Run

```bash
pip install -r requirements.txt
python app.py
```

## Matching Logic

Matches are scored using:

- Category match
- NGO urgency
- Expiry priority
- Quantity fit
- Approximate geographic distance using the Haversine formula
