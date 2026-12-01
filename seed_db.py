#!/usr/bin/env python3
"""Database schema, historical Excel importer, and reminder engine seeder for UNO Motors."""

import datetime
import hashlib
import hmac
import json
import os
import re
import secrets
import xml.etree.ElementTree as ET
import zipfile
from collections import defaultdict

from db import (
    BASE_DIR,
    DB_PATH,
    IS_POSTGRES,
    execute_ddl,
    get_conn,
    get_table_columns,
    insert_returning_id,
)

MASTER_XLSX = os.path.join(os.path.dirname(BASE_DIR), "VEHICLE_WORKSHOP_REPORT_BY_TRUCK.xlsx")


def hash_password(password: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000)
    return f"{salt}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt, expected_hex = stored_hash.split("$", 1)
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000)
        return hmac.compare_digest(dk.hex(), expected_hex)
    except Exception:
        return False


def add_months(dt: datetime.date, months: int) -> datetime.date:
    y = dt.year + (dt.month - 1 + months) // 12
    m = (dt.month - 1 + months) % 12 + 1
    # clamp day to month end
    for d in (dt.day, 30, 29, 28):
        try:
            return datetime.date(y, m, d)
        except ValueError:
            continue
    return datetime.date(y, m, 28)


def classify_vehicle_category(model: str) -> str:
    m = (model or "").upper().strip()
    if any(k in m for k in [
        "FORKLIFT", "HANGCHA", "CHARIOT", "PALLET"
    ]):
        return "forklift"
    if any(k in m for k in [
        "TVS", "HLX", "APACHE", "KING", "JUPITER", "NTORQ", "NEO", "ROCKZ", "ROCKS",
        "XL 100", "XL100", "XL 70", "HAOJIN", "MOTO", "TRICYCLE", "3W", "2W", "BIKE", "ZT 125", "VICTOR"
    ]):
        return "bike_3w"
    if any(k in m for k in [
        "PICKUP", "PICK UP", "PICK PU", "VAN", "CAR", "HILUX", "BESTUNE", "WINGLE",
        "TUNLAND", "DARGO", "TANK", "JOLION", "POER", "TOYOTA", "SUV", "4X4", "4X2"
    ]):
        return "car_4w"
    return "truck"


def classify_line_item(part_no: str, desc: str) -> str:
    text = f"{part_no or ''} {desc or ''}".upper()
    if any(w in text for w in [
        "LABOUR", "LABOR", "CHARGES", "CHARGE", "FITTING", "WELDING",
        "WORKSHOP SERVICE", "GENERAL INSPECTION", "CHECK UP", "CHECKUP", "CLEANING"
    ]):
        return "fitting"
    if any(w in text for w in [
        "ENGINE OIL", "GEAR OIL", "AXLE OIL", "CLUTCH OIL", "BRAKE OIL", "HYDRAULIC OIL",
        "COOLANT", "GREASE", "ATF", "LUBRICANT", "LUBE", "MOTO SAE", "E9999998", "E999998",
        "G9999997", "DISTILE WATER", "DISTILLED WATER", "FLUID"
    ]):
        return "oil"
    if "SERVICE" in text and "OIL" not in text and "FILTER" not in text:
        return "fitting"
    return "parts"


def parse_clean_int(val: str) -> int:
    if not val:
        return 0
    s = re.sub(r"[^0-9]", "", str(val).split(".")[0])
    try:
        return int(s) if s else 0
    except ValueError:
        return 0


def normalize_congo_phone(raw: str, strict: bool = False) -> tuple[str, bool]:
    """Normalize Congo phones to 9 digits starting with 04, 05, or 06 (restores Excel-stripped leading 0)."""
    s = (raw or "").strip()
    if not s or s.upper() in {"NA", "N/A", "-", "NONE"}:
        return ("", True)

    digits = re.sub(r"\D", "", s)
    if digits.startswith("00242"):
        digits = digits[5:]
    elif digits.startswith("242") and len(digits) in (11, 12):
        digits = digits[3:]

    # Excel strips leading 0 from numeric phone numbers like 064957062 -> 64957062
    if len(digits) == 8 and digits[0] in ("4", "5", "6"):
        digits = "0" + digits

    if re.fullmatch(r"0[456]\d{7}", digits):
        return (digits, True)

    if strict:
        raise ValueError("Phone number must start with 04, 05, or 06 and have 9 digits (e.g. 05 330 25 25).")

    # Historical cleanup: discard pure text like 'PATRICK', keep malformed digits only if >= 7 digits
    if len(digits) >= 7:
        return (digits, False)
    return ("", False)


def normalize_congo_plate(raw: str, strict: bool = False) -> tuple[str, bool]:
    """Normalize Congo number plates to '123 AB 4' (3 digits, 2 letters, 1 letter/digit)."""
    cleaned = re.sub(r"[\s\-]+", " ", (raw or "").strip().upper())
    if not cleaned:
        if strict:
            raise ValueError("Plate number is required.")
        return ("", False)

    m = re.fullmatch(r"(\d{3})\s*([A-Z]{2})\s*([A-Z0-9])", cleaned)
    if m:
        return (f"{m.group(1)} {m.group(2)} {m.group(3)}", True)

    if strict:
        raise ValueError("Plate number must be 3 digits, 2 letters, and 1 letter/digit (e.g. 311 AP 5).")
    return (cleaned, False)


def parse_excel_serial(serial_str: str) -> str | None:
    if not serial_str:
        return None
    try:
        days = int(float(serial_str))
        if days < 30000 or days > 60000:
            return None
        dt = datetime.date(1899, 12, 30) + datetime.timedelta(days=days)
        return dt.isoformat()
    except Exception:
        return None


def normalize_time(val: str) -> str:
    s = (val or "").strip()
    if not s or s in {"-", "NA", "N/A"}:
        return ""
    # Handle Excel fractional time if present
    try:
        f = float(s)
        if 0 <= f < 1:
            total_mins = int(round(f * 24 * 60))
            return f"{total_mins // 60:02d}:{total_mins % 60:02d}"
    except ValueError:
        pass
    return s


def create_schema(conn) -> None:
    execute_ddl(
        conn,
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            full_name TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('admin','boss','garage','helper')),
            phone TEXT DEFAULT '',
            active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS sessions (
            token TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            expires_at TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS service_rules (
            category_code TEXT PRIMARY KEY,
            name_en TEXT NOT NULL,
            name_fr TEXT NOT NULL,
            interval_km INTEGER NOT NULL,
            interval_months INTEGER NOT NULL,
            warn_km INTEGER NOT NULL,
            warn_days INTEGER NOT NULL,
            default_daily_km INTEGER NOT NULL DEFAULT 0,
            use_daily_estimate INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS vehicles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            reg_no TEXT NOT NULL,
            customer_name TEXT NOT NULL,
            phone TEXT DEFAULT '',
            driver_name TEXT DEFAULT '',
            category TEXT NOT NULL DEFAULT 'truck',
            model TEXT DEFAULT '',
            chassis_no TEXT DEFAULT '',
            colour TEXT DEFAULT '',
            last_service_date TEXT DEFAULT '',
            last_km INTEGER NOT NULL DEFAULT 0,
            avg_daily_km INTEGER NOT NULL DEFAULT 0,
            next_due_date TEXT DEFAULT '',
            next_due_km INTEGER NOT NULL DEFAULT 0,
            reminder_status TEXT NOT NULL DEFAULT 'ok',
            snooze_until TEXT DEFAULT '',
            total_visits INTEGER NOT NULL DEFAULT 0,
            total_spend INTEGER NOT NULL DEFAULT 0,
            notes TEXT DEFAULT '',
            created_by TEXT DEFAULT 'system',
            approved_by TEXT DEFAULT 'admin',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_vehicles_reg ON vehicles(reg_no);
        CREATE INDEX IF NOT EXISTS idx_vehicles_status ON vehicles(reminder_status);
        CREATE INDEX IF NOT EXISTS idx_vehicles_category ON vehicles(category);

        CREATE TABLE IF NOT EXISTS vehicle_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            request_type TEXT NOT NULL DEFAULT 'add_vehicle' CHECK(request_type IN ('add_vehicle','phone_change')),
            target_vehicle_id INTEGER REFERENCES vehicles(id) ON DELETE CASCADE,
            reg_no TEXT NOT NULL,
            customer_name TEXT NOT NULL,
            old_phone TEXT DEFAULT '',
            phone TEXT DEFAULT '',
            driver_name TEXT DEFAULT '',
            category TEXT NOT NULL DEFAULT 'truck',
            model TEXT DEFAULT '',
            chassis_no TEXT DEFAULT '',
            colour TEXT DEFAULT '',
            current_km INTEGER NOT NULL DEFAULT 0,
            notes TEXT DEFAULT '',
            status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','approved','rejected')),
            requested_by TEXT NOT NULL,
            reviewed_by TEXT DEFAULT '',
            review_notes TEXT DEFAULT '',
            created_at TEXT NOT NULL,
            reviewed_at TEXT DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS visits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            jc_no TEXT NOT NULL,
            vehicle_id INTEGER NOT NULL REFERENCES vehicles(id) ON DELETE CASCADE,
            service_date TEXT NOT NULL,
            gate_in_at TEXT DEFAULT '',
            gate_out_at TEXT DEFAULT '',
            status TEXT NOT NULL DEFAULT 'completed' CHECK(status IN ('checked_in','in_progress','completed','cancelled')),
            kms INTEGER NOT NULL DEFAULT 0,
            service_type TEXT NOT NULL DEFAULT 'routine',
            customer_voice TEXT DEFAULT '',
            observations TEXT DEFAULT '',
            action_taken TEXT DEFAULT '',
            presets_json TEXT DEFAULT '[]',
            technician TEXT DEFAULT '',
            parts_price INTEGER NOT NULL DEFAULT 0,
            oil_price INTEGER NOT NULL DEFAULT 0,
            fitting_charges INTEGER NOT NULL DEFAULT 0,
            total_amount INTEGER NOT NULL DEFAULT 0,
            payment_status TEXT DEFAULT '',
            driver_name TEXT DEFAULT '',
            driver_contact TEXT DEFAULT '',
            source_sheet TEXT DEFAULT 'WEB_APP',
            created_by TEXT DEFAULT 'system',
            completed_by TEXT DEFAULT '',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_visits_vehicle ON visits(vehicle_id);
        CREATE INDEX IF NOT EXISTS idx_visits_date ON visits(service_date);
        CREATE INDEX IF NOT EXISTS idx_visits_status ON visits(status);

        CREATE TABLE IF NOT EXISTS call_list (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            call_date TEXT NOT NULL,
            vehicle_id INTEGER NOT NULL REFERENCES vehicles(id) ON DELETE CASCADE,
            priority_rank INTEGER NOT NULL DEFAULT 3,
            reason_code TEXT NOT NULL DEFAULT 'due_date',
            reason_detail TEXT DEFAULT '',
            status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','confirmed','no_answer','snoozed','already_serviced','wrong_number')),
            appointment_date TEXT DEFAULT '',
            notes TEXT DEFAULT '',
            called_by TEXT DEFAULT '',
            called_at TEXT DEFAULT '',
            created_at TEXT NOT NULL,
            UNIQUE(call_date, vehicle_id)
        );

        CREATE INDEX IF NOT EXISTS idx_call_date ON call_list(call_date);

        CREATE TABLE IF NOT EXISTS audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            role TEXT NOT NULL,
            action TEXT NOT NULL,
            target_type TEXT DEFAULT '',
            target_id TEXT DEFAULT '',
            details TEXT DEFAULT '',
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS app_settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );
        """
    )


def seed_defaults(conn) -> None:
    now = datetime.datetime.now().isoformat(timespec="seconds")

    default_users = [
        ("addy", os.environ.get("UNO_ADMIN_PASS", "change_admin_pass"), "Aditya (Admin)", "admin", "053302525"),
        ("vijpra", os.environ.get("UNO_BOSS_PASS", "change_boss_pass"), "Director (UNO Motors)", "boss", "053147193"),
        ("tvsgarage", os.environ.get("UNO_GARAGE_PASS", "change_garage_pass"), "Chef d'Atelier (Garage In-charge)", "garage", "056976651"),
        ("tvsshoppnr", os.environ.get("UNO_HELPER_PASS", "change_helper_pass"), "Salesgirl / Shop Helper (Pointe-Noire)", "helper", "056137903"),
    ]
    for uname, pwd, fname, role, phone in default_users:
        conn.execute(
            """
            INSERT INTO users (username, password_hash, full_name, role, phone, active, created_at)
            VALUES (?, ?, ?, ?, ?, 1, ?)
            ON CONFLICT (username) DO NOTHING
            """,
            (uname, hash_password(pwd), fname, role, phone, now),
        )

    rules = [
        ("bike_3w", "Bikes & 3-Wheelers (TVS / Haojin)", "Motos & 3-Roues (TVS / Haojin)", 1000, 1, 200, 3, 125, 1),
        ("car_4w", "4-Wheeler Cars, Pickups & Vans", "Voitures 4x4, Pick-ups & Vans", 5000, 6, 500, 15, 30, 0),
        ("truck", "Trucks (Light & Heavy)", "Camions (Légers & Poids Lourds)", 10000, 6, 1000, 15, 55, 0),
        ("forklift", "Forklifts & Machinery (Hangcha)", "Chariots Élévateurs (Hangcha)", 1000, 3, 150, 10, 15, 0),
    ]
    for r in rules:
        conn.execute(
            """
            INSERT INTO service_rules
            (category_code, name_en, name_fr, interval_km, interval_months, warn_km, warn_days, default_daily_km, use_daily_estimate)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT (category_code) DO NOTHING
            """,
            r,
        )

    settings = [
        ("evening_call_hour", "18:00"),
        ("next_jc_seq", "2200"),
        ("company_name", "UNO MOTORS SARL"),
        ("city", "Pointe-Noire, Republic of the Congo"),
    ]
    for k, v in settings:
        conn.execute("INSERT INTO app_settings (key, value) VALUES (?, ?) ON CONFLICT (key) DO NOTHING", (k, v))


def compute_vehicle_schedule(conn, vehicle_id: int, ref_date: datetime.date | None = None) -> None:
    ref_date = ref_date or datetime.date.today()
    veh = conn.execute("SELECT * FROM vehicles WHERE id = ?", (vehicle_id,)).fetchone()
    if not veh:
        return

    rule = conn.execute("SELECT * FROM service_rules WHERE category_code = ?", (veh["category"],)).fetchone()
    if not rule:
        rule = conn.execute("SELECT * FROM service_rules WHERE category_code = 'truck'").fetchone()

    visits = conn.execute(
        """
        SELECT service_date, kms, status, total_amount
        FROM visits
        WHERE vehicle_id = ? AND status != 'cancelled'
        ORDER BY service_date ASC, id ASC
        """,
        (vehicle_id,),
    ).fetchall()

    completed = [v for v in visits if v["status"] == "completed"]
    total_visits = len(visits)
    total_spend = sum(int(v["total_amount"] or 0) for v in visits)

    if not completed:
        # Use created_at or existing last_service_date
        last_dt_str = veh["last_service_date"] or veh["created_at"][:10]
        last_km = int(veh["last_km"] or 0)
    else:
        last_v = completed[-1]
        last_dt_str = last_v["service_date"]
        # Find highest valid km up to last visit
        km_pts = [(v["service_date"], int(v["kms"] or 0)) for v in completed if int(v["kms"] or 0) > 0]
        last_km = km_pts[-1][1] if km_pts else 0

    try:
        last_dt = datetime.date.fromisoformat(last_dt_str[:10])
    except Exception:
        last_dt = ref_date
        last_dt_str = last_dt.isoformat()

    # Estimate daily km from historical points if >= 2 visits with valid increasing kms
    avg_daily_km = int(rule["default_daily_km"] or 0)
    km_points = [(v["service_date"], int(v["kms"] or 0)) for v in completed if int(v["kms"] or 0) > 0]
    if len(km_points) >= 2:
        try:
            d0 = datetime.date.fromisoformat(km_points[0][0][:10])
            d1 = datetime.date.fromisoformat(km_points[-1][0][:10])
            days_span = (d1 - d0).days
            km_span = km_points[-1][1] - km_points[0][1]
            if days_span >= 7 and km_span > 0:
                calc_rate = round(km_span / days_span)
                if 5 <= calc_rate <= 600:
                    avg_daily_km = calc_rate
        except Exception:
            pass

    next_due_km = (last_km + int(rule["interval_km"])) if last_km > 0 else 0
    calendar_due_dt = add_months(last_dt, int(rule["interval_months"]))

    # For categories with daily usage estimation enabled (e.g. commercial bikes 100-150 km/day),
    # if projected km threshold date comes before calendar date, take the earlier date.
    projected_due_dt = calendar_due_dt
    if int(rule["use_daily_estimate"]) == 1 and avg_daily_km > 0:
        days_to_km = max(1, round(int(rule["interval_km"]) / avg_daily_km))
        km_due_dt = last_dt + datetime.timedelta(days=days_to_km)
        if km_due_dt < projected_due_dt:
            projected_due_dt = km_due_dt

    next_due_date_str = projected_due_dt.isoformat()
    days_left = (projected_due_dt - ref_date).days

    snooze_until = veh["snooze_until"] or ""
    snoozed = False
    if snooze_until:
        try:
            if datetime.date.fromisoformat(snooze_until[:10]) > ref_date:
                snoozed = True
        except Exception:
            pass

    # Check if currently inside garage
    in_garage = any(v["status"] in ("checked_in", "in_progress") for v in visits)

    if in_garage:
        rem_status = "in_garage"
    elif snoozed:
        rem_status = "snoozed"
    elif days_left < 0:
        rem_status = "overdue"
    elif days_left <= int(rule["warn_days"]):
        rem_status = "due_soon"
    else:
        rem_status = "ok"

    conn.execute(
        """
        UPDATE vehicles
        SET last_service_date = ?, last_km = ?, avg_daily_km = ?,
            next_due_date = ?, next_due_km = ?, reminder_status = ?,
            total_visits = ?, total_spend = ?, updated_at = ?
        WHERE id = ?
        """,
        (
            last_dt_str,
            last_km,
            avg_daily_km,
            next_due_date_str,
            next_due_km,
            rem_status,
            total_visits,
            total_spend,
            datetime.datetime.now().isoformat(timespec="seconds"),
            vehicle_id,
        ),
    )


def generate_call_list_for_date(conn, target_date: str | None = None) -> int:
    """Populate tomorrow's (or target_date's) call list from due/overdue vehicles + unresolved no-answer rollovers."""
    if not target_date:
        target_date = (datetime.date.today() + datetime.timedelta(days=1)).isoformat()

    ref_dt = datetime.date.fromisoformat(target_date)
    now = datetime.datetime.now().isoformat(timespec="seconds")

    # Find vehicles that are overdue or due_soon as of target_date (excluding in_garage, snoozed, cancelled/unknown)
    rows = conn.execute(
        """
        SELECT v.id, v.reg_no, v.customer_name, v.phone, v.driver_name, v.category,
               v.last_service_date, v.last_km, v.next_due_date, v.next_due_km, v.reminder_status, v.snooze_until,
               r.warn_days
        FROM vehicles v
        LEFT JOIN service_rules r ON r.category_code = v.category
        WHERE v.reg_no NOT LIKE 'NO_REG%'
          AND v.customer_name NOT LIKE '%CANCELLED%'
          AND v.reminder_status NOT IN ('in_garage')
        """
    ).fetchall()

    # Track unresolved no-answer calls from recent 4 days so they auto-roll over
    lookback_date = (ref_dt - datetime.timedelta(days=4)).isoformat()
    rollover_ids = {
        row["vehicle_id"]
        for row in conn.execute(
            """
            SELECT DISTINCT vehicle_id FROM call_list
            WHERE call_date < ? AND call_date >= ?
              AND status = 'no_answer'
            """,
            (target_date, lookback_date),
        ).fetchall()
    }

    today_str = datetime.date.today().isoformat()
    confirmed_ids = {
        row["vehicle_id"]
        for row in conn.execute(
            """
            SELECT DISTINCT vehicle_id FROM call_list
            WHERE status = 'confirmed' AND appointment_date >= ?
            """,
            (today_str,),
        ).fetchall()
    }
    existing_ids = {
        row["vehicle_id"]
        for row in conn.execute(
            "SELECT vehicle_id FROM call_list WHERE call_date = ?",
            (target_date,),
        ).fetchall()
    }

    to_insert: list[tuple] = []
    for v in rows:
        if v["id"] in existing_ids or v["id"] in confirmed_ids:
            continue

        if v["snooze_until"]:
            try:
                if datetime.date.fromisoformat(v["snooze_until"][:10]) >= ref_dt:
                    continue
            except Exception:
                pass

        try:
            due_dt = datetime.date.fromisoformat(v["next_due_date"][:10])
        except Exception:
            continue

        warn_days = int(v["warn_days"] or 15)
        days_delta = (due_dt - ref_dt).days

        reason_code = None
        reason_detail = ""
        prio = 3

        if v["id"] in rollover_ids:
            reason_code = "rollover_no_answer"
            reason_detail = f"Follow-up (No Answer) | Due {v['next_due_date']}"
            prio = 1
        elif days_delta < 0:
            overdue_days = abs(days_delta)
            # Only prioritize active fleet (within 2 years) ahead of dormant 2023-2024 vehicles
            if overdue_days <= 180:
                prio = 1
                reason_code = "overdue_active"
                reason_detail = f"Overdue by {overdue_days}d (Due {v['next_due_date']})"
            else:
                prio = 3
                reason_code = "overdue_dormant"
                reason_detail = f"Dormant {overdue_days}d (Last: {v['last_service_date']})"
        elif days_delta <= warn_days:
            prio = 2
            reason_code = "due_soon"
            reason_detail = f"Due in {days_delta}d ({v['next_due_date']})"
        else:
            continue

        to_insert.append((target_date, v["id"], prio, reason_code, reason_detail, now))

    if to_insert:
        conn.executemany(
            """
            INSERT INTO call_list
            (call_date, vehicle_id, priority_rank, reason_code, reason_detail, status, created_at)
            VALUES (?, ?, ?, ?, ?, 'pending', ?)
            ON CONFLICT (call_date, vehicle_id) DO NOTHING
            """,
            to_insert,
        )

    return len(to_insert)


def import_master_excel(conn, xlsx_path: str) -> tuple[int, int]:
    if not os.path.exists(xlsx_path):
        print(f"Master Excel not found at {xlsx_path}, skipping historical import.")
        return (0, 0)

    ns = {"ns": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with zipfile.ZipFile(xlsx_path, "r") as z:
        sst: list[str] = []
        if "xl/sharedStrings.xml" in z.namelist():
            stree = ET.fromstring(z.read("xl/sharedStrings.xml"))
            for si in stree.findall("ns:si", ns):
                sst.append("".join(t.text for t in si.findall(".//ns:t", ns) if t.text))

        s1 = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))

        # Aggregate rows into visits keyed by (reg_no, service_date, jc_no, customer)
        visits_map: dict[tuple[str, str, str, str], dict] = {}

        for r in s1.findall(".//ns:row", ns):
            r_num = int(r.attrib.get("r", 0))
            if r_num <= 8:
                continue
            row: dict[str, str] = {}
            for c in r.findall("ns:c", ns):
                ref = c.attrib.get("r", "")
                m = re.match(r"([A-Z]+)", ref)
                if not m:
                    continue
                col = m.group(1)
                v = c.find("ns:v", ns)
                if v is None or v.text is None:
                    continue
                val = sst[int(v.text)] if c.attrib.get("t") == "s" else v.text
                row[col] = val.strip()

            reg_no = row.get("B", "").strip() or "NO_REG (UNKNOWN)"
            customer = row.get("C", "").strip() or "UNKNOWN CUSTOMER"
            service_date = parse_excel_serial(row.get("D", "")) or "2024-01-01"
            jc_no = row.get("E", "").strip() or f"AUTO-{r_num}"

            vkey = (reg_no, service_date, jc_no, customer)
            if vkey not in visits_map:
                g_in_d = row.get("Q", "")
                g_in_t = normalize_time(row.get("R", ""))
                g_out_d = row.get("S", "")
                g_out_t = normalize_time(row.get("T", ""))
                gate_in = f"{g_in_d} {g_in_t}".strip() or service_date
                gate_out = f"{g_out_d} {g_out_t}".strip() or service_date

                visits_map[vkey] = {
                    "reg_no": reg_no,
                    "customer": customer,
                    "service_date": service_date,
                    "jc_no": jc_no,
                    "model": row.get("F", "").strip() or "PHOENIX",
                    "chassis_no": row.get("G", "").strip(),
                    "kms": parse_clean_int(row.get("H", "")),
                    "customer_voice": row.get("I", "").strip(),
                    "action_taken": row.get("J", "").strip(),
                    "gate_in": gate_in,
                    "gate_out": gate_out,
                    "technician": row.get("V", "").strip(),
                    "driver_name": row.get("W", "").strip(),
                    "driver_contact": row.get("X", "").strip(),
                    "payment_status": row.get("P", "").strip(),
                    "source_sheet": f"{row.get('AA', '')} {row.get('AB', '')}".strip(),
                    "parts_price": 0,
                    "oil_price": 0,
                    "fitting_charges": 0,
                    "descriptions": [],
                }

            rec = visits_map[vkey]
            part_no = row.get("K", "")
            desc = row.get("L", "")
            try:
                amt = int(round(float(row.get("O", "0") or 0)))
            except Exception:
                amt = 0
            bucket = classify_line_item(part_no, desc)
            if bucket == "fitting":
                rec["fitting_charges"] += amt
            elif bucket == "oil":
                rec["oil_price"] += amt
            else:
                rec["parts_price"] += amt

            if desc and desc not in ("Workshop Service / Maintenance Job", "General Inspection / Maintenance"):
                if len(rec["descriptions"]) < 6 and desc not in rec["descriptions"]:
                    rec["descriptions"].append(desc)

            # Enrich missing optional fields from sibling lines if empty
            if not rec["payment_status"] and row.get("P"):
                rec["payment_status"] = row["P"].strip()

        # Group visits into vehicles by reg_no (keep distinct reg_no; if NO_REG, key by reg+customer+chassis)
        veh_cache: dict[tuple[str, str], int] = {}
        now = datetime.datetime.now().isoformat(timespec="seconds")
        veh_count = 0
        visit_count = 0

        sorted_visits = sorted(visits_map.values(), key=lambda x: (x["reg_no"], x["service_date"], x["jc_no"]))

        for vis in sorted_visits:
            reg, _ = normalize_congo_plate(vis["reg_no"], strict=False)
            if not reg:
                reg = vis["reg_no"]
            clean_phone, _ = normalize_congo_phone(vis["driver_contact"], strict=False)
            cust = vis["customer"]
            if reg.startswith("NO_REG"):
                v_lookup_key = (reg, f"{cust}|{vis['chassis_no']}")
            else:
                v_lookup_key = (reg, "")

            if v_lookup_key not in veh_cache:
                cat = classify_vehicle_category(vis["model"])
                veh_id_new = insert_returning_id(
                    conn,
                    """
                    INSERT INTO vehicles
                    (reg_no, customer_name, phone, driver_name, category, model, chassis_no,
                     last_service_date, last_km, created_by, approved_by, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'excel_import', 'admin', ?, ?)
                    """,
                    (
                        reg,
                        cust,
                        clean_phone,
                        vis["driver_name"],
                        cat,
                        vis["model"],
                        vis["chassis_no"],
                        vis["service_date"],
                        vis["kms"],
                        now,
                        now,
                    ),
                )
                veh_cache[v_lookup_key] = veh_id_new
                veh_count += 1
            else:
                vid = veh_cache[v_lookup_key]
                # Update phone / driver / chassis if previously blank
                if clean_phone or vis["driver_name"] or vis["chassis_no"]:
                    conn.execute(
                        """
                        UPDATE vehicles
                        SET phone = CASE WHEN phone = '' THEN ? ELSE phone END,
                            driver_name = CASE WHEN driver_name = '' THEN ? ELSE driver_name END,
                            chassis_no = CASE WHEN chassis_no IN ('', 'N/A', 'NA') THEN ? ELSE chassis_no END
                        WHERE id = ?
                        """,
                        (clean_phone, vis["driver_name"], vis["chassis_no"], vid),
                    )

            vid = veh_cache[v_lookup_key]
            total_amt = vis["parts_price"] + vis["oil_price"] + vis["fitting_charges"]
            action_str = vis["action_taken"]
            if vis["descriptions"]:
                joined = "; ".join(vis["descriptions"])
                action_str = f"{action_str} | {joined}".strip(" |") if action_str else joined

            status = "cancelled" if "CANCEL" in cust.upper() else "completed"
            stype = "major" if vis["parts_price"] > 100000 or "CLUTCH" in action_str.upper() or "BRAKE" in action_str.upper() else "routine"

            conn.execute(
                """
                INSERT INTO visits
                (jc_no, vehicle_id, service_date, gate_in_at, gate_out_at, status, kms, service_type,
                 customer_voice, observations, action_taken, technician, parts_price, oil_price, fitting_charges,
                 total_amount, payment_status, driver_name, driver_contact, source_sheet, created_by, completed_by, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, '', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'excel_import', 'excel_import', ?, ?)
                """,
                (
                    vis["jc_no"],
                    vid,
                    vis["service_date"],
                    vis["gate_in"],
                    vis["gate_out"],
                    status,
                    vis["kms"],
                    stype,
                    vis["customer_voice"],
                    action_str,
                    vis["technician"],
                    vis["parts_price"],
                    vis["oil_price"],
                    vis["fitting_charges"],
                    total_amt,
                    vis["payment_status"],
                    vis["driver_name"],
                    vis["driver_contact"],
                    vis["source_sheet"],
                    now,
                    now,
                ),
            )
            visit_count += 1

        # Recompute schedule for every imported vehicle
        for vid in veh_cache.values():
            compute_vehicle_schedule(conn, vid)

        return (veh_count, visit_count)


def migrate_schema(conn) -> None:
    vr_cols = get_table_columns(conn, "vehicle_requests")
    if "request_type" not in vr_cols:
        conn.execute("ALTER TABLE vehicle_requests ADD COLUMN request_type TEXT NOT NULL DEFAULT 'add_vehicle'")
    if "target_vehicle_id" not in vr_cols:
        conn.execute("ALTER TABLE vehicle_requests ADD COLUMN target_vehicle_id INTEGER REFERENCES vehicles(id) ON DELETE CASCADE")
    if "old_phone" not in vr_cols:
        conn.execute("ALTER TABLE vehicle_requests ADD COLUMN old_phone TEXT DEFAULT ''")


def fix_existing_phones_and_plates(conn) -> None:
    rows = conn.execute("SELECT id, reg_no, phone FROM vehicles").fetchall()
    for r in rows:
        new_phone, _ = normalize_congo_phone(r["phone"], strict=False)
        new_plate, _ = normalize_congo_plate(r["reg_no"], strict=False)
        if not new_plate:
            new_plate = r["reg_no"]
        if new_phone != (r["phone"] or "") or new_plate != r["reg_no"]:
            conn.execute("UPDATE vehicles SET phone = ?, reg_no = ? WHERE id = ?", (new_phone, new_plate, r["id"]))


def init_db(force_reseed: bool = False) -> None:
    if not IS_POSTGRES and force_reseed and os.path.exists(DB_PATH):
        os.remove(DB_PATH)

    is_fresh = False if IS_POSTGRES else (not os.path.exists(DB_PATH))
    conn = get_conn(direct=True)
    try:
        create_schema(conn)
        migrate_schema(conn)
        seed_defaults(conn)

        existing_vehicles = conn.execute("SELECT COUNT(*) FROM vehicles").fetchone()[0]
        if (is_fresh or existing_vehicles == 0) and os.path.exists(MASTER_XLSX):
            print(f"Importing master Excel data from {MASTER_XLSX}...")
            v_cnt, vis_cnt = import_master_excel(conn, MASTER_XLSX)
            print(f"Imported {v_cnt} vehicles and {vis_cnt} service visits.")
            tomorrow = (datetime.date.today() + datetime.timedelta(days=1)).isoformat()
            c_cnt = generate_call_list_for_date(conn, tomorrow)
            print(f"Generated {c_cnt} items for tomorrow's evening call list ({tomorrow}).")
        elif existing_vehicles > 0:
            fix_existing_phones_and_plates(conn)

        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    import sys
    force = "--reseed" in sys.argv
    init_db(force_reseed=force)
    print(f"Database ready ({'PostgreSQL / Neon' if IS_POSTGRES else DB_PATH})")
