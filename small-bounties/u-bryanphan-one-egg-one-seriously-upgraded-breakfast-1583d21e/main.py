from pathlib import Path

breakfast = (
    "Spread grated Parmesan thinly in a nonstick pan over medium heat. "
    "Crack one egg on top. When the white sets, snap off a crisp, salty edge "
    "and dunk it in the silky yolk."
)
Path("/output/entry.txt").write_text(breakfast, encoding="utf-8")
