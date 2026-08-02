# TCPC Schedule of Investments — Portfolio Explorer

Interactive viewer over BlackRock TCPC's quarterly Schedule of Investments
(2021-03-31 → 2026-03-31), sourced from public SEC filings.

## Run locally

```bash
python3 -m venv venv
venv/bin/pip install -r requirements.txt
venv/bin/streamlit run app.py
```

Opens at http://localhost:8501.

## Deploy (Streamlit Community Cloud)

The app is self-contained: it reads `data/tcpc_2021-03-31_2026-03-31_soi.csv`
(bundled). Push this folder to a GitHub repo and point
https://share.streamlit.io at `app.py`.

Data is parsed for display only — the CSV stays raw.
