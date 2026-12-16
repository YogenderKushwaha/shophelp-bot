from pathlib import Path

# Project root = the folder that contains "src"
BASE_DIR = Path(__file__).resolve().parent.parent

# Central settings. Change things here, not all over the code.
MODEL_NAME = "gemini-3.5-flash-lite"
DATA_DIR = BASE_DIR / "data"