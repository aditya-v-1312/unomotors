#!/usr/bin/env python3
"""UNO Motors Workshop & Service Reminder Web App Server (Pure Python 3 Standard Library)."""

import base64
import csv
import datetime
import functools
import http.cookies
import http.server
import io
import json
import mimetypes
import os
import secrets
import threading
import time
import urllib.parse
from typing import Any

from db import BASE_DIR, DB_PATH, IS_POSTGRES, get_conn, insert_returning_id
from importer import run_import
from seed_db import (
    compute_vehicle_schedule,
    generate_call_list_for_date,
    hash_password,
    init_db,
    normalize_congo_phone,
    normalize_congo_plate,
    verify_password,
)

STATIC_DIR = os.path.join(BASE_DIR, "static")
PORT = int(os.environ.get("PORT", "8080"))
HOST = os.environ.get("HOST", "0.0.0.0")


def log_audit(conn: Any, user: dict, action: str, target_type: str = "", target_id: str = "", details: str = "") -> None:
    conn.execute(
        """
        INSERT INTO audit_logs (username, role, action, target_type, target_id, details, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            user.get("username", "system"),
            user.get("role", "system"),
            action,
            target_type,
            str(target_id),
            details,
            datetime.datetime.now().isoformat(timespec="seconds"),
        ),
    )


def row_to_dict(row: Any) -> dict | None:
    if row is None:
        return None
    return {k: row[k] for k in row.keys()}


class UnoRequestHandler(http.server.BaseHTTPRequestHandler):
    server_version = "UnoMotorsServer/1.0"

    def log_message(self, format: str, *args) -> None:
        # Compact console logging
        ts = datetime.datetime.now().strftime("%H:%M:%S")
        print(f"[{ts}] {self.address_string()} - {format % args}")

    def send_json(self, data: dict | list, status: int = 200, extra_headers: dict | None = None) -> None:
        payload = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(payload)

    def send_error_json(self, message: str, status: int = 400) -> None:
        self.send_json({"error": message}, status=status)

    def read_json_body(self) -> dict:
        length = int(self.headers.get("Content-Length", "0") or "0")
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        try:
            return json.loads(raw.decode("utf-8"))
        except Exception:
            return {}

    def get_current_user(self, conn: Any) -> dict | None:
        token = None
        if "Cookie" in self.headers:
            c = http.cookies.SimpleCookie()
            c.load(self.headers["Cookie"])
            if "uno_session" in c:
                token = c["uno_session"].value
        if not token and "Authorization" in self.headers:
            auth = self.headers["Authorization"]
            if auth.startswith("Bearer "):
                token = auth[7:].strip()
        if not token:
            return None

        now = datetime.datetime.now().isoformat(timespec="seconds")
        row = conn.execute(
            """
            SELECT u.id, u.username, u.full_name, u.role, u.phone, u.active
            FROM sessions s
            JOIN users u ON u.id = s.user_id
            WHERE s.token = ? AND s.expires_at > ? AND u.active = 1
            """,
            (token, now),
        ).fetchone()
        return row_to_dict(row)

    def require_auth(self, conn: Any, roles: list[str] | None = None) -> dict | None:
        user = self.get_current_user(conn)
        if not user:
            self.send_error_json("Authentication required", 401)
            return None
        if roles and user["role"] not in roles:
            self.send_error_json("Permission denied for your role", 403)
            return None
        return user

    def serve_static(self, rel_path: str) -> None:
        if rel_path in ("", "/"):
            rel_path = "index.html"
        rel_path = rel_path.lstrip("/")
        safe_path = os.path.normpath(os.path.join(STATIC_DIR, rel_path))
        if not safe_path.startswith(STATIC_DIR) or not os.path.isfile(safe_path):
            self.send_error(404, "Not found")
            return

        ctype, _ = mimetypes.guess_type(safe_path)
        if not ctype:
            ctype = "application/octet-stream"
        with open(safe_path, "rb") as f:
            data = f.read()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    # =========================================================================
    # HTTP GET ROUTER
    # =========================================================================
    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        qs = urllib.parse.parse_qs(parsed.query)

        if not path.startswith("/api/"):
            self.serve_static(path)
            return

        conn = get_conn()
        try:
            if path == "/api/health":
                self.send_json({
                    "ok": True,
                    "db": "postgres" if IS_POSTGRES else "sqlite",
                    "time": datetime.datetime.now().isoformat(),
                })
                return

            if path == "/api/me":
                user = self.get_current_user(conn)
                rules = [row_to_dict(r) for r in conn.execute("SELECT * FROM service_rules").fetchall()]
                settings = {r["key"]: r["value"] for r in conn.execute("SELECT * FROM app_settings").fetchall()}
                self.send_json({"user": user, "rules": rules, "settings": settings})
                return

            if path == "/api/stats":
                user = self.require_auth(conn)
                if not user:
                    return
                self.handle_stats(conn, user)
                return

            if path == "/api/vehicles":
                user = self.require_auth(conn)
                if not user:
                    return
                self.handle_list_vehicles(conn, user, qs)
                return

            if path.startswith("/api/vehicles/"):
                user = self.require_auth(conn)
                if not user:
                    return
                vid = path.split("/")[-1]
                if not vid.isdigit():
                    self.send_error_json("Invalid vehicle id", 400)
                    return
                self.handle_get_vehicle(conn, user, int(vid))
                return

            if path == "/api/vehicle-requests":
                user = self.require_auth(conn, ["admin", "helper", "garage"])
                if not user:
                    return
                status_filter = qs.get("status", [""])[0]
                sql = "SELECT * FROM vehicle_requests"
                params = []
                conds = []
                if user["role"] == "helper":
                    conds.append("requested_by = ?")
                    params.append(user["username"])
                if status_filter:
                    conds.append("status = ?")
                    params.append(status_filter)
                if conds:
                    sql += " WHERE " + " AND ".join(conds)
                sql += " ORDER BY CASE WHEN status='pending' THEN 0 ELSE 1 END, id DESC"
                rows = [row_to_dict(r) for r in conn.execute(sql, params).fetchall()]
                self.send_json({"requests": rows})
                return

            if path == "/api/visits":
                user = self.require_auth(conn, ["admin", "boss", "garage"])
                if not user:
                    return
                self.handle_list_visits(conn, qs)
                return

            if path.startswith("/api/visits/") and path.endswith("/jobcard"):
                user = self.require_auth(conn, ["admin", "garage"])
                if not user:
                    return
                vid = path.split("/")[-2]
                if not vid.isdigit():
                    self.send_error_json("Invalid visit id", 400)
                    return
                self.handle_get_jobcard(conn, int(vid))
                return

            if path == "/api/call-list":
                user = self.require_auth(conn)
                if not user:
                    return
                self.handle_list_call_list(conn, qs)
                return

            if path == "/api/rules":
                user = self.require_auth(conn)
                if not user:
                    return
                rules = [row_to_dict(r) for r in conn.execute("SELECT * FROM service_rules").fetchall()]
                self.send_json({"rules": rules})
                return

            if path == "/api/users":
                user = self.require_auth(conn, ["admin"])
                if not user:
                    return
                rows = [
                    row_to_dict(r)
                    for r in conn.execute(
                        "SELECT id, username, full_name, role, phone, active, created_at FROM users ORDER BY id ASC"
                    ).fetchall()
                ]
                self.send_json({"users": rows})
                return

            if path == "/api/audit-logs":
                user = self.require_auth(conn, ["admin", "boss"])
                if not user:
                    return
                rows = [
                    row_to_dict(r)
                    for r in conn.execute("SELECT * FROM audit_logs ORDER BY id DESC LIMIT 150").fetchall()
                ]
                self.send_json({"logs": rows})
                return

            if path == "/api/export/csv":
                user = self.require_auth(conn, ["admin", "boss", "garage"])
                if not user:
                    return
                self.handle_export_csv(conn, qs)
                return

            if path == "/api/import/template":
                user = self.require_auth(conn, ["admin"])
                if not user:
                    return
                self.handle_import_template(qs)
                return

            self.send_error_json("Not found", 404)
        finally:
            conn.close()

    # =========================================================================
    # HTTP POST / PUT ROUTER
    # =========================================================================
    def do_POST(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        body = self.read_json_body()
        conn = get_conn()
        try:
            if path == "/api/login":
                username = (body.get("username") or "").strip().lower()
                password = body.get("password") or ""
                row = conn.execute("SELECT * FROM users WHERE LOWER(username) = ? AND active = 1", (username,)).fetchone()
                if not row or not verify_password(password, row["password_hash"]):
                    self.send_error_json("Invalid username or password", 401)
                    return
                token = secrets.token_urlsafe(32)
                now = datetime.datetime.now()
                exp = (now + datetime.timedelta(days=14)).isoformat(timespec="seconds")
                conn.execute(
                    "INSERT INTO sessions (token, user_id, expires_at, created_at) VALUES (?, ?, ?, ?)",
                    (token, row["id"], exp, now.isoformat(timespec="seconds")),
                )
                user_dict = {
                    "id": row["id"],
                    "username": row["username"],
                    "full_name": row["full_name"],
                    "role": row["role"],
                    "phone": row["phone"],
                }
                log_audit(conn, user_dict, "LOGIN", "user", row["id"], "User logged in")
                conn.commit()
                is_https = (self.headers.get("X-Forwarded-Proto", "") or "").lower() == "https"
                secure_flag = "; Secure" if is_https else ""
                cookie = f"uno_session={token}; Path=/; HttpOnly; SameSite=Lax; Max-Age=1209600{secure_flag}"
                self.send_json({"user": user_dict, "token": token}, extra_headers={"Set-Cookie": cookie})
                return

            if path == "/api/logout":
                if "Cookie" in self.headers:
                    c = http.cookies.SimpleCookie()
                    c.load(self.headers["Cookie"])
                    if "uno_session" in c:
                        conn.execute("DELETE FROM sessions WHERE token = ?", (c["uno_session"].value,))
                        conn.commit()
                is_https = (self.headers.get("X-Forwarded-Proto", "") or "").lower() == "https"
                secure_flag = "; Secure" if is_https else ""
                self.send_json({"ok": True}, extra_headers={"Set-Cookie": f"uno_session=; Path=/; Max-Age=0{secure_flag}"})
                return

            if path == "/api/vehicles":
                user = self.require_auth(conn, ["admin"])
                if not user:
                    return
                self.handle_create_vehicle(conn, user, body)
                return

            if path == "/api/vehicles/merge":
                user = self.require_auth(conn, ["admin"])
                if not user:
                    return
                self.handle_merge_vehicles(conn, user, body)
                return

            if path == "/api/vehicle-requests":
                user = self.require_auth(conn, ["helper", "admin", "garage"])
                if not user:
                    return
                self.handle_create_vehicle_request(conn, user, body)
                return

            if path.startswith("/api/vehicle-requests/") and path.endswith("/review"):
                user = self.require_auth(conn, ["admin"])
                if not user:
                    return
                rid = path.split("/")[-2]
                if not rid.isdigit():
                    self.send_error_json("Invalid request id", 400)
                    return
                self.handle_review_vehicle_request(conn, user, int(rid), body)
                return

            if path == "/api/visits/gate-in":
                user = self.require_auth(conn, ["garage", "admin"])
                if not user:
                    return
                self.handle_gate_in(conn, user, body)
                return

            if path.startswith("/api/visits/") and path.endswith("/gate-out"):
                user = self.require_auth(conn, ["garage", "admin"])
                if not user:
                    return
                vid = path.split("/")[-2]
                if not vid.isdigit():
                    self.send_error_json("Invalid visit id", 400)
                    return
                self.handle_gate_out(conn, user, int(vid), body)
                return

            if path == "/api/call-list/generate":
                user = self.require_auth(conn, ["admin", "helper", "garage"])
                if not user:
                    return
                target_date = body.get("date") or (datetime.date.today() + datetime.timedelta(days=1)).isoformat()
                cnt = generate_call_list_for_date(conn, target_date)
                log_audit(conn, user, "GENERATE_CALL_LIST", "call_list", target_date, f"Generated {cnt} new items")
                conn.commit()
                self.send_json({"ok": True, "date": target_date, "added": cnt})
                return

            if path.startswith("/api/call-list/") and path.endswith("/log"):
                user = self.require_auth(conn, ["helper", "admin", "garage"])
                if not user:
                    return
                cid = path.split("/")[-2]
                if not cid.isdigit():
                    self.send_error_json("Invalid call id", 400)
                    return
                self.handle_log_call(conn, user, int(cid), body)
                return

            if path == "/api/users":
                user = self.require_auth(conn, ["admin"])
                if not user:
                    return
                self.handle_create_user(conn, user, body)
                return

            if path == "/api/import":
                user = self.require_auth(conn, ["admin"])
                if not user:
                    return
                self.handle_import_data(conn, user, body)
                return

            self.send_error_json("Not found", 404)
        finally:
            conn.close()

    def do_PUT(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        body = self.read_json_body()
        conn = get_conn()
        try:
            if path.startswith("/api/vehicles/"):
                user = self.require_auth(conn, ["admin", "garage"])
                if not user:
                    return
                vid = path.split("/")[-1]
                if not vid.isdigit():
                    self.send_error_json("Invalid vehicle id", 400)
                    return
                self.handle_update_vehicle(conn, user, int(vid), body)
                return

            if path.startswith("/api/visits/"):
                user = self.require_auth(conn, ["admin", "garage"])
                if not user:
                    return
                vid = path.split("/")[-1]
                if not vid.isdigit():
                    self.send_error_json("Invalid visit id", 400)
                    return
                self.handle_update_visit(conn, user, int(vid), body)
                return

            if path.startswith("/api/rules/"):
                user = self.require_auth(conn, ["admin"])
                if not user:
                    return
                cat = path.split("/")[-1]
                self.handle_update_rule(conn, user, cat, body)
                return

            if path.startswith("/api/users/"):
                user = self.require_auth(conn, ["admin"])
                if not user:
                    return
                uid = path.split("/")[-1]
                if not uid.isdigit():
                    self.send_error_json("Invalid user id", 400)
                    return
                self.handle_update_user(conn, user, int(uid), body)
                return

            if path == "/api/settings":
                user = self.require_auth(conn, ["admin"])
                if not user:
                    return
                for k in ("evening_call_hour", "next_jc_seq", "company_name", "city"):
                    if k in body:
                        conn.execute(
                            "INSERT INTO app_settings (key, value) VALUES (?, ?) ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value",
                            (k, str(body[k])),
                        )
                log_audit(conn, user, "UPDATE_SETTINGS", "settings", "app", json.dumps(body))
                conn.commit()
                self.send_json({"ok": True})
                return

            self.send_error_json("Not found", 404)
        finally:
            conn.close()

    # =========================================================================
    # HANDLER IMPLEMENTATIONS
    # =========================================================================
    def handle_stats(self, conn: Any, user: dict) -> None:
        today = datetime.date.today().isoformat()
        tomorrow = (datetime.date.today() + datetime.timedelta(days=1)).isoformat()

        total_fleet = conn.execute("SELECT COUNT(*) FROM vehicles WHERE reg_no NOT LIKE 'NO_REG%'").fetchone()[0]
        total_records = conn.execute("SELECT COUNT(*) FROM vehicles").fetchone()[0]
        in_garage = conn.execute("SELECT COUNT(*) FROM visits WHERE status IN ('checked_in','in_progress')").fetchone()[0]
        overdue_cnt = conn.execute("SELECT COUNT(*) FROM vehicles WHERE reminder_status = 'overdue' AND reg_no NOT LIKE 'NO_REG%'").fetchone()[0]
        due_soon_cnt = conn.execute("SELECT COUNT(*) FROM vehicles WHERE reminder_status = 'due_soon' AND reg_no NOT LIKE 'NO_REG%'").fetchone()[0]
        pending_req = conn.execute("SELECT COUNT(*) FROM vehicle_requests WHERE status = 'pending'").fetchone()[0]

        call_tomorrow_total = conn.execute("SELECT COUNT(*) FROM call_list WHERE call_date = ?", (tomorrow,)).fetchone()[0]
        call_tomorrow_pending = conn.execute("SELECT COUNT(*) FROM call_list WHERE call_date = ? AND status = 'pending'", (tomorrow,)).fetchone()[0]
        confirmed_upcoming = conn.execute(
            "SELECT COUNT(*) FROM call_list WHERE status = 'confirmed' AND appointment_date >= ?", (today,)
        ).fetchone()[0]

        cat_counts = [
            row_to_dict(r)
            for r in conn.execute(
                """
                SELECT v.category, COALESCE(r.name_en, v.category) AS name_en, COALESCE(r.name_fr, v.category) AS name_fr,
                       COUNT(*) AS count,
                       SUM(CASE WHEN v.reminder_status='overdue' THEN 1 ELSE 0 END) AS overdue,
                       SUM(CASE WHEN v.reminder_status='due_soon' THEN 1 ELSE 0 END) AS due_soon
                FROM vehicles v
                LEFT JOIN service_rules r ON r.category_code = v.category
                GROUP BY v.category, r.name_en, r.name_fr
                """
            ).fetchall()
        ]

        resp: dict = {
            "operational": {
                "total_fleet": total_fleet,
                "total_records": total_records,
                "in_garage": in_garage,
                "overdue": overdue_cnt,
                "due_soon": due_soon_cnt,
                "pending_requests": pending_req,
                "call_tomorrow_total": call_tomorrow_total,
                "call_tomorrow_pending": call_tomorrow_pending,
                "confirmed_upcoming": confirmed_upcoming,
                "tomorrow_date": tomorrow,
            },
            "categories": cat_counts,
        }

        if user["role"] in ("admin", "boss"):
            fin = conn.execute(
                """
                SELECT COUNT(*) AS total_visits,
                       COALESCE(SUM(parts_price), 0) AS parts_total,
                       COALESCE(SUM(oil_price), 0) AS oil_total,
                       COALESCE(SUM(fitting_charges), 0) AS fitting_total,
                       COALESCE(SUM(total_amount), 0) AS grand_total
                FROM visits WHERE status = 'completed'
                """
            ).fetchone()

            month_prefix = datetime.date.today().strftime("%Y-%m")
            fin_month = conn.execute(
                """
                SELECT COUNT(*) AS visits,
                       COALESCE(SUM(parts_price), 0) AS parts,
                       COALESCE(SUM(oil_price), 0) AS oil,
                       COALESCE(SUM(fitting_charges), 0) AS fitting,
                       COALESCE(SUM(total_amount), 0) AS total
                FROM visits WHERE status = 'completed' AND service_date LIKE ?
                """,
                (f"{month_prefix}%",),
            ).fetchone()

            monthly_trend = [
                row_to_dict(r)
                for r in conn.execute(
                    """
                    SELECT substr(service_date, 1, 7) AS ym,
                           COUNT(*) AS visits,
                           COALESCE(SUM(parts_price), 0) AS parts,
                           COALESCE(SUM(oil_price), 0) AS oil,
                           COALESCE(SUM(fitting_charges), 0) AS fitting,
                           COALESCE(SUM(total_amount), 0) AS total
                    FROM visits
                    WHERE status = 'completed' AND length(service_date) >= 7
                    GROUP BY ym
                    ORDER BY ym DESC
                    LIMIT 12
                    """
                ).fetchall()
            ]
            monthly_trend.reverse()

            top_customers = [
                row_to_dict(r)
                for r in conn.execute(
                    """
                    SELECT customer_name, COUNT(DISTINCT id) AS trucks,
                           SUM(total_visits) AS visits, SUM(total_spend) AS spend
                    FROM vehicles
                    WHERE customer_name NOT LIKE '%CANCEL%'
                    GROUP BY customer_name
                    ORDER BY spend DESC
                    LIMIT 10
                    """
                ).fetchall()
            ]

            call_stats = conn.execute(
                """
                SELECT COUNT(*) AS total_calls,
                       SUM(CASE WHEN status='confirmed' THEN 1 ELSE 0 END) AS confirmed,
                       SUM(CASE WHEN status='no_answer' THEN 1 ELSE 0 END) AS no_answer,
                       SUM(CASE WHEN status='snoozed' THEN 1 ELSE 0 END) AS snoozed
                FROM call_list
                """
            ).fetchone()

            resp["executive"] = {
                "lifetime": row_to_dict(fin),
                "current_month": row_to_dict(fin_month),
                "monthly_trend": monthly_trend,
                "top_customers": top_customers,
                "call_stats": row_to_dict(call_stats),
            }

        self.send_json(resp)

    def handle_list_vehicles(self, conn: Any, user: dict, qs: dict) -> None:
        q = (qs.get("q", [""])[0] or "").strip()
        category = (qs.get("category", [""])[0] or "").strip()
        status = (qs.get("status", [""])[0] or "").strip()
        include_unknown = qs.get("include_unknown", ["0"])[0] == "1"
        page = max(1, int(qs.get("page", ["1"])[0] or "1"))
        limit = min(200, max(10, int(qs.get("limit", ["40"])[0] or "40")))
        offset = (page - 1) * limit

        conds = []
        params: list = []
        if not include_unknown and not q:
            conds.append("reg_no NOT LIKE 'NO_REG%'")
        if q:
            like = f"%{q}%"
            conds.append("(LOWER(reg_no) LIKE LOWER(?) OR LOWER(customer_name) LIKE LOWER(?) OR LOWER(chassis_no) LIKE LOWER(?) OR LOWER(model) LIKE LOWER(?) OR LOWER(phone) LIKE LOWER(?) OR LOWER(driver_name) LIKE LOWER(?))")
            params.extend([like, like, like, like, like, like])
        if category:
            conds.append("category = ?")
            params.append(category)
        if status:
            conds.append("reminder_status = ?")
            params.append(status)

        where_sql = (" WHERE " + " AND ".join(conds)) if conds else ""
        total = conn.execute(f"SELECT COUNT(*) FROM vehicles {where_sql}", params).fetchone()[0]

        rows = conn.execute(
            f"""
            SELECT * FROM vehicles
            {where_sql}
            ORDER BY
              CASE reminder_status
                WHEN 'in_garage' THEN 0
                WHEN 'overdue' THEN 1
                WHEN 'due_soon' THEN 2
                WHEN 'ok' THEN 3
                ELSE 4
              END,
              last_service_date DESC,
              reg_no ASC
            LIMIT ? OFFSET ?
            """,
            params + [limit, offset],
        ).fetchall()

        vehicles = []
        for r in rows:
            d = row_to_dict(r)
            if user["role"] == "helper":
                d.pop("total_spend", None)
            vehicles.append(d)

        self.send_json({"vehicles": vehicles, "total": total, "page": page, "limit": limit})

    def handle_get_vehicle(self, conn: Any, user: dict, vid: int) -> None:
        veh = row_to_dict(conn.execute("SELECT * FROM vehicles WHERE id = ?", (vid,)).fetchone())
        if not veh:
            self.send_error_json("Vehicle not found", 404)
            return
        if user["role"] == "helper":
            veh.pop("total_spend", None)

        visits = [
            row_to_dict(r)
            for r in conn.execute(
                "SELECT * FROM visits WHERE vehicle_id = ? ORDER BY service_date DESC, id DESC", (vid,)
            ).fetchall()
        ]
        if user["role"] == "helper":
            for vis in visits:
                for col in ("parts_price", "oil_price", "fitting_charges", "total_amount", "payment_status"):
                    vis.pop(col, None)

        calls = [
            row_to_dict(r)
            for r in conn.execute(
                "SELECT * FROM call_list WHERE vehicle_id = ? ORDER BY call_date DESC, id DESC LIMIT 20", (vid,)
            ).fetchall()
        ]
        pending_phone_requests = [
            row_to_dict(r)
            for r in conn.execute(
                """
                SELECT * FROM vehicle_requests
                WHERE target_vehicle_id = ? AND request_type = 'phone_change' AND status = 'pending'
                ORDER BY id DESC
                """,
                (vid,),
            ).fetchall()
        ]
        self.send_json({
            "vehicle": veh,
            "visits": visits,
            "calls": calls,
            "pending_phone_requests": pending_phone_requests,
        })

    def handle_create_vehicle(self, conn: Any, user: dict, body: dict) -> None:
        allow_special = bool(body.get("allow_special_plate", False))
        try:
            reg_no, _ = normalize_congo_plate(body.get("reg_no") or "", strict=not allow_special)
            phone, _ = normalize_congo_phone(body.get("phone") or "", strict=True)
        except ValueError as exc:
            self.send_error_json(str(exc), 400)
            return

        customer_name = (body.get("customer_name") or "").strip()
        if not reg_no or not customer_name:
            self.send_error_json("Registration number and customer name are required", 400)
            return
        dup = conn.execute("SELECT id FROM vehicles WHERE UPPER(reg_no) = ?", (reg_no,)).fetchone()
        if dup:
            self.send_error_json(f"Vehicle {reg_no} already exists", 409)
            return

        now = datetime.datetime.now().isoformat(timespec="seconds")
        last_date = (body.get("last_service_date") or datetime.date.today().isoformat())[:10]
        last_km = parse_int_safe(body.get("last_km", 0))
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
                customer_name,
                phone,
                (body.get("driver_name") or "").strip(),
                body.get("category") or "truck",
                (body.get("model") or "").strip().upper(),
                (body.get("chassis_no") or "").strip().upper(),
                (body.get("colour") or "").strip(),
                last_date,
                last_km,
                (body.get("notes") or "").strip(),
                user["username"],
                user["username"],
                now,
                now,
            ),
        )
        compute_vehicle_schedule(conn, vid)
        log_audit(conn, user, "CREATE_VEHICLE", "vehicle", vid, f"Added {reg_no} ({customer_name})")
        conn.commit()
        self.send_json({"vehicle": row_to_dict(conn.execute("SELECT * FROM vehicles WHERE id = ?", (vid,)).fetchone())}, 201)

    def handle_update_vehicle(self, conn: Any, user: dict, vid: int, body: dict) -> None:
        veh = conn.execute("SELECT * FROM vehicles WHERE id = ?", (vid,)).fetchone()
        if not veh:
            self.send_error_json("Vehicle not found", 404)
            return

        allowed = ["phone", "driver_name", "model", "chassis_no", "colour", "notes", "category"]
        if user["role"] == "admin":
            allowed.extend(["reg_no", "customer_name", "snooze_until", "last_service_date", "last_km"])

        updates = {}
        for k in allowed:
            if k in body:
                updates[k] = body[k].strip() if isinstance(body[k], str) else body[k]

        try:
            if "phone" in updates:
                updates["phone"], _ = normalize_congo_phone(updates["phone"], strict=True)
            if "reg_no" in updates:
                allow_special = bool(body.get("allow_special_plate", False))
                updates["reg_no"], _ = normalize_congo_plate(updates["reg_no"], strict=not allow_special)
        except ValueError as exc:
            self.send_error_json(str(exc), 400)
            return

        if updates:
            set_clause = ", ".join(f"{k} = ?" for k in updates.keys())
            conn.execute(f"UPDATE vehicles SET {set_clause} WHERE id = ?", list(updates.values()) + [vid])
            compute_vehicle_schedule(conn, vid)
            log_audit(conn, user, "UPDATE_VEHICLE", "vehicle", vid, json.dumps(updates))
            conn.commit()

        self.send_json({"vehicle": row_to_dict(conn.execute("SELECT * FROM vehicles WHERE id = ?", (vid,)).fetchone())})

    def handle_merge_vehicles(self, conn: Any, user: dict, body: dict) -> None:
        source_id = parse_int_safe(body.get("source_id"))
        target_id = parse_int_safe(body.get("target_id"))
        if not source_id or not target_id or source_id == target_id:
            self.send_error_json("Valid distinct source_id and target_id required", 400)
            return

        src = conn.execute("SELECT * FROM vehicles WHERE id = ?", (source_id,)).fetchone()
        tgt = conn.execute("SELECT * FROM vehicles WHERE id = ?", (target_id,)).fetchone()
        if not src or not tgt:
            self.send_error_json("Vehicle not found", 404)
            return

        conn.execute("UPDATE visits SET vehicle_id = ? WHERE vehicle_id = ?", (target_id, source_id))
        conn.execute(
            """
            DELETE FROM call_list
            WHERE vehicle_id = ?
              AND call_date IN (SELECT call_date FROM call_list WHERE vehicle_id = ?)
            """,
            (source_id, target_id),
        )
        conn.execute("UPDATE call_list SET vehicle_id = ? WHERE vehicle_id = ?", (target_id, source_id))
        conn.execute("DELETE FROM vehicles WHERE id = ?", (source_id,))
        compute_vehicle_schedule(conn, target_id)
        log_audit(conn, user, "MERGE_VEHICLES", "vehicle", target_id, f"Merged {src['reg_no']} (#{source_id}) into {tgt['reg_no']} (#{target_id})")
        conn.commit()
        self.send_json({"ok": True, "target_id": target_id})

    def handle_create_vehicle_request(self, conn: Any, user: dict, body: dict) -> None:
        req_type = (body.get("request_type") or "add_vehicle").strip()
        if req_type not in ("add_vehicle", "phone_change"):
            self.send_error_json("Invalid request_type", 400)
            return

        now = datetime.datetime.now().isoformat(timespec="seconds")

        if req_type == "phone_change":
            target_id = parse_int_safe(body.get("vehicle_id") or body.get("target_vehicle_id"))
            if not target_id:
                self.send_error_json("Valid vehicle_id is required", 400)
                return
            veh = conn.execute("SELECT * FROM vehicles WHERE id = ?", (target_id,)).fetchone()
            if not veh:
                self.send_error_json("Vehicle not found", 404)
                return

            try:
                new_phone, _ = normalize_congo_phone(body.get("phone") or "", strict=True)
            except ValueError as exc:
                self.send_error_json(str(exc), 400)
                return

            if not new_phone:
                self.send_error_json("New 9-digit Congo phone number (starting with 04, 05, or 06) is required", 400)
                return
            old_phone = veh["phone"] or ""
            if new_phone == old_phone:
                self.send_error_json("New phone number is the same as the current number", 400)
                return

            dup_req = conn.execute(
                """
                SELECT id FROM vehicle_requests
                WHERE request_type = 'phone_change' AND target_vehicle_id = ? AND status = 'pending'
                """,
                (target_id,),
            ).fetchone()
            if dup_req:
                self.send_error_json("A pending phone number change request already exists for this vehicle", 409)
                return

            notes = (body.get("notes") or "").strip()
            rid = insert_returning_id(
                conn,
                """
                INSERT INTO vehicle_requests
                (request_type, target_vehicle_id, reg_no, customer_name, old_phone, phone, driver_name,
                 category, model, chassis_no, colour, current_km, notes, status, requested_by, created_at)
                VALUES ('phone_change', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?, ?)
                """,
                (
                    target_id,
                    veh["reg_no"],
                    veh["customer_name"],
                    old_phone,
                    new_phone,
                    veh["driver_name"] or "",
                    veh["category"] or "truck",
                    veh["model"] or "",
                    veh["chassis_no"] or "",
                    veh["colour"] or "",
                    parse_int_safe(veh["last_km"]),
                    notes,
                    user["username"],
                    now,
                ),
            )
            log_audit(
                conn,
                user,
                "REQUEST_PHONE_CHANGE",
                "vehicle_request",
                rid,
                f"Requested phone change for {veh['reg_no']}: {old_phone or '-'} -> {new_phone}",
            )
            conn.commit()
            self.send_json({"request": row_to_dict(conn.execute("SELECT * FROM vehicle_requests WHERE id = ?", (rid,)).fetchone())}, 201)
            return

        allow_special = bool(body.get("allow_special_plate", False))
        try:
            reg_no, _ = normalize_congo_plate(body.get("reg_no") or "", strict=not allow_special)
            phone, _ = normalize_congo_phone(body.get("phone") or "", strict=True)
        except ValueError as exc:
            self.send_error_json(str(exc), 400)
            return

        customer_name = (body.get("customer_name") or "").strip()
        if not reg_no or not customer_name:
            self.send_error_json("Registration number and customer name are required", 400)
            return

        rid = insert_returning_id(
            conn,
            """
            INSERT INTO vehicle_requests
            (request_type, target_vehicle_id, reg_no, customer_name, old_phone, phone, driver_name,
             category, model, chassis_no, colour, current_km, notes, status, requested_by, created_at)
            VALUES ('add_vehicle', NULL, ?, ?, '', ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?, ?)
            """,
            (
                reg_no,
                customer_name,
                phone,
                (body.get("driver_name") or "").strip(),
                body.get("category") or "truck",
                (body.get("model") or "").strip().upper(),
                (body.get("chassis_no") or "").strip().upper(),
                (body.get("colour") or "").strip(),
                parse_int_safe(body.get("current_km", 0)),
                (body.get("notes") or "").strip(),
                user["username"],
                now,
            ),
        )
        log_audit(conn, user, "REQUEST_VEHICLE", "vehicle_request", rid, f"Requested addition of {reg_no} ({customer_name})")
        conn.commit()
        self.send_json({"request": row_to_dict(conn.execute("SELECT * FROM vehicle_requests WHERE id = ?", (rid,)).fetchone())}, 201)

    def handle_review_vehicle_request(self, conn: Any, user: dict, rid: int, body: dict) -> None:
        req = conn.execute("SELECT * FROM vehicle_requests WHERE id = ?", (rid,)).fetchone()
        if not req:
            self.send_error_json("Request not found", 404)
            return
        if req["status"] != "pending":
            self.send_error_json("Request already reviewed", 400)
            return

        action = body.get("action")
        if action not in ("approve", "reject"):
            self.send_error_json("Action must be 'approve' or 'reject'", 400)
            return

        now = datetime.datetime.now().isoformat(timespec="seconds")
        review_notes = (body.get("review_notes") or "").strip()
        req_type = req["request_type"] if "request_type" in req.keys() else "add_vehicle"

        if action == "reject":
            conn.execute(
                "UPDATE vehicle_requests SET status='rejected', reviewed_by=?, review_notes=?, reviewed_at=? WHERE id=?",
                (user["username"], review_notes, now, rid),
            )
            audit_act = "REJECT_PHONE_CHANGE" if req_type == "phone_change" else "REJECT_VEHICLE_REQUEST"
            log_audit(conn, user, audit_act, "vehicle_request", rid, f"Rejected {req['reg_no']}: {review_notes}")
            conn.commit()
            self.send_json({"ok": True, "status": "rejected"})
            return

        if req_type == "phone_change":
            target_id = req["target_vehicle_id"]
            veh = conn.execute("SELECT * FROM vehicles WHERE id = ?", (target_id,)).fetchone()
            if not veh:
                self.send_error_json("Target vehicle not found", 404)
                return
            try:
                new_phone, _ = normalize_congo_phone(body.get("phone") or req["phone"] or "", strict=True)
            except ValueError as exc:
                self.send_error_json(str(exc), 400)
                return
            if not new_phone:
                self.send_error_json("Valid 9-digit phone number is required", 400)
                return

            conn.execute("UPDATE vehicles SET phone = ?, updated_at = ? WHERE id = ?", (new_phone, now, veh["id"]))
            conn.execute(
                "UPDATE vehicle_requests SET status='approved', reviewed_by=?, review_notes=?, reviewed_at=? WHERE id=?",
                (user["username"], review_notes, now, rid),
            )
            log_audit(
                conn,
                user,
                "APPROVE_PHONE_CHANGE",
                "vehicle",
                veh["id"],
                f"Approved phone change for {veh['reg_no']}: {req['old_phone'] or '-'} -> {new_phone} (requested by {req['requested_by']})",
            )
            conn.commit()
            self.send_json({"ok": True, "status": "approved", "request_type": "phone_change", "vehicle_id": veh["id"], "phone": new_phone})
            return

        # Approve add_vehicle -> create vehicle (or prevent duplicate plate)
        reg_no = (body.get("reg_no") or req["reg_no"]).strip().upper()
        existing = conn.execute("SELECT id FROM vehicles WHERE UPPER(reg_no) = ?", (reg_no,)).fetchone()
        if existing:
            self.send_error_json(f"Vehicle {reg_no} already exists in master database (#{existing['id']})", 409)
            return

        today_str = datetime.date.today().isoformat()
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
                (body.get("customer_name") or req["customer_name"]).strip(),
                (body.get("phone") or req["phone"]).strip(),
                (body.get("driver_name") or req["driver_name"]).strip(),
                body.get("category") or req["category"],
                (body.get("model") or req["model"]).strip().upper(),
                (body.get("chassis_no") or req["chassis_no"]).strip().upper(),
                (body.get("colour") or req["colour"]).strip(),
                today_str,
                parse_int_safe(req["current_km"]),
                req["notes"],
                req["requested_by"],
                user["username"],
                now,
                now,
            ),
        )
        compute_vehicle_schedule(conn, vid)
        conn.execute(
            "UPDATE vehicle_requests SET status='approved', reviewed_by=?, review_notes=?, reviewed_at=? WHERE id=?",
            (user["username"], review_notes, now, rid),
        )
        log_audit(conn, user, "APPROVE_VEHICLE_REQUEST", "vehicle", vid, f"Approved {reg_no} requested by {req['requested_by']}")
        conn.commit()
        self.send_json({"ok": True, "status": "approved", "request_type": "add_vehicle", "vehicle_id": vid})

    def handle_list_visits(self, conn: Any, qs: dict) -> None:
        status = (qs.get("status", [""])[0] or "").strip()
        q = (qs.get("q", [""])[0] or "").strip()
        limit = min(200, max(10, int(qs.get("limit", ["60"])[0] or "60")))

        conds = []
        params: list = []
        if status == "active":
            conds.append("vi.status IN ('checked_in','in_progress')")
        elif status:
            conds.append("vi.status = ?")
            params.append(status)
        if q:
            like = f"%{q}%"
            conds.append("(LOWER(v.reg_no) LIKE LOWER(?) OR LOWER(v.customer_name) LIKE LOWER(?) OR LOWER(vi.jc_no) LIKE LOWER(?) OR LOWER(vi.technician) LIKE LOWER(?))")
            params.extend([like, like, like, like])

        where_sql = (" WHERE " + " AND ".join(conds)) if conds else ""
        rows = [
            row_to_dict(r)
            for r in conn.execute(
                f"""
                SELECT vi.*, v.reg_no, v.customer_name, v.model, v.chassis_no, v.category, v.phone
                FROM visits vi
                JOIN vehicles v ON v.id = vi.vehicle_id
                {where_sql}
                ORDER BY
                  CASE WHEN vi.status IN ('checked_in','in_progress') THEN 0 ELSE 1 END,
                  vi.service_date DESC, vi.id DESC
                LIMIT ?
                """,
                params + [limit],
            ).fetchall()
        ]
        self.send_json({"visits": rows})

    def handle_gate_in(self, conn: Any, user: dict, body: dict) -> None:
        vehicle_id = parse_int_safe(body.get("vehicle_id"))
        if not vehicle_id:
            self.send_error_json("vehicle_id is required", 400)
            return

        veh = conn.execute("SELECT * FROM vehicles WHERE id = ?", (vehicle_id,)).fetchone()
        if not veh:
            self.send_error_json("Vehicle not found", 404)
            return

        active_visit = conn.execute(
            "SELECT id, jc_no FROM visits WHERE vehicle_id = ? AND status IN ('checked_in','in_progress')",
            (vehicle_id,),
        ).fetchone()
        if active_visit:
            self.send_error_json(f"Vehicle is already checked in (JC {active_visit['jc_no']})", 409)
            return

        kms = parse_int_safe(body.get("kms", 0))
        confirm_lower_km = bool(body.get("confirm_lower_km", False))
        if kms > 0 and veh["last_km"] > 0 and kms < veh["last_km"] and not confirm_lower_km:
            self.send_json(
                {
                    "warning": "lower_km",
                    "last_km": veh["last_km"],
                    "entered_km": kms,
                    "message": f"Entered mileage ({kms:,} km) is lower than last recorded mileage ({veh['last_km']:,} km).",
                },
                422,
            )
            return

        seq_row = conn.execute("SELECT value FROM app_settings WHERE key = 'next_jc_seq'").fetchone()
        seq_num = int(seq_row["value"]) if seq_row else 2200
        jc_no = (body.get("jc_no") or "").strip() or f"UNO-{seq_num}"
        if not body.get("jc_no"):
            conn.execute(
                "INSERT INTO app_settings (key, value) VALUES ('next_jc_seq', ?) ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value",
                (str(seq_num + 1),),
            )

        raw_contact = (body.get("driver_contact") or "").strip()
        try:
            clean_contact, _ = normalize_congo_phone(raw_contact, strict=True) if raw_contact else (veh["phone"] or "", True)
        except ValueError as exc:
            self.send_error_json(str(exc), 400)
            return

        now_iso = datetime.datetime.now().isoformat(timespec="seconds")
        today_str = datetime.date.today().isoformat()
        presets_json = json.dumps(body.get("presets") or [])

        visit_id = insert_returning_id(
            conn,
            """
            INSERT INTO visits
            (jc_no, vehicle_id, service_date, gate_in_at, status, kms, service_type,
             customer_voice, observations, presets_json, technician, driver_name, driver_contact,
             source_sheet, created_by, created_at, updated_at)
            VALUES (?, ?, ?, ?, 'checked_in', ?, ?, ?, ?, ?, ?, ?, ?, 'WEB_APP', ?, ?, ?)
            """,
            (
                jc_no,
                vehicle_id,
                today_str,
                now_iso,
                kms,
                body.get("service_type") or "routine",
                (body.get("customer_voice") or "").strip(),
                (body.get("observations") or "").strip(),
                presets_json,
                (body.get("technician") or "").strip(),
                (body.get("driver_name") or veh["driver_name"] or "").strip(),
                clean_contact,
                user["username"],
                now_iso,
                now_iso,
            ),
        )
        # Update phone/driver if newly provided
        if raw_contact or body.get("driver_name"):
            conn.execute(
                """
                UPDATE vehicles
                SET phone = CASE WHEN ? != '' THEN ? ELSE phone END,
                    driver_name = CASE WHEN ? != '' THEN ? ELSE driver_name END
                WHERE id = ?
                """,
                (
                    clean_contact if raw_contact else "",
                    clean_contact if raw_contact else "",
                    (body.get("driver_name") or "").strip(),
                    (body.get("driver_name") or "").strip(),
                    vehicle_id,
                ),
            )

        compute_vehicle_schedule(conn, vehicle_id)
        log_audit(conn, user, "GATE_IN", "visit", visit_id, f"Gate-In {veh['reg_no']} (JC {jc_no}, {kms} km)")
        conn.commit()
        self.send_json(
            {"visit": row_to_dict(conn.execute("SELECT * FROM visits WHERE id = ?", (visit_id,)).fetchone())},
            201,
        )

    def handle_gate_out(self, conn: Any, user: dict, visit_id: int, body: dict) -> None:
        vis = conn.execute("SELECT * FROM visits WHERE id = ?", (visit_id,)).fetchone()
        if not vis:
            self.send_error_json("Visit not found", 404)
            return

        parts_price = parse_int_safe(body.get("parts_price", vis["parts_price"]))
        oil_price = parse_int_safe(body.get("oil_price", vis["oil_price"]))
        fitting_charges = parse_int_safe(body.get("fitting_charges", vis["fitting_charges"]))
        total_amount = parts_price + oil_price + fitting_charges
        kms = parse_int_safe(body.get("kms", vis["kms"])) or vis["kms"]

        now_iso = datetime.datetime.now().isoformat(timespec="seconds")
        presets_json = json.dumps(body["presets"]) if "presets" in body else vis["presets_json"]

        conn.execute(
            """
            UPDATE visits
            SET gate_out_at = ?, status = 'completed', kms = ?,
                service_type = ?, customer_voice = ?, observations = ?,
                action_taken = ?, presets_json = ?, technician = ?,
                parts_price = ?, oil_price = ?, fitting_charges = ?, total_amount = ?,
                completed_by = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                now_iso,
                kms,
                body.get("service_type") or vis["service_type"],
                (body.get("customer_voice") if "customer_voice" in body else vis["customer_voice"]).strip(),
                (body.get("observations") if "observations" in body else vis["observations"]).strip(),
                (body.get("action_taken") if "action_taken" in body else vis["action_taken"]).strip(),
                presets_json,
                (body.get("technician") if "technician" in body else vis["technician"]).strip(),
                parts_price,
                oil_price,
                fitting_charges,
                total_amount,
                user["username"],
                now_iso,
                visit_id,
            ),
        )
        # Clear any snooze since vehicle has now been serviced!
        conn.execute("UPDATE vehicles SET snooze_until = '' WHERE id = ?", (vis["vehicle_id"],))
        compute_vehicle_schedule(conn, vis["vehicle_id"])

        # Mark any open pending/confirmed call_list entries as done/resolved
        conn.execute(
            """
            UPDATE call_list SET status = 'already_serviced', notes = COALESCE(notes,'') || ' [Serviced at garage]'
            WHERE vehicle_id = ? AND status IN ('pending','confirmed','no_answer')
            """,
            (vis["vehicle_id"],),
        )

        log_audit(
            conn,
            user,
            "GATE_OUT",
            "visit",
            visit_id,
            f"Completed JC {vis['jc_no']} | Parts:{parts_price} Oil:{oil_price} Fitting:{fitting_charges}",
        )
        conn.commit()
        self.send_json({"visit": row_to_dict(conn.execute("SELECT * FROM visits WHERE id = ?", (visit_id,)).fetchone())})

    def handle_update_visit(self, conn: Any, user: dict, visit_id: int, body: dict) -> None:
        vis = conn.execute("SELECT * FROM visits WHERE id = ?", (visit_id,)).fetchone()
        if not vis:
            self.send_error_json("Visit not found", 404)
            return

        now_iso = datetime.datetime.now().isoformat(timespec="seconds")
        fields = {}
        for k in ("status", "customer_voice", "observations", "action_taken", "technician", "service_type"):
            if k in body:
                fields[k] = body[k].strip() if isinstance(body[k], str) else body[k]
        if "presets" in body:
            fields["presets_json"] = json.dumps(body["presets"])
        for k in ("kms", "parts_price", "oil_price", "fitting_charges"):
            if k in body:
                fields[k] = parse_int_safe(body[k])
        if any(k in fields for k in ("parts_price", "oil_price", "fitting_charges")):
            p = fields.get("parts_price", vis["parts_price"])
            o = fields.get("oil_price", vis["oil_price"])
            f = fields.get("fitting_charges", vis["fitting_charges"])
            fields["total_amount"] = p + o + f

        if fields:
            fields["updated_at"] = now_iso
            set_clause = ", ".join(f"{k} = ?" for k in fields.keys())
            conn.execute(f"UPDATE visits SET {set_clause} WHERE id = ?", list(fields.values()) + [visit_id])
            compute_vehicle_schedule(conn, vis["vehicle_id"])
            log_audit(conn, user, "UPDATE_VISIT", "visit", visit_id, json.dumps(fields))
            conn.commit()

        self.send_json({"visit": row_to_dict(conn.execute("SELECT * FROM visits WHERE id = ?", (visit_id,)).fetchone())})

    def handle_get_jobcard(self, conn: Any, visit_id: int) -> None:
        row = conn.execute(
            """
            SELECT vi.*, v.reg_no, v.customer_name, v.phone, v.driver_name AS veh_driver,
                   v.model, v.chassis_no, v.colour, v.category, v.next_due_date, v.next_due_km
            FROM visits vi
            JOIN vehicles v ON v.id = vi.vehicle_id
            WHERE vi.id = ?
            """,
            (visit_id,),
        ).fetchone()
        if not row:
            self.send_error_json("Visit not found", 404)
            return
        self.send_json({"jobcard": row_to_dict(row)})

    def handle_list_call_list(self, conn: Any, qs: dict) -> None:
        view = (qs.get("view", ["call_list"])[0] or "call_list").strip()
        target_date = (qs.get("date", [""])[0] or "").strip()
        if not target_date:
            target_date = (datetime.date.today() + datetime.timedelta(days=1)).isoformat()

        if view == "appointments":
            today = datetime.date.today().isoformat()
            rows = [
                row_to_dict(r)
                for r in conn.execute(
                    """
                    SELECT cl.*, v.reg_no, v.customer_name, v.phone, v.driver_name, v.category, v.model,
                           v.last_service_date, v.last_km, v.next_due_date, v.next_due_km
                    FROM call_list cl
                    JOIN vehicles v ON v.id = cl.vehicle_id
                    WHERE cl.status = 'confirmed' AND cl.appointment_date >= ?
                    ORDER BY cl.appointment_date ASC, cl.id ASC
                    """,
                    (today,),
                ).fetchall()
            ]
            self.send_json({"items": rows, "date": today, "view": "appointments"})
            return

        # Auto-generate call list if target_date is tomorrow and has 0 rows yet
        cnt = conn.execute("SELECT COUNT(*) FROM call_list WHERE call_date = ?", (target_date,)).fetchone()[0]
        if cnt == 0:
            generate_call_list_for_date(conn, target_date)
            conn.commit()

        status_filter = (qs.get("status", [""])[0] or "").strip()
        cat_filter = (qs.get("category", [""])[0] or "").strip()

        conds = ["cl.call_date = ?"]
        params: list = [target_date]
        if status_filter:
            conds.append("cl.status = ?")
            params.append(status_filter)
        if cat_filter:
            conds.append("v.category = ?")
            params.append(cat_filter)

        rows = [
            row_to_dict(r)
            for r in conn.execute(
                f"""
                SELECT cl.*, v.reg_no, v.customer_name, v.phone, v.driver_name, v.category, v.model,
                       v.last_service_date, v.last_km, v.next_due_date, v.next_due_km, v.avg_daily_km
                FROM call_list cl
                JOIN vehicles v ON v.id = cl.vehicle_id
                WHERE {' AND '.join(conds)}
                ORDER BY
                  CASE cl.status WHEN 'pending' THEN 0 WHEN 'no_answer' THEN 1 ELSE 2 END,
                  cl.priority_rank ASC,
                  CASE WHEN v.phone != '' THEN 0 ELSE 1 END,
                  v.last_service_date DESC
                """,
                params,
            ).fetchall()
        ]
        self.send_json({"items": rows, "date": target_date, "view": "call_list"})

    def handle_log_call(self, conn: Any, user: dict, call_id: int, body: dict) -> None:
        item = conn.execute("SELECT * FROM call_list WHERE id = ?", (call_id,)).fetchone()
        if not item:
            self.send_error_json("Call list item not found", 404)
            return

        status = body.get("status")
        if status not in ("pending", "confirmed", "no_answer", "snoozed", "already_serviced", "wrong_number"):
            self.send_error_json("Invalid call outcome status", 400)
            return

        now = datetime.datetime.now().isoformat(timespec="seconds")
        appt_date = (body.get("appointment_date") or "").strip()
        notes = (body.get("notes") or "").strip()
        snooze_days = parse_int_safe(body.get("snooze_days", 7)) or 7

        conn.execute(
            """
            UPDATE call_list
            SET status = ?, appointment_date = ?, notes = ?, called_by = ?, called_at = ?
            WHERE id = ?
            """,
            (status, appt_date, notes, user["username"], now, call_id),
        )

        if status == "snoozed":
            snooze_until = (datetime.date.today() + datetime.timedelta(days=snooze_days)).isoformat()
            conn.execute("UPDATE vehicles SET snooze_until = ? WHERE id = ?", (snooze_until, item["vehicle_id"]))
            compute_vehicle_schedule(conn, item["vehicle_id"])
        elif status == "already_serviced":
            snooze_until = (datetime.date.today() + datetime.timedelta(days=30)).isoformat()
            conn.execute("UPDATE vehicles SET snooze_until = ? WHERE id = ?", (snooze_until, item["vehicle_id"]))
            compute_vehicle_schedule(conn, item["vehicle_id"])

        log_audit(conn, user, "LOG_CALL", "call_list", call_id, f"Status={status} Appt={appt_date} Notes={notes}")
        conn.commit()
        self.send_json({"ok": True, "status": status})

    def handle_update_rule(self, conn: Any, user: dict, cat: str, body: dict) -> None:
        existing = conn.execute("SELECT * FROM service_rules WHERE category_code = ?", (cat,)).fetchone()
        if not existing:
            self.send_error_json("Category rule not found", 404)
            return
        conn.execute(
            """
            UPDATE service_rules
            SET interval_km = ?, interval_months = ?, warn_km = ?, warn_days = ?,
                default_daily_km = ?, use_daily_estimate = ?
            WHERE category_code = ?
            """,
            (
                parse_int_safe(body.get("interval_km", existing["interval_km"])),
                parse_int_safe(body.get("interval_months", existing["interval_months"])),
                parse_int_safe(body.get("warn_km", existing["warn_km"])),
                parse_int_safe(body.get("warn_days", existing["warn_days"])),
                parse_int_safe(body.get("default_daily_km", existing["default_daily_km"])),
                1 if body.get("use_daily_estimate", existing["use_daily_estimate"]) else 0,
                cat,
            ),
        )
        # Recompute affected vehicles
        vids = [r["id"] for r in conn.execute("SELECT id FROM vehicles WHERE category = ?", (cat,)).fetchall()]
        for vid in vids:
            compute_vehicle_schedule(conn, vid)
        log_audit(conn, user, "UPDATE_RULE", "service_rules", cat, json.dumps(body))
        conn.commit()
        self.send_json({"ok": True, "recomputed_vehicles": len(vids)})

    def handle_create_user(self, conn: Any, user: dict, body: dict) -> None:
        uname = (body.get("username") or "").strip().lower()
        pwd = body.get("password") or ""
        full_name = (body.get("full_name") or "").strip()
        role = body.get("role")
        if not uname or not pwd or not full_name or role not in ("admin", "boss", "garage", "helper"):
            self.send_error_json("Valid username, password, full_name, and role required", 400)
            return
        dup = conn.execute("SELECT id FROM users WHERE LOWER(username) = ?", (uname,)).fetchone()
        if dup:
            self.send_error_json("Username already exists", 409)
            return
        now = datetime.datetime.now().isoformat(timespec="seconds")
        new_uid = insert_returning_id(
            conn,
            "INSERT INTO users (username, password_hash, full_name, role, phone, active, created_at) VALUES (?, ?, ?, ?, ?, 1, ?)",
            (uname, hash_password(pwd), full_name, role, (body.get("phone") or "").strip(), now),
        )
        log_audit(conn, user, "CREATE_USER", "user", new_uid, f"Created user {uname} ({role})")
        conn.commit()
        self.send_json({"id": new_uid}, 201)

    def handle_update_user(self, conn: Any, user: dict, uid: int, body: dict) -> None:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()
        if not row:
            self.send_error_json("User not found", 404)
            return
        full_name = (body.get("full_name") or row["full_name"]).strip()
        role = body.get("role") or row["role"]
        phone = (body.get("phone") if "phone" in body else row["phone"]).strip()
        active = 1 if body.get("active", row["active"]) else 0
        pwd_hash = hash_password(body["password"]) if body.get("password") else row["password_hash"]
        conn.execute(
            "UPDATE users SET full_name=?, role=?, phone=?, active=?, password_hash=? WHERE id=?",
            (full_name, role, phone, active, pwd_hash, uid),
        )
        log_audit(conn, user, "UPDATE_USER", "user", uid, f"Updated user {row['username']}")
        conn.commit()
        self.send_json({"ok": True})

    def handle_export_csv(self, conn: Any, qs: dict) -> None:
        scope = (qs.get("scope", ["vehicles"])[0] or "vehicles").strip()
        buf = io.StringIO()
        writer = csv.writer(buf)

        if scope == "visits":
            writer.writerow([
                "JC No", "Date", "Reg No", "Customer", "Category", "Model", "Mileage (km)",
                "Service Type", "Customer Voice", "Action Taken", "Technician",
                "Parts Price (FCFA)", "Oil Price (FCFA)", "Fitting Charges (FCFA)", "Total (FCFA)", "Status"
            ])
            for r in conn.execute(
                """
                SELECT vi.*, v.reg_no, v.customer_name, v.category, v.model
                FROM visits vi JOIN vehicles v ON v.id = vi.vehicle_id
                ORDER BY vi.service_date DESC, vi.id DESC
                """
            ).fetchall():
                writer.writerow([
                    r["jc_no"], r["service_date"], r["reg_no"], r["customer_name"], r["category"], r["model"],
                    r["kms"], r["service_type"], r["customer_voice"], r["action_taken"], r["technician"],
                    r["parts_price"], r["oil_price"], r["fitting_charges"], r["total_amount"], r["status"]
                ])
            fname = f"uno_motors_visits_{datetime.date.today().isoformat()}.csv"
        else:
            writer.writerow([
                "Reg No", "Customer Name", "Phone", "Driver", "Category", "Model", "Chassis",
                "Last Service Date", "Last KM", "Next Due Date", "Next Due KM", "Status",
                "Total Visits", "Total Spend (FCFA)"
            ])
            for r in conn.execute("SELECT * FROM vehicles ORDER BY reg_no ASC").fetchall():
                writer.writerow([
                    r["reg_no"], r["customer_name"], r["phone"], r["driver_name"], r["category"], r["model"],
                    r["chassis_no"], r["last_service_date"], r["last_km"], r["next_due_date"], r["next_due_km"],
                    r["reminder_status"], r["total_visits"], r["total_spend"]
                ])
            fname = f"uno_motors_fleet_{datetime.date.today().isoformat()}.csv"

        payload = ("\ufeff" + buf.getvalue()).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/csv; charset=utf-8")
        self.send_header("Content-Disposition", f'attachment; filename="{fname}"')
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def handle_import_template(self, qs: dict) -> None:
        mode = (qs.get("mode", ["vehicles"])[0] or "vehicles").strip()
        buf = io.StringIO()
        w = csv.writer(buf)
        if mode == "visits":
            w.writerow([
                "Reg No", "Customer Name", "Service Date", "JC No", "Model", "Category",
                "KM", "Customer Voice", "Action Taken", "Technician",
                "Parts Price", "Oil Price", "Fitting Charges", "Phone", "Driver"
            ])
            w.writerow([
                "311 AP 5", "STE BUSINEESS YORINE", "2026-12-01", "UNO-2201", "PHOENIX", "truck",
                "48500", "Routine 10k service", "Changed oil & filters", "Jean",
                "45000", "35000", "15000", "053302525", "Marc"
            ])
            fname = "uno_import_visits_template.csv"
        else:
            w.writerow([
                "Reg No", "Customer Name", "Phone", "Driver", "Category", "Model",
                "Chassis No", "Last Service Date", "Last KM", "Notes"
            ])
            w.writerow([
                "311 AP 5", "STE BUSINEESS YORINE", "053302525", "Marc", "truck", "PHOENIX",
                "MB1AB42E1NRDB9464", "2026-12-01", "48500", "Priority fleet truck"
            ])
            fname = "uno_import_vehicles_template.csv"

        payload = ("\ufeff" + buf.getvalue()).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/csv; charset=utf-8")
        self.send_header("Content-Disposition", f'attachment; filename="{fname}"')
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def handle_import_data(self, conn: Any, user: dict, body: dict) -> None:
        mode = (body.get("mode") or "vehicles").strip()
        filename = (body.get("filename") or "upload.csv").strip()
        b64 = body.get("content_base64") or ""
        if "," in b64 and b64.startswith("data:"):
            b64 = b64.split(",", 1)[1]
        if not b64:
            self.send_error_json("No file data provided", 400)
            return
        try:
            raw_bytes = base64.b64decode(b64)
        except Exception:
            self.send_error_json("Invalid base64 file encoding", 400)
            return

        if len(raw_bytes) > 15 * 1024 * 1024:
            self.send_error_json("File exceeds 15 MB limit", 413)
            return

        update_existing = bool(body.get("update_existing", True))
        dry_run = bool(body.get("dry_run", False))
        try:
            stats = run_import(conn, user, mode, filename, raw_bytes, update_existing=update_existing, dry_run=dry_run)
        except Exception as exc:
            self.send_error_json(f"Import failed: {exc}", 400)
            return

        if not dry_run:
            log_audit(
                conn,
                user,
                "IMPORT_DATA",
                mode,
                filename,
                f"Inserted V:{stats['inserted_vehicles']} U:{stats['updated_vehicles']} Vis:{stats['inserted_visits']}",
            )
            conn.commit()
        self.send_json({"ok": True, "stats": stats})


def parse_int_safe(val) -> int:
    try:
        if val is None or val == "":
            return 0
        return int(float(str(val).replace(",", "").strip()))
    except Exception:
        return 0


def evening_scheduler_loop() -> None:
    """Background daemon that automatically generates tomorrow's call list every evening."""
    last_run_date = ""
    while True:
        try:
            now = datetime.datetime.now()
            today_str = now.date().isoformat()
            if now.hour >= 18 and last_run_date != today_str:
                conn = get_conn()
                try:
                    tomorrow = (now.date() + datetime.timedelta(days=1)).isoformat()
                    added = generate_call_list_for_date(conn, tomorrow)
                    conn.commit()
                    print(f"[Scheduler] Evening call list check for {tomorrow}: +{added} entries.")
                    last_run_date = today_str
                finally:
                    conn.close()
        except Exception as exc:
            print(f"[Scheduler] Error: {exc}")
        time.sleep(300)


def run_server() -> None:
    init_db(force_reseed=False)
    t = threading.Thread(target=evening_scheduler_loop, daemon=True)
    t.start()
    httpd = http.server.ThreadingHTTPServer((HOST, PORT), UnoRequestHandler)
    print("=" * 68)
    print("  UNO MOTORS WORKSHOP & SERVICE REMINDER WEB APP")
    print(f"  Listening on: http://{HOST}:{PORT}")
    print(f"  Database:     {'PostgreSQL (Neon)' if IS_POSTGRES else DB_PATH}")
    print("  Active Roles: admin (addy) · boss (vijpra) · garage (tvsgarage) · salesgirl (tvsshoppnr)")
    print("=" * 68)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down UNO Motors server...")
        httpd.server_close()


if __name__ == "__main__":
    run_server()
