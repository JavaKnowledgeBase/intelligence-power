from pathlib import Path


APP_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = APP_DIR / "data"
CACHE_DIR = DATA_DIR / "cache"
VECTOR_DIR = DATA_DIR / "vector_store"

POWERBALL_DATASET_ID = "d6yy-54nr"
POWERBALL_CSV_URL = (
    f"https://data.ny.gov/api/views/{POWERBALL_DATASET_ID}/rows.csv?accessType=DOWNLOAD"
)

WHITE_BALL_COUNT = 5
WHITE_BALL_MIN = 1
WHITE_BALL_MAX = 69
POWERBALL_MIN = 1
POWERBALL_MAX = 26
DEFAULT_LOOKBACK_YEARS = 10
DEFAULT_LINE_COUNT = 8

for directory in (DATA_DIR, CACHE_DIR, VECTOR_DIR):
    directory.mkdir(parents=True, exist_ok=True)
