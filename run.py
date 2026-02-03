"""Simple run script for the Speech Recording & Transcription App."""

import sys
from pathlib import Path

# Add app directory to path
app_dir = Path(__file__).parent / "app"
sys.path.insert(0, str(app_dir))

from main import main

if __name__ == "__main__":
    main()
