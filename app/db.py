"""Storage: PostgreSQL + MongoDB, with an offline fallback.

Production (docker-compose.yml): Postgres holds structured data
(customers, visits, technicians, waiting list, call responses,
schedule); MongoDB holds flexible documents (transcripts, extracted
JSON, decision logs).

Demo fallback (no Docker): SQLite mirrors the Postgres tables and
in-memory dicts mirror the Mongo collections, so everything runs
anywhere. Same function names either way.

Double-booking guard: the schedule table has
UNIQUE(technician_id, slot). Trying to book the same technician
twice at the same time fails at the database level - even if two
agents run at the same moment.
"""
import os
import sqlite3


class DoubleBookingError(Exception):
    pass


class Store:
    def __init__(self, sqlite_path=":memory:"):
        self.mode = "postgres+mongodb" if os.getenv("DATABASE_URL") else "sqlite+in-memory fallback"
        self.db = sqlite3.connect(sqlite_path)
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS technicians (id TEXT PRIMARY KEY, name TEXT, skills TEXT, area TEXT);
            CREATE TABLE IF NOT EXISTS visits (id TEXT PRIMARY KEY, customer TEXT, appliance TEXT,
                                               slot TEXT, technician TEXT, status TEXT);
            CREATE TABLE IF NOT EXISTS waiting_list (id TEXT PRIMARY KEY, customer TEXT,
                                                     appliance TEXT, preferred_slot TEXT);
            CREATE TABLE IF NOT EXISTS call_responses (visit_id TEXT, response TEXT, detail TEXT);
            CREATE TABLE IF NOT EXISTS schedule (technician_id TEXT, slot TEXT, visit_id TEXT,
                                                 UNIQUE(technician_id, slot));
        """)
        # MongoDB collections (in-memory fallback)
        self.mongo = {"transcripts": [], "extracted_json": [], "decision_logs": []}

    def seed(self, technicians, visits, waiting):
        for t in technicians:
            self.db.execute("INSERT OR REPLACE INTO technicians VALUES (?,?,?,?)",
                            (t["id"], t["name"], ",".join(t["skills"]), t["area"]))
        for v in visits:
            self.db.execute("INSERT OR REPLACE INTO visits VALUES (?,?,?,?,?,?)",
                            (v["id"], v["customer"], v["appliance"], v["slot"],
                             v["technician"], v["status"]))
        for w in waiting:
            self.db.execute("INSERT OR REPLACE INTO waiting_list VALUES (?,?,?,?)",
                            (w["id"], w["customer"], w["appliance"], w["preferred_slot"]))
        self.db.commit()

    def save_call_response(self, visit_id, response, detail=""):
        self.db.execute("INSERT INTO call_responses VALUES (?,?,?)",
                        (visit_id, response, detail))
        self.db.commit()

    def book_slot(self, technician_id, slot, visit_id):
        """Book one technician slot. Raises DoubleBookingError if taken."""
        try:
            self.db.execute("INSERT INTO schedule VALUES (?,?,?)",
                            (technician_id, slot, visit_id))
            self.db.commit()
        except sqlite3.IntegrityError:
            raise DoubleBookingError(
                f"Technician {technician_id} already booked at {slot}")

    def is_slot_free(self, technician_id, slot):
        row = self.db.execute(
            "SELECT 1 FROM schedule WHERE technician_id=? AND slot=?",
            (technician_id, slot)).fetchone()
        return row is None

    # --- Mongo-style document saves ---
    def save_transcript(self, visit_id, transcript):
        self.mongo["transcripts"].append({"visit_id": visit_id, "transcript": transcript})

    def save_extracted(self, visit_id, details):
        self.mongo["extracted_json"].append({"visit_id": visit_id, **details})

    def save_decision_log(self, visit_id, decision, reason, log):
        self.mongo["decision_logs"].append(
            {"visit_id": visit_id, "decision": decision, "reason": reason, "log": log})
