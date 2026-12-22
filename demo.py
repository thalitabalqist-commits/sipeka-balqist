"""Data simulasi deterministik: bukan data PT Jasa Raharja."""
import random
from datetime import datetime, timedelta
import pandas as pd
from core import REGIONS

def make_demo():
    rng = random.Random(42)
    rows = []
    for i, region in enumerate(REGIONS):
        count = 14 + ((i * 29) % 73)
        for j in range(count):
            date = datetime(2025, 7, 1) + timedelta(days=rng.randrange(184), hours=rng.randrange(24), minutes=rng.randrange(60))
            rows.append({"Wilayah":region,"Lokasi":f"Lokasi simulasi {i+1}-{j+1}","Waktu Kejadian":date.strftime("%d/%m/%Y %H:%M:%S")})
    return pd.DataFrame(rows + rows[:12])
