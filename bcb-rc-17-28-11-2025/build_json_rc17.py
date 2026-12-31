"""Generate the flat RC 17 structure from the checked-in original transcription."""
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE.parent / "scripts"))
from regulatory_structure import main

if __name__ == "__main__":
    main(17, BASE)
