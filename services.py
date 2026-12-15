"""Business logic: complaints and work orders, with role-based visibility."""
from datetime import datetime
import auth, config
from database import db

def _now():
    return datetime.now().strftime("%Y-%m-%d %H:%M")

def _rows(conn, sql, args=()):
    return [dict(r) for r in conn.execute(sql, args)]

def _text(data, key):
    return str(data.get(key) or "").strip()

def _require(data, *fields):
    missing = [f for f in fields if not _text(data, f)]
    if missing:
        raise ValueError("Required: " + ", ".join(missing))

def _check_choice(value, allowed, label):
    if value not in allowed:
        raise ValueError(f"Invalid {label}: {value}")

def _to_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None

def _is_assigned(wo, user):
    """Is this work order assigned to this user? Work orders from before the registered-technician
    feature (no technician_id and no freelancer flag) fall back to matching the typed name."""
    if wo["technician_id"] is not None:
        return wo["technician_id"] == user["id"]
    return (wo["freelancer"] is None
            and (wo["technician"] or "").strip().lower() == user["full_name"].strip().lower())

def _assignable_technicians(conn):
    marks = ",".join("?" * len(config.ASSIGNABLE_ROLES))
    return [dict(r) for r in conn.execute(
        f"SELECT id, full_name FROM users WHERE active=1 AND role IN ({marks}) ORDER BY full_name",
        config.ASSIGNABLE_ROLES)]

def _resolve_technician(conn, d):
    """Returns (technician_id, display name, freelancer flag). Must be a registered technician or a named freelancer."""
    if d.get("freelancer"):
        name = _text(d, "freelancer_name")
        if not name:
            raise ValueError("Enter the freelancer's name.")
        return None, name, 1
    wanted = _to_int(d.get("technician_id"))
    for tech in _assignable_technicians(conn):
        if tech["id"] == wanted:
            return tech["id"], tech["full_name"], 0
    raise ValueError("Choose a registered technician, or select Freelancer.")

# ---- Reading (what each role is allowed to see) -------------------------------------
def list_all(user):
    with db() as conn:
        if auth.can(user, "view_all"):
            complaints = _rows(conn, "SELECT * FROM complaints ORDER BY id DESC")
            workorders = _rows(conn, "SELECT * FROM workorders ORDER BY id DESC")
        elif auth.can(user, "update_own_workorders"):
            workorders = _rows(conn, """SELECT * FROM workorders WHERE technician_id=?
                   OR (technician_id IS NULL AND freelancer IS NULL AND lower(trim(technician))=lower(trim(?)))
                   ORDER BY id DESC""", (user["id"], user["full_name"]))
            ids = [w["complaint_id"] for w in workorders if w["complaint_id"]]
            complaints = _rows(conn, f"SELECT * FROM complaints WHERE id IN ({','.join('?' * len(ids))})", ids) if ids else []
        else:
            complaints, workorders = [], []
        names = {r["id"]: r["full_name"] for r in conn.execute("SELECT id, full_name FROM users")}
        for w in workorders:   # show the technician's current name (follows renames)
            if w["technician_id"] in names:
                w["technician"] = names[w["technician_id"]]
        technicians = _assignable_technicians(conn) if auth.can(user, "issue_workorders") else []
    return {"complaints": complaints, "workorders": workorders, "technicians": technicians}

# ---- Complaints --------------------------------------------------------------------
def create_complaint(d, user):
    _require(d, "client", "description")
    with db() as conn:
        cur = conn.execute(
            """INSERT INTO complaints(created,created_by,client,phone,location,category,priority,description,status)
               VALUES(?,?,?,?,?,?,?,?,?)""",
            (_now(), user["full_name"], _text(d, "client"), _text(d, "phone"), _text(d, "location"),
             _text(d, "category") or "Other", _text(d, "priority") or "Medium",
             _text(d, "description"), config.COMPLAINT_NEW))
        conn.execute("UPDATE complaints SET ref=? WHERE id=?",
                     (f"{config.COMPLAINT_PREFIX}-{cur.lastrowid:04d}", cur.lastrowid))

def set_complaint_status(complaint_id, status):
    _check_choice(status, config.COMPLAINT_STATUSES, "status")
    with db() as conn:
        conn.execute("UPDATE complaints SET status=? WHERE id=?", (status, complaint_id))

# ---- Work orders -------------------------------------------------------------------
def create_workorder(d, user):
    """complaint_id is optional: installations and other jobs have no complaint."""
    _require(d, "client")
    complaint_id = d.get("complaint_id") or None
    with db() as conn:
        tech_id, tech_name, freelancer = _resolve_technician(conn, d)
        cur = conn.execute(
            """INSERT INTO workorders(complaint_id,type,created,created_by,client,phone,location,technician,
                                      technician_id,freelancer,scheduled,instructions,materials,status)
               VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (complaint_id, _text(d, "type") or "Other", _now(), user["full_name"], _text(d, "client"),
             _text(d, "phone"), _text(d, "location"), tech_name, tech_id, freelancer, _text(d, "scheduled"),
             _text(d, "instructions"), _text(d, "materials"), config.WORKORDER_NEW))
        conn.execute("UPDATE workorders SET ref=? WHERE id=?",
                     (f"{config.WORKORDER_PREFIX}-{cur.lastrowid:04d}", cur.lastrowid))
        if complaint_id:   # a linked complaint moves from New to Active
            conn.execute("UPDATE complaints SET status=? WHERE id=? AND status=?",
                         (config.COMPLAINT_ACTIVE, complaint_id, config.COMPLAINT_NEW))

def update_workorder(wo_id, d, user):
    status = d.get("status")
    _check_choice(status, config.WORKORDER_STATUSES, "status")
    done = status == config.WORKORDER_DONE
    with db() as conn:
        wo = conn.execute("SELECT * FROM workorders WHERE id=?", (wo_id,)).fetchone()
        if not wo:
            raise ValueError("Work order not found.")
        allowed = auth.can(user, "update_workorders") or (
            auth.can(user, "update_own_workorders") and _is_assigned(wo, user))
        if not allowed:
            raise PermissionError("You can only update work orders assigned to you.")
        conn.execute("""UPDATE workorders SET status=?, notes=COALESCE(NULLIF(?,''), notes), completed=?
                        WHERE id=?""", (status, _text(d, "notes"), _now() if done else None, wo_id))
        if done:   # completing a linked work order resolves its complaint
            conn.execute("UPDATE complaints SET status=? WHERE id=?", (config.COMPLAINT_DONE, wo["complaint_id"]))
