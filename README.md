# Parking Slot Management System
  A full-featured Django-based Parking Slot Management System built with Class-Based Views. This application allows Admins, Parking Managers, and Drivers to efficiently manage parking lots, slots, reservations, check-ins, and check-outs with real-time slot tracking, dynamic pricing, and automated email notifications via Celery.
## Features
### User Roles & Authentication
 - Email-based login — no username required
 - Three roles: Admin, Parking Manager, and Driver
 - Role-based permissions using Django Groups
 - Driver self-registration with license plate and vehicle type
## Parking Lot & Slot Management (Admin)
 - Create and manage multiple parking lots with capacity limits
 - Define individual parking slots per lot (Standard, Compact, EV Charging, Disabled)
 - Slot capacity enforcement — cannot exceed lot capacity
 - Dynamic pricing rules per slot type
 - Slot status tracking: Available, Occupied, Reserved, Out of Service
## Reservations (Driver)
 - View real-time slot availability filtered by vehicle type
 - Book a compatible slot by selecting the avilable slots
 - Cancel active reservations
 - View full booking history with final fees
## Check-in / Check-out (Parking Manager)
 - Confirm driver check-in by verifying reservation
 - Automatic fee calculation on check-out (actual duration × hourly rate)
 - View live checkout table and full booking history with total hours and final fee
## Email Notifications (Celery + Redis)
 - Booking confirmation email with slot details and PIN
 - Expiry warning email (15 minutes before reservation ends)
 - Check-out receipt email with fee breakdown
## Admin Panel
 - Adimn panel for updating and defining hourly rate for all slot types

## How to Install and Run
## 1. Clone the Repository

```bash
git clone https://github.com/Mallow-Python-March-2026/Kavin-Prasad-Kanagaraj.git
```
## 2. Install Poetry

If you don't have Poetry installed:

```
pip install poetry
```
## 3. Install Dependencies
```
poetry install
```
## 4. Activate the Virtual Environment
```
poetry env activate
```
## 5. Configure .env

### Key variables to set in .env:
```
SECRET_KEY=your-secret-key
```
# Email
```
EMAIL_HOST_USER=your_mailtrap_user
EMAIL_HOST_PASSWORD=your_mailtrap_password
```
## 6. Run Migrations
```
python manage.py makemigrations
python manage.py migrate
```
## 7. Set Up Groups and Permissions
```
python manage.py setup_groups
```
## 8. Create a Superuser (Admin)
```
python manage.py createsuperuser
```
After creating the superuser, define the prices for slot type
## 9. Start Redis
```
redis-server
```
## 10. Start Celery Worker
```
celery -A slot_management worker --loglevel=info
```
## 11. Start Celery Beat 
```
celery -A slot_management beat --loglevel=info
```
## 12. Run the Development Server
```
python manage.py runserver
```
Visit: **http://127.0.0.1:8000/**

## How to Use

### Admin

1. Log in at `http://127.0.0.1:8000/accounts/login/`
2. Go to **Parking Lots** → Add lots with name, address, and capacity
3. Go to **Slots** → Add slots per lot (cannot exceed lot capacity)

### Driver

1. Register at `http://127.0.0.1:8000/accounts/register/`
   - Enter full name, email, vehicle type, and license plate
2. Log in and you will see available slots
3. Select a slot and enter start/end time to book
4. Receive a confirmation email with booking PIN
5. View bookings at **My Bookings** and cancel if needed

---

### Parking Manager

1. Log in and go to **Check-in / Check-out**
2. **Check In** tab — find the driver's reservation and click **Check In**
3. **Check Out** tab — find the vehicle and click **Check Out** to generate the bill
4. Driver receives an email receipt with final fee and duration
5. **Booking History** shows total hours and final fee

## Running Tests
```
python manage.py test
```
---

## Goodbye!

Thank you for taking the time to explore this Django Parking Slot Management System project. I hope you found it helpful and informative as you continue learning Django, Celery, and full-stack web development.

If you have any questions, suggestions, or improvements, feel free to open an issue or contribute to the project.

Happy coding and happy parking!

---
