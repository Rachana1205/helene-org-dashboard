# Hurricane Helene — Organization Communication Dashboard

Descriptive analysis of how organizations (news, government, emergency management,
nonprofits, etc.) used X/Twitter around Hurricane Helene's landfall (Sept 2024).

## Run locally
```
pip install -r requirements.txt
python prepare_data.py      # builds data/org_tweets.parquet (needs ../output + ../tweets_helene_XAPI.csv)
streamlit run app.py
```

## Deploy on Streamlit Community Cloud
1. Push this `analysis/` folder (including `data/org_tweets.parquet` and `data/meta.json`) to a GitHub repo.
2. Go to share.streamlit.io → New app → point to `app.py`.
   (The parquet + meta files are committed, so the cloud app doesn't need the raw tweets.)

## What's inside
- **Timing & Landfall** — hourly volume, hours-from-landfall curve, storm phases, daily rhythm
- **Shelter & Evacuation** — shelter/evac messaging vs total volume, evacuation-leads-shelter timing, who drives it
- **Regional** — per-state volume & shelter share, per-state curves around landfall
- **What They're Saying** — theme prevalence, theme mix by phase, top orgs, readable tweet samples
