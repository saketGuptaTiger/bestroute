## Fuel price assessment (Django)

This implements the backend API requested in `Job title_ Django Developer _ Remote.docx`.

### What it does

- Accepts **start** and **finish** locations within the USA
- Geocodes locations using a free API (Open-Meteo Geocoding) and reverse-geocodes stop points to a **US state code** (BigDataCloud reverse-geocode client)
- Fetches a route (single call) from a free routing API (OSRM public server)
- Chooses **cost-effective fuel stops** using the provided fuel price CSV, assuming:
  - max range: **500 miles**
  - fuel economy: **10 miles per gallon**
- Returns route polyline + suggested fuel stops + estimated total fuel spend
- Uses a small DB-backed cache for geocoding so repeated calls are fast

### Setup

```bash
cd /Users/saketgupta/Downloads/Django_assessment
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
```

### Initialize DB + import CSV

```bash
. .venv/bin/activate
python manage.py migrate
python manage.py import_fuel_prices --truncate
```

### Run server

```bash
. .venv/bin/activate
python manage.py runserver
```

### API

`POST /api/route-fuel-plan/`

Body:

```json
{
  "start": "Dallas, TX",
  "finish": "Atlanta, GA"
}
```

Optional overrides:

```json
{
  "start": "Dallas, TX",
  "finish": "Atlanta, GA",
  "max_range_miles": 500,
  "mpg": 10
}
```

