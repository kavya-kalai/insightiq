"""InsightIQ Streamlit Cloud Entrypoint.

Delegates execution to app/main.py and bridges Streamlit Cloud secrets to os.environ.
"""

from __future__ import annotations
import os
from pathlib import Path
import runpy
import dotenv
import streamlit as st

# 1. Bridge Streamlit Cloud Secrets to os.environ
try:
    if "GEMINI_API_KEY" in st.secrets:
        os.environ["GEMINI_API_KEY"] = str(st.secrets["GEMINI_API_KEY"])
except Exception:
    pass

# 2. Load local .env if present
root = Path(__file__).resolve().parent
dotenv.load_dotenv(root / ".env")

# 3. Execute the full application in app/main.py
app_main_path = root / "app" / "main.py"
runpy.run_path(str(app_main_path), run_name="__main__")

