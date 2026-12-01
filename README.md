# UNO MOTORS — Fleet Service & Smart Reminder Web Application
**Pointe-Noire, Republic of the Congo**

A lightweight, bilingual (**English / French**) full-stack web application built to digitize garage intake/exit (Gate-In / Gate-Out), track simplified service costs (**Parts Price**, **Oil Price**, **Fitting Charges**), and automatically generate an **Evening Call List** for the next day.

---

## Quick Start (Zero External Dependencies)

Requires **Python 3.10+** (standard library only — no `pip` or `npm` installation needed).

```bash
cd uno-motors-app
python3 server.py
```

Then open **http://localhost:8080** in any desktop or mobile browser.

### Deploy Online (Render Free Tier + Neon PostgreSQL)
1. Create a free PostgreSQL database on [Neon](https://neon.tech) and copy its connection string (`postgresql://...?sslmode=require`).
2. Deploy this repo on [Render](https://render.com) using the included `render.yaml` Blueprint (or create a Web Service running `pip install -r requirements.txt` and `python3 server.py`), and set `DATABASE_URL` + `UNO_ADMIN_PASS`, `UNO_BOSS_PASS`, `UNO_GARAGE_PASS`, `UNO_HELPER_PASS`.
3. Push your existing local data (`uno_motors.db`) to Neon once from your computer:
```bash
pip install psycopg[binary]
DATABASE_URL="postgresql://..." python3 sync_sqlite_to_postgres.py
```

To initialize a fresh SQLite database (`uno_motors.db`) locally with custom passwords (or reseed from `../VEHICLE_WORKSHOP_REPORT_BY_TRUCK.xlsx`):
```bash
UNO_ADMIN_PASS="..." UNO_BOSS_PASS="..." UNO_GARAGE_PASS="..." UNO_HELPER_PASS="..." python3 seed_db.py --reseed
```

---

## User Roles & Accounts

| Role | Username | Password | Capabilities |
| :--- | :--- | :--- | :--- |
| **Admin (Master Control)** | `addy` | *(configured)* | Full system access, approves Shop Helper's new vehicle & phone-change requests, merges duplicates, edits service rules & user accounts, exports data, views all financials & audit logs. |
| **Boss (Owner Dashboard)** | `vijpra` | *(configured)* | Executive statistics: lifetime & monthly volume split (**Parts Price**, **Oil Price**, **Fitting Charges**), 12-month trend, fleet health by category, call conversion rate, top customers, CSV exports, audit logs. |
| **Garage In-charge** | `tvsgarage` | *(configured)* | Checks vehicles in & out of the garage (**Gate-In / Gate-Out**), enters mileage with lower-km typo guard, quick-tap service presets, updates Parts/Oil/Fitting prices, prints bilingual Job Cards + *Billet d'Embarquement*. |
| **Salesgirl / Shop Helper** | `tvsshoppnr` | *(configured)* | Views vehicle database (operational details only, financials hidden), works **Tomorrow's Evening Call List** (`tel:` direct dial, 1-tap WhatsApp reminder, call disposition logging), submits **New Vehicle** & **Phone Change** requests to Admin. |

---

## Service Reminder Rules by Vehicle Category *(Whichever Comes First)*

1. **Bikes & 3-Wheelers (TVS / Haojin):** Every **1,000 km** or **1 Month** *(includes predictive daily-km tracking at ~125 km/day for commercial bikes doing 100–150 km/day)*.
2. **4-Wheeler Cars, Pickups & Vans (Foton Pickup/Van, GWM, Hilux, Bestune):** Every **5,000 km** or **6 Months**.
3. **Trucks (Ashok Leyland, FAW, Howo, Foton Light Duty/Dumper, Iveco):** Every **10,000 km** or **6 Months**.
4. **Forklifts & Machinery (Hangcha):** Every **1,000 km / 250 hrs** or **3 Months**.

All rules are editable anytime under **Admin & Rules** in the web interface.
