"""
Configuration Settings for the Hotel Room Reservation System (HRRS).
Defines core file paths, tax rates, and long-stay discount parameters.
"""

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent
ROOMS_FILE = PROJECT_ROOT / "data" / "rooms.csv"
BOOKINGS_FILE = PROJECT_ROOT / "data" / "bookings.csv"
SUMMARY_FILE = PROJECT_ROOT / "outputs" / "analytics_summary.csv"
CHART_FILE = PROJECT_ROOT / "outputs" / "hotel_analytics_charts.png"

# Tax and pricing policies
GST_LIMIT = 7500
GST_LOW = 0.05
GST_HIGH = 0.18
LONG_STAY_NIGHTS = 5
LONG_STAY_DISCOUNT = 0.10
DATE_FORMAT = "%Y-%m-%d"

