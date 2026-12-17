# Zomato Delhi NCR Dashboard

An interactive Streamlit dashboard for exploring Delhi NCR restaurants from
`zomato.csv`.

## Run locally

```powershell
py -m pip install -r requirements.txt
py -m streamlit run app.py
```

Use the sidebar to filter by city, main cuisine, and price band. The dashboard
shows restaurant and rating KPIs, cuisine/locality/price charts, and a map of
restaurants with valid coordinates. Missing delivery ratings are excluded
from the average.