import os
from dotenv import load_dotenv

load_dotenv()

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
MODEL_NAME = "claude-sonnet-4-20250514"
MAX_TOKENS = 8192

DATA_DIR = os.path.join(os.path.dirname(__file__), "data", "sample")
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "output")
