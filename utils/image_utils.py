from __future__ import annotations
from pathlib import Path
import base64
MIMES={".png":"image/png",".jpg":"image/jpeg",".jpeg":"image/jpeg",".webp":"image/webp"}
def image_data_uri(path):
    path=Path(path)
    if not path.exists() or path.suffix.lower() not in MIMES: return None
    try: return f"data:{MIMES[path.suffix.lower()]};base64,{base64.b64encode(path.read_bytes()).decode()}"
    except OSError: return None
