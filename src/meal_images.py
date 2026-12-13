"""Shared naming and display dimensions for generated meal images."""

import re

PATTERN = re.compile(r"meal(\d{4})_c(\d{3})_p(\d{3})\.jpg$", re.IGNORECASE)
MAX_W, MAX_H = 1200, 800
