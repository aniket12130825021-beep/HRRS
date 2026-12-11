"""An interactive, human-friendly command-line hotel room reservation system."""

from datetime import date
from config import DATE_FORMAT
from hotel_ops import (
    load_rooms, load_bookings, save_bookings, read_date, phone_is_valid,
    room_is_free, make_bill, next_id, show_analytics
)


def display_rooms(rooms):
    """Display the full hotel room catalog with pricing and capacity."""
    print("\n" + "--- 🏨 AVAILABLE ROOM CATALOG ---")
    for room in rooms.values():
        print(f"• Room {room['room_id']:<3} | {room['room_type']:<10} | "
              f"Rs. {room['price']:,.2f} per night | Max Guests: {room['max_guests']}")


def display_bookings(bookings):
    """Display all guest reservations in the system."""
    print("\n" + "--- 📋 GUEST BOOKINGS RECORD ---")
    if not bookings:
        print("No bookings found in the system yet.")
        return
    for b in bookings:
        status_icon = "✅" if b['status'] == 'Confirmed' else "❌"
        print(f"{b['booking_id']} | {b['guest_name']:<18} | Room {b['room_id']} | "
              f"{b['check_in']} to {b['check_out']} ({b['nights']} nights) | "
              f"{status_icon} {b['status']} | Rs. {b['total_bill']:,.2f}")


def check_availability(rooms, bookings):
    """Check which rooms are available for a given date range."""
    print("\n" + "--- 🔍 CHECK ROOM AVAILABILITY ---")
    try:
        start = read_date(input("Enter check-in date (YYYY-MM-DD): "))
        end = read_date(input("Enter check-out date (YYYY-MM-DD): "))
        if end <= start:
            print("⚠️ Check-out date must be after the check-in date.")
            return
        found = False
        print(f"\nRooms available from {start.strftime(DATE_FORMAT)} to {end.strftime(DATE_FORMAT)}:")
        for room_id, room in rooms.items():
            if room_is_free(room_id, start, end, bookings):
                print(f"  • Room {room_id}: {room['room_type']} — Rs. {room['price']:,.2f}/night (Capacity: {room['max_guests']} guests)")
                found = True
        if not found:
            print("❌ Unfortunately, no rooms are available for your selected dates.")
    except ValueError:
        print("⚠️ Please enter dates in the correct format: YYYY-MM-DD (e.g., 2026-12-15).")


def add_booking(rooms, bookings):
    """Create a new room reservation for a guest with validation and bill calculation."""
    print("\n" + "--- 📝 NEW ROOM RESERVATION ---")
    guest = " ".join(input("Enter guest full name: ").split()).title()
    phone = input("Enter 10-digit phone number: ").strip()
    room_id = input("Enter preferred Room ID: ").strip()

    if not guest:
        print("⚠️ Guest name cannot be empty.")
        return
    if not phone_is_valid(phone):
        print("⚠️ Please enter a valid 10-digit phone number.")
        return
    if room_id not in rooms:
        print("⚠️ That room ID does not exist in our catalog. Please view rooms first.")
        return

    try:
        start = read_date(input("Enter check-in date (YYYY-MM-DD): "))
        end = read_date(input("Enter check-out date (YYYY-MM-DD): "))
    except ValueError:
        print("⚠️ Invalid date format. Please use YYYY-MM-DD.")
        return

    if end <= start:
        print("⚠️ Check-out date must be after check-in date.")
        return
    if not room_is_free(room_id, start, end, bookings):
        print("⚠️ Sorry, that room is already booked for the selected dates.")
        return

    nights = (end - start).days
    bill = make_bill(rooms[room_id]["price"], nights)
    
    booking = {
        "booking_id": next_id(bookings),
        "guest_name": guest,
        "phone": phone,
        "room_id": room_id,
        "check_in": start.strftime(DATE_FORMAT),
        "check_out": end.strftime(DATE_FORMAT),
        "nights": nights,
        "total_bill": bill["total"],
        "status": "Confirmed"
    }
    
    bookings.append(booking)
    save_bookings(bookings)
    
    print("\n" + "=" * 40)
    print("🎉 BOOKING CONFIRMED SUCCESSFULLY!")
    print("=" * 40)
    print(f"Booking Reference ID : {booking['booking_id']}")
    print(f"Guest Name           : {guest}")
    print(f"Assigned Room        : {room_id} ({rooms[room_id]['room_type']})")
    print(f"Stay Duration        : {nights} night(s) ({start.strftime(DATE_FORMAT)} to {end.strftime(DATE_FORMAT)})")
    print(f"----------------------------------------")
    print(f"Room Charge          : Rs. {bill['base']:,.2f}")
    if bill['discount'] > 0:
        print(f"Long-Stay Discount   : -Rs. {bill['discount']:,.2f}")
    print(f"Taxable Amount       : Rs. {bill['taxable']:,.2f}")
    print(f"GST ({bill['gst_rate']}%)           : Rs. {bill['gst']:,.2f}")
    print(f"----------------------------------------")
    print(f"Total Amount Payable : Rs. {bill['total']:,.2f}")
    print("=" * 40)


def cancel_booking(bookings):
    """Cancel an existing confirmed booking by its ID."""
    print("\n" + "--- ❌ CANCEL A BOOKING ---")
    booking_id = input("Enter Booking ID to cancel (e.g., B001): ").strip().upper()
    for booking in bookings:
        if booking["booking_id"] == booking_id:
            if booking["status"] == "Cancelled":
                print("ℹ️ This booking has already been cancelled.")
            else:
                booking["status"] = "Cancelled"
                save_bookings(bookings)
                print(f"✅ Booking {booking_id} has been successfully cancelled.")
            return
    print(f"❌ We couldn't find a booking with ID '{booking_id}'.")


def main():
    """Main application loop for the Hotel Room Reservation System."""
    rooms = load_rooms()
    bookings, skipped = load_bookings(rooms)
    
    print("\n" + "★" * 55)
    print("      WELCOME TO THE HOTEL ROOM RESERVATION SYSTEM")
    print("★" * 55)
    print(f"✨ System initialized: Loaded {len(rooms)} rooms and {len(bookings)} bookings.")
    if skipped > 0:
        print(f"ℹ️ Note: {skipped} malformed booking record(s) were gracefully skipped.")

    while True:
        print("\n" + "=" * 50)
        print("                  MAIN MENU")
        print("=" * 50)
        print("1. 🏨 View available rooms")
        print("2. 🔍 Check room availability by date")
        print("3. 📝 Book a room")
        print("4. 📋 View all guest bookings")
        print("5. ❌ Cancel a booking")
        print("6. 📊 Generate analytics & revenue report")
        print("7. 👋 Exit system")
        print("-" * 50)
        
        choice = input("Please choose an option (1-7): ").strip()
        
        if choice == "1":
            display_rooms(rooms)
        elif choice == "2":
            check_availability(rooms, bookings)
        elif choice == "3":
            add_booking(rooms, bookings)
        elif choice == "4":
            display_bookings(bookings)
        elif choice == "5":
            cancel_booking(bookings)
        elif choice == "6":
            show_analytics(rooms, bookings)
        elif choice == "7":
            print("\n👋 Thank you for using the Hotel Room Reservation System. Have a wonderful day!")
            break
        else:
            print("⚠️ Invalid choice. Please enter a number between 1 and 7.")


if __name__ == "__main__":
    main()
