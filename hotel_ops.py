"""Core operational logic for managing hotel rooms, reservations, validation, billing, and analytics."""

import csv
from datetime import datetime, date
import statistics

from config import (
    GST_LIMIT, GST_LOW, GST_HIGH, LONG_STAY_NIGHTS,
    LONG_STAY_DISCOUNT, DATE_FORMAT, ROOMS_FILE, BOOKINGS_FILE,
    SUMMARY_FILE, CHART_FILE
)


def read_date(value):
    """Convert a YYYY-MM-DD string into a date object safely."""
    return datetime.strptime(value.strip(), DATE_FORMAT).date()


def phone_is_valid(phone):
    """Verify that the phone number contains exactly 10 digits."""
    phone = phone.strip()
    return phone.isdigit() and len(phone) == 10


def load_rooms():
    """Load room inventory from the CSV file into a dictionary."""
    rooms = {}
    with open(ROOMS_FILE, newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            try:
                room_id = row["room_id"].strip()
                price = float(row["price_per_night"])
                guests = int(row["max_guests"])
                if room_id and price > 0 and guests > 0:
                    rooms[room_id] = {
                        "room_id": room_id,
                        "room_type": row["room_type"].strip().title(),
                        "price": price,
                        "max_guests": guests,
                    }
            except (ValueError, KeyError):
                continue
    return rooms


def load_bookings(rooms):
    """Load existing guest bookings from CSV, validating records and filtering out errors."""
    bookings = []
    skipped = 0
    if not BOOKINGS_FILE.exists():
        return bookings, skipped

    with open(BOOKINGS_FILE, newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            try:
                guest = " ".join(row["guest_name"].split()).title()
                phone = row["phone"].strip()
                room_id = row["room_id"].strip()
                check_in = read_date(row["check_in"])
                check_out = read_date(row["check_out"])
                status = row["status"].strip().title()
                if (not guest or not phone_is_valid(phone) or room_id not in rooms
                        or check_out <= check_in):
                    skipped += 1
                    continue
                if status not in ("Confirmed", "Cancelled"):
                    status = "Confirmed"
                bookings.append({
                    "booking_id": row["booking_id"].strip().upper(),
                    "guest_name": guest,
                    "phone": phone,
                    "room_id": room_id,
                    "check_in": check_in.strftime(DATE_FORMAT),
                    "check_out": check_out.strftime(DATE_FORMAT),
                    "nights": (check_out - check_in).days,
                    "total_bill": float(row["total_bill"]),
                    "status": status,
                })
            except (ValueError, KeyError, AttributeError):
                skipped += 1
    return bookings, skipped


def save_bookings(bookings):
    """Save the updated list of bookings back to the CSV storage file."""
    fields = ["booking_id", "guest_name", "phone", "room_id", "check_in",
              "check_out", "nights", "total_bill", "status"]
    with open(BOOKINGS_FILE, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(bookings)


def room_is_free(room_id, check_in, check_out, bookings):
    """Check date availability for a room. Note: Check-out day is available for the next guest."""
    for booking in bookings:
        if booking["room_id"] == room_id and booking["status"] == "Confirmed":
            old_in = read_date(booking["check_in"])
            old_out = read_date(booking["check_out"])
            if check_in < old_out and check_out > old_in:
                return False
    return True


def make_bill(price, nights):
    """Calculate itemized bill including base cost, long-stay discounts, and tiered GST."""
    base = price * nights
    discount = base * LONG_STAY_DISCOUNT if nights >= LONG_STAY_NIGHTS else 0
    taxable = base - discount
    nightly_price = taxable / nights
    gst_rate = GST_LOW if nightly_price <= GST_LIMIT else GST_HIGH
    gst = taxable * gst_rate
    return {
        "base": round(base, 2),
        "discount": round(discount, 2),
        "taxable": round(taxable, 2),
        "gst_rate": int(gst_rate * 100),
        "gst": round(gst, 2),
        "total": round(taxable + gst, 2),
    }


def next_id(bookings):
    """Generate the next sequential booking ID (e.g., B002, B003)."""
    numbers = [int(b["booking_id"][1:]) for b in bookings
               if b["booking_id"].startswith("B") and b["booking_id"][1:].isdigit()]
    return f"B{max(numbers, default=0) + 1:03d}"


def show_analytics(rooms, bookings):
    """Compute and display hotel revenue analytics, export CSV summary, and generate a bar chart."""
    confirmed = [b for b in bookings if b["status"] == "Confirmed"]
    cancelled = [b for b in bookings if b["status"] == "Cancelled"]
    bills = [b["total_bill"] for b in confirmed]
    revenue = sum(bills)
    
    print("\n" + "=" * 40)
    print("         HOTEL PERFORMANCE SUMMARY")
    print("=" * 40)
    print(f"🏨 Total Rooms in Catalog : {len(rooms)}")
    print(f"✅ Confirmed Bookings     : {len(confirmed)}")
    print(f"❌ Cancelled Bookings     : {len(cancelled)}")
    print(f"💰 Total Confirmed Revenue: Rs. {revenue:,.2f}")
    if bills:
        print(f"📈 Average Bill Amount    : Rs. {statistics.mean(bills):,.2f}")
        print(f"📊 Median Bill Amount     : Rs. {statistics.median(bills):,.2f}")

    by_type = {}
    for room in rooms.values():
        kind = room["room_type"]
        by_type.setdefault(kind, {"rooms": 0, "bookings": 0, "revenue": 0})
        by_type[kind]["rooms"] += 1
    for booking in confirmed:
        kind = rooms[booking["room_id"]]["room_type"]
        by_type[kind]["bookings"] += 1
        by_type[kind]["revenue"] += booking["total_bill"]

    SUMMARY_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(SUMMARY_FILE, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["Room Type", "Rooms", "Confirmed Bookings", "Revenue (INR)"])
        for kind, values in by_type.items():
            writer.writerow([kind, values["rooms"], values["bookings"], f"{values['revenue']:.2f}"])

    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        kinds = list(by_type)
        values = [by_type[k]["revenue"] for k in kinds]
        
        plt.figure(figsize=(8, 5))
        plt.bar(kinds, values, color=["#4c72b0", "#55a868", "#c44e52"])
        plt.title("Confirmed Revenue by Room Type", fontsize=14, fontweight="bold")
        plt.xlabel("Room Type", fontsize=12)
        plt.ylabel("Revenue (INR)", fontsize=12)
        plt.grid(axis="y", linestyle="--", alpha=0.7)
        plt.tight_layout()
        plt.savefig(CHART_FILE)
        plt.close()
        print("✨ Success! CSV summary report and revenue bar chart saved to the 'outputs' folder.")
    except ImportError:
        print("📝 CSV summary report saved successfully. Install 'matplotlib' if you'd like to generate visual charts too!")
