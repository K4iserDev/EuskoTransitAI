from pathlib import Path
from db.connection import get_db

BASE = Path(__file__).resolve().parent
SCHEMAS = BASE / "schemas"

if __name__ == "__main__":
   print("hola")