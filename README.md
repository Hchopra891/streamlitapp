# Dealer Funnel Dashboard (Streamlit)

Interactive Streamlit dashboard built with dummy dealer data to track:
- Users -> Leads -> Sales funnel
- Conversion rates (`users -> leads`, `leads -> sales`)
- Monthly trends
- Year-over-year (YoY) growth
- AI-style summary insights
- PDF report download

## Tech Stack
- Python
- Streamlit
- Pandas
- NumPy
- Matplotlib

## Project Files
- `app.py` - Main Streamlit app
- `requirements.txt` - Python dependencies
- `README.md` - Documentation

## Run Locally
1. Open terminal in project folder:
   ```bash
   cd /Users/himanshuchopra/Desktop/hack_dashboard
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Start Streamlit:
   ```bash
   streamlit run app.py
   ```
4. Open the local URL shown in terminal (usually `http://localhost:8501`).

## Deploy on Streamlit Community Cloud (Free)
1. Push this project to a GitHub repository.
2. Go to [https://share.streamlit.io](https://share.streamlit.io) and sign in.
3. Click **New app**.
4. Select:
   - Repository: your GitHub repo
   - Branch: `main`
   - Main file path: `app.py`
5. Click **Deploy**.

Your app URL will be public and can be opened on phone, tablet, and desktop browsers.

## Notes
- Data is dummy/generated for demonstration.
- You can edit the data-generation logic in `make_dummy_data()` inside `app.py`.
