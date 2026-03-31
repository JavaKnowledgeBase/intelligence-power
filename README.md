# Power Numbers

Small Streamlit app that:

- downloads Powerball draw history from NY Open Data
- keeps about the last 10 years of draws
- stores each draw in a local Chroma vector store
- returns multiple suggested lines instead of one number

## Run

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

## Notes

- The historical dataset source is `Lottery Powerball Winning Numbers: Beginning 2010`
  from NY Open Data / Data.gov.
- This app is for experimentation and entertainment only.
- The vector embeddings are numeric features built from each draw, so the app does not
  need an external embedding model.
