"""CSV exports (open in Excel)."""
import csv, io
from database import db

def _to_csv(header, rows):
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(header)
    writer.writerows(rows)
    return "\ufeff" + out.getvalue()   # BOM so Excel reads accents correctly

def complaints_csv():
    with db() as conn:
        rows = conn.execute("SELECT * FROM complaints ORDER BY id").fetchall()
    return _to_csv(
        ["Complaint", "Date", "Client", "Phone", "Location", "Category", "Priority", "Description", "Status"],
        [[r["ref"], r["created"], r["client"], r["phone"], r["location"], r["category"],
          r["priority"], r["description"], r["status"]] for r in rows])

def workorders_csv():
    with db() as conn:
        rows = conn.execute("""SELECT w.*, c.ref AS cref, COALESCE(u.full_name, w.technician) AS tech_name
                               FROM workorders w LEFT JOIN complaints c ON c.id=w.complaint_id
                               LEFT JOIN users u ON u.id=w.technician_id ORDER BY w.id""").fetchall()
    return _to_csv(
        ["Work order", "Type", "Created", "Complaint", "Client", "Phone", "Location", "Technician", "Freelancer",
         "Scheduled", "Instructions", "Materials", "Status", "Completed", "Completion notes"],
        [[r["ref"], r["type"], r["created"], r["cref"], r["client"], r["phone"], r["location"],
          r["tech_name"], "Yes" if r["freelancer"] else "", r["scheduled"], r["instructions"], r["materials"], r["status"],
          r["completed"], r["notes"]] for r in rows])
