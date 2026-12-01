#!/usr/bin/env python3
"""CSV and Excel (.xlsx/.xlsm) data importer for UNO Motors."""

import csv
import datetime
import io
import os
import re
import xml.etree.ElementTree as ET
import zipfile

from db import insert_returning_id
from seed_db import (
    classify_vehicle_category,
    compute_vehicle_schedule,
    generate_call_list_for_date,
    normalize_congo_phone,
    normalize_congo_plate,
    parse_clean_int,
    parse_excel_serial,
)

HEADER_ALIASES = {
    "reg_no": {
        "reg no", "reg_no", "regno", "plate", "plate no", "plate number", "metriqulation",
        "plate no / metriqulation", "immatriculation", "vehicle reg number", "vehicle reg no",
    },
    "customer_name": {
        "customer", "customer name", "customer_name", "client", "nom", "name", "name/nom",
        "name / nom", "company", "societe", "société",
    },
    "phone": {
        "phone", "telephone", "téléphone", "client phone", "client phone / téléphone du client",
        "driver contact", "contact", "mobile", "tel", "phone number",
    },
    "driver_name": {
        "driver", "driver name", "driver_name", "chauffeur",
    },
    "category": {
        "category", "catégorie", "categorie", "vehicle type", "type",
    },
    "model": {
        "model", "modèle", "modele", "model / modèle", "vehicle model",
    },
    "chassis_no": {
        "chassis", "chassis no", "chassis no.", "chassis number", "vin",
        "chassis no. / n ° de châssis.", "n° de châssis", "n° châssis",
    },
    "colour": {
        "colour", "color", "couleur", "colour / couleur",
    },
    "kms": {
        "km", "kms", "mileage", "mileage (km)", "kilometer", "kilométrage", "kilometrage",
        "kms covered", "last km", "current km", "odometer", "kilometer / kilometer",
    },
    "service_date": {
        "date", "service date", "service_date", "last service date", "last service",
    },
    "jc_no": {
        "jc", "jc no", "jc #", "jc / voucher", "job card", "job card number",
        "job card number / numéro de carte de travail", "n° fiche",
    },
    "service_type": {
        "service type", "service_type", "type d'entretien",
    },
    "customer_voice": {
        "complaint", "voice", "customer voice", "customer voice / complaint",
        "service required", "service required / service requis", "plainte",
    },
    "action_taken": {
        "action", "action taken", "action taken / repairs", "repairs", "work done",
        "observations", "observations / remarques",
    },
    "technician": {
        "technician", "mechanic", "technician name", "technician name / nom du technicien", "mécanicien",
    },
    "parts_price": {
        "parts", "parts price", "parts price (fcfa)", "prix pièces", "prix pieces",
    },
    "oil_price": {
        "oil", "oil price", "oil price (fcfa)", "prix huile",
    },
    "fitting_charges": {
        "fitting", "fitting charges", "fitting charges (fcfa)", "labour", "labor",
        "main-d'œuvre", "main d'oeuvre",
    },
    "total_amount": {
        "total", "total (fcfa)", "amount", "amount (fcfa)", "total spend (fcfa)", "montant",
    },
    "notes": {
        "notes", "remarks", "remarques",
    },
}

CATEGORY_ALIASES = {
    "bike": "bike_3w",
    "bike_3w": "bike_3w",
    "3w": "bike_3w",
    "2w": "bike_3w",
    "moto": "bike_3w",
    "tricycle": "bike_3w",
    "tvs": "bike_3w",
    "haojin": "bike_3w",
    "car": "car_4w",
    "car_4w": "car_4w",
    "4w": "car_4w",
    "pickup": "car_4w",
    "van": "car_4w",
    "suv": "car_4w",
    "truck": "truck",
    "camion": "truck",
    "forklift": "forklift",
    "hangcha": "forklift",
    "chariot": "forklift",
}


def canonicalize_header(h: str) -> str:
    clean = re.sub(r"\s+", " ", (h or "").strip().lower())
    for canon, aliases in HEADER_ALIASES.items():
        if clean == canon or clean in aliases:
            return canon
    return clean


def normalize_category(cat_val: str, model_val: str) -> str:
    c = (cat_val or "").strip().lower()
    if c in CATEGORY_ALIASES:
        return CATEGORY_ALIASES[c]
    for k, v in CATEGORY_ALIASES.items():
        if k in c:
            return v
    return classify_vehicle_category(model_val)


def normalize_date_str(val: str) -> str:
    s = (val or "").strip()
    if not s or s in {"-", "NA", "N/A"}:
        return ""
    # Pure Excel serial?
    if re.fullmatch(r"\d{5}(\.\d+)?", s):
        iso = parse_excel_serial(s)
        if iso:
            return iso
    # ISO YYYY-MM-DD
    m_iso = re.match(r"^(\d{4})[-/](\d{1,2})[-/](\d{1,2})", s)
    if m_iso:
        try:
            return datetime.date(int(m_iso.group(1)), int(m_iso.group(2)), int(m_iso.group(3))).isoformat()
        except ValueError:
            pass
    # DD/MM/YYYY or DD-MM-YYYY
    m_dmy = re.match(r"^(\d{1,2})[-/.](\d{1,2})[-/.](\d{2,4})", s)
    if m_dmy:
        d, m, y = int(m_dmy.group(1)), int(m_dmy.group(2)), int(m_dmy.group(3))
        if y < 100:
            y += 2000
        try:
            return datetime.date(y, m, d).isoformat()
        except ValueError:
            pass
    return ""


def parse_csv_bytes(raw_bytes: bytes) -> tuple[list[str], list[dict[str, str]]]:
    text = None
    for enc in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            text = raw_bytes.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        raise ValueError("Unable to decode CSV file encoding.")

    sample = text[:4096]
    delimiter = ","
    for cand in (",", ";", "\t"):
        if cand in sample:
            # pick most frequent in first line
            first_line = sample.splitlines()[0] if sample.splitlines() else sample
            if first_line.count(cand) > first_line.count(delimiter):
                delimiter = cand

    reader = csv.reader(io.StringIO(text), delimiter=delimiter)
    rows_raw = [r for r in reader if any(cell.strip() for cell in r)]
    if not rows_raw:
        raise ValueError("CSV file is empty.")

    raw_headers = rows_raw[0]
    canon_headers = [canonicalize_header(h) for h in raw_headers]
    out_rows = []
    for r in rows_raw[1:]:
        d = {}
        for idx, h in enumerate(canon_headers):
            if idx < len(r):
                d[h] = r[idx].strip()
        if any(v for v in d.values()):
            out_rows.append(d)
    return canon_headers, out_rows


def col_to_idx(col_str: str) -> int:
    idx = 0
    for ch in col_str:
        idx = idx * 26 + (ord(ch) - ord("A") + 1)
    return idx - 1


def parse_xlsx_bytes(raw_bytes: bytes) -> tuple[list[str], list[dict[str, str]]]:
    ns = {"ns": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with zipfile.ZipFile(io.BytesIO(raw_bytes), "r") as z:
        sst: list[str] = []
        if "xl/sharedStrings.xml" in z.namelist():
            stree = ET.fromstring(z.read("xl/sharedStrings.xml"))
            for si in stree.findall("ns:si", ns):
                sst.append("".join(t.text for t in si.findall(".//ns:t", ns) if t.text))

        sheet_files = sorted(n for n in z.namelist() if re.fullmatch(r"xl/worksheets/sheet\d+\.xml", n))
        if not sheet_files:
            raise ValueError("No worksheet found inside Excel file.")

        st = ET.fromstring(z.read(sheet_files[0]))
        parsed_rows: list[list[str]] = []
        for r in st.findall(".//ns:row", ns):
            row_vals: dict[int, str] = {}
            max_c = -1
            for c in r.findall("ns:c", ns):
                ref = c.attrib.get("r", "")
                m = re.match(r"([A-Z]+)", ref)
                if not m:
                    continue
                ci = col_to_idx(m.group(1))
                max_c = max(max_c, ci)
                t = c.attrib.get("t")
                v = c.find("ns:v", ns)
                is_el = c.find("ns:is", ns)
                val = ""
                if v is not None and v.text is not None:
                    val = sst[int(v.text)] if t == "s" else v.text
                elif is_el is not None:
                    val = "".join(x.text for x in is_el.findall(".//ns:t", ns) if x.text)
                row_vals[ci] = val.strip()
            if max_c >= 0:
                arr = [row_vals.get(i, "") for i in range(max_c + 1)]
                if any(arr):
                    parsed_rows.append(arr)

    if not parsed_rows:
        raise ValueError("Excel worksheet has no rows.")

    # Find header row (first row containing at least 2 recognized aliases or >= 3 non-empty cells)
    header_idx = 0
    for i, r in enumerate(parsed_rows[:20]):
        non_empty = sum(1 for cell in r if cell)
        recognized = sum(1 for cell in r if canonicalize_header(cell) in HEADER_ALIASES)
        if recognized >= 2 or (non_empty >= 3 and i == 0):
            header_idx = i
            break

    raw_headers = parsed_rows[header_idx]
    canon_headers = [canonicalize_header(h) for h in raw_headers]
    out_rows = []
    for r in parsed_rows[header_idx + 1 :]:
        d = {}
        for idx, h in enumerate(canon_headers):
            if idx < len(r):
                d[h] = r[idx].strip()
        if any(v for v in d.values()):
            out_rows.append(d)
    return canon_headers, out_rows


def parse_uploaded_table(filename: str, raw_bytes: bytes) -> tuple[list[str], list[dict[str, str]]]:
    ext = os.path.splitext(filename or "")[1].lower()
    if ext in (".xlsx", ".xlsm"):
        return parse_xlsx_bytes(raw_bytes)
    return parse_csv_bytes(raw_bytes)


def run_import(
    conn,
    user: dict,
    mode: str,
    filename: str,
    raw_bytes: bytes,
    update_existing: bool = True,
    dry_run: bool = False,
) -> dict:
    if mode not in ("vehicles", "visits"):
        raise ValueError("Import mode must be 'vehicles' or 'visits'.")

    headers, rows = parse_uploaded_table(filename, raw_bytes)
    if not rows:
        raise ValueError("No data rows found in file.")

    now = datetime.datetime.now().isoformat(timespec="seconds")
    today_str = datetime.date.today().isoformat()

    stats = {
        "total_rows": len(rows),
        "inserted_vehicles": 0,
        "updated_vehicles": 0,
        "inserted_visits": 0,
        "skipped_duplicates": 0,
        "skipped_invalid": 0,
        "errors": [],
        "detected_columns": [h for h in headers if h],
        "dry_run": dry_run,
    }
    affected_vehicle_ids: set[int] = set()

    if dry_run:
        conn.execute("SAVEPOINT import_dry_run")

    try:
        for idx, row in enumerate(rows, start=2):
            raw_reg = (row.get("reg_no") or "").strip().upper()
            if not raw_reg or raw_reg in ("NA", "N/A", "-"):
                stats["skipped_invalid"] += 1
                if len(stats["errors"]) < 10:
                    stats["errors"].append(f"Row {idx}: Missing registration number.")
                continue

            reg_no, plate_ok = normalize_congo_plate(raw_reg, strict=False)
            if not plate_ok and len(stats["errors"]) < 10:
                stats["errors"].append(f"Row {idx}: Non-standard plate '{reg_no}' (expected 3 digits + 2 letters + 1 digit/letter, e.g. 311 AP 5).")

            customer_name = (row.get("customer_name") or "").strip()
            raw_phone = (row.get("phone") or "").strip()
            phone, phone_ok = normalize_congo_phone(raw_phone, strict=False)
            if raw_phone and not phone_ok and len(stats["errors"]) < 10:
                stats["errors"].append(f"Row {idx}: Phone '{raw_phone}' does not match Congo 9-digit 04/05/06 format.")
            driver_name = (row.get("driver_name") or "").strip()
            model = (row.get("model") or "").strip().upper()
            chassis_no = (row.get("chassis_no") or "").strip().upper()
            colour = (row.get("colour") or "").strip()
            category = normalize_category(row.get("category", ""), model)
            kms = parse_clean_int(row.get("kms", ""))
            svc_date = normalize_date_str(row.get("service_date", "")) or today_str
            notes = (row.get("notes") or "").strip()

            existing_v = conn.execute(
                "SELECT * FROM vehicles WHERE UPPER(reg_no) = ?", (reg_no,)
            ).fetchone()

            if existing_v is None:
                vid = insert_returning_id(
                    conn,
                    """
                    INSERT INTO vehicles
                    (reg_no, customer_name, phone, driver_name, category, model, chassis_no, colour,
                     last_service_date, last_km, notes, created_by, approved_by, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        reg_no,
                        customer_name or "UNKNOWN CUSTOMER",
                        phone,
                        driver_name,
                        category,
                        model or "PHOENIX",
                        chassis_no,
                        colour,
                        svc_date,
                        kms,
                        notes,
                        user["username"],
                        user["username"],
                        now,
                        now,
                    ),
                )
                stats["inserted_vehicles"] += 1
                affected_vehicle_ids.add(vid)
            else:
                vid = existing_v["id"]
                if update_existing:
                    upd_fields = {}
                    if customer_name and (not existing_v["customer_name"] or existing_v["customer_name"] == "UNKNOWN CUSTOMER"):
                        upd_fields["customer_name"] = customer_name
                    if phone:
                        upd_fields["phone"] = phone
                    if driver_name:
                        upd_fields["driver_name"] = driver_name
                    if model and not existing_v["model"]:
                        upd_fields["model"] = model
                    if chassis_no and existing_v["chassis_no"] in ("", "N/A", "NA"):
                        upd_fields["chassis_no"] = chassis_no
                    if colour:
                        upd_fields["colour"] = colour
                    if row.get("category"):
                        upd_fields["category"] = category
                    if mode == "vehicles" and kms > 0 and kms > existing_v["last_km"]:
                        upd_fields["last_km"] = kms
                    if mode == "vehicles" and row.get("service_date") and svc_date > (existing_v["last_service_date"] or ""):
                        upd_fields["last_service_date"] = svc_date
                    if upd_fields:
                        set_sql = ", ".join(f"{k} = ?" for k in upd_fields.keys())
                        conn.execute(f"UPDATE vehicles SET {set_sql} WHERE id = ?", list(upd_fields.values()) + [vid])
                        stats["updated_vehicles"] += 1
                        affected_vehicle_ids.add(vid)

            if mode == "visits":
                jc_no = (row.get("jc_no") or "").strip() or f"IMP-{svc_date.replace('-', '')}-{idx}"
                dup_vis = conn.execute(
                    "SELECT id FROM visits WHERE vehicle_id = ? AND service_date = ? AND jc_no = ?",
                    (vid, svc_date, jc_no),
                ).fetchone()
                if dup_vis:
                    stats["skipped_duplicates"] += 1
                    continue

                parts_p = parse_clean_int(row.get("parts_price", ""))
                oil_p = parse_clean_int(row.get("oil_price", ""))
                fit_p = parse_clean_int(row.get("fitting_charges", ""))
                tot_p = parse_clean_int(row.get("total_amount", ""))
                if parts_p == 0 and oil_p == 0 and fit_p == 0 and tot_p > 0:
                    parts_p = tot_p
                total_amt = parts_p + oil_p + fit_p

                conn.execute(
                    """
                    INSERT INTO visits
                    (jc_no, vehicle_id, service_date, gate_in_at, gate_out_at, status, kms, service_type,
                     customer_voice, observations, action_taken, technician, parts_price, oil_price,
                     fitting_charges, total_amount, driver_name, driver_contact, source_sheet, created_by, completed_by, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, 'completed', ?, ?, ?, '', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        jc_no,
                        vid,
                        svc_date,
                        svc_date,
                        svc_date,
                        kms,
                        (row.get("service_type") or "routine").lower(),
                        (row.get("customer_voice") or "").strip(),
                        (row.get("action_taken") or "").strip(),
                        (row.get("technician") or "").strip(),
                        parts_p,
                        oil_p,
                        fit_p,
                        total_amt,
                        driver_name,
                        phone,
                        f"IMPORT:{filename}",
                        user["username"],
                        user["username"],
                        now,
                        now,
                    ),
                )
                stats["inserted_visits"] += 1
                affected_vehicle_ids.add(vid)

        for vid in affected_vehicle_ids:
            compute_vehicle_schedule(conn, vid)

        tomorrow = (datetime.date.today() + datetime.timedelta(days=1)).isoformat()
        stats["call_list_added"] = generate_call_list_for_date(conn, tomorrow)

        if dry_run:
            conn.execute("ROLLBACK TO import_dry_run")
            conn.execute("RELEASE import_dry_run")
    except Exception:
        if dry_run:
            conn.execute("ROLLBACK TO import_dry_run")
            conn.execute("RELEASE import_dry_run")
        raise

    return stats
