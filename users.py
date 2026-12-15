"""User accounts: creating, logging in, changing roles and passwords."""
import re
from datetime import datetime
import auth, config
from database import db

USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,30}$")
PUBLIC_COLUMNS = "id, username, full_name, role, active, created"   # never send password data to the browser

def count_users():
    with db() as conn:
        return conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]

def get_user(user_id):
    """Active user as a dict, or None (disabled users are treated as logged out)."""
    with db() as conn:
        row = conn.execute(f"SELECT {PUBLIC_COLUMNS} FROM users WHERE id=? AND active=1", (user_id,)).fetchone()
    return dict(row) if row else None

def list_users():
    with db() as conn:
        return [dict(r) for r in conn.execute(f"SELECT {PUBLIC_COLUMNS} FROM users ORDER BY username")]

def _check_password(password):
    if len(password or "") < config.MIN_PASSWORD_LENGTH:
        raise ValueError(f"Password must be at least {config.MIN_PASSWORD_LENGTH} characters.")

def _insert(d, role):
    username = str(d.get("username") or "").strip()
    full_name = str(d.get("full_name") or "").strip()
    if not USERNAME_RE.match(username):
        raise ValueError("Username: 3-30 letters, numbers, dot, dash or underscore.")
    if not full_name:
        raise ValueError("Full name is required.")
    if role not in config.ROLES:
        raise ValueError("Unknown role.")
    _check_password(d.get("password"))
    salt, digest = auth.hash_password(d["password"])
    with db() as conn:
        if conn.execute("SELECT 1 FROM users WHERE username=?", (username,)).fetchone():
            raise ValueError("That username is already taken.")
        conn.execute("INSERT INTO users(username,full_name,role,salt,password_hash,active,created) VALUES(?,?,?,?,?,1,?)",
                     (username, full_name, role, salt, digest, datetime.now().strftime("%Y-%m-%d %H:%M")))

def create_first_admin(d):
    if count_users():
        raise PermissionError("Setup has already been done.")
    _insert(d, config.ADMIN_ROLE)

def create_user(d):
    _insert(d, d.get("role"))

def authenticate(username, password):
    username = str(username or "").strip()
    auth.check_lockout(username)
    with db() as conn:
        row = conn.execute("SELECT * FROM users WHERE username=? AND active=1", (username,)).fetchone()
    if not row or not auth.verify_password(str(password or ""), row["salt"], row["password_hash"]):
        auth.record_failure(username)
        raise ValueError("Invalid username or password.")
    auth.clear_failures(username)
    return get_user(row["id"])

def update_user(user_id, d, acting_user):
    """Change role, active flag or full name. Always keeps at least one active Admin."""
    with db() as conn:
        target = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
        if not target:
            raise ValueError("User not found.")
        role = d.get("role", target["role"])
        active = int(bool(d.get("active", target["active"])))
        full_name = str(d.get("full_name") or target["full_name"]).strip()
        if role not in config.ROLES:
            raise ValueError("Unknown role.")
        if user_id == acting_user["id"] and not active:
            raise ValueError("You can't disable your own account.")
        loses_admin = target["role"] == config.ADMIN_ROLE and target["active"] and (role != config.ADMIN_ROLE or not active)
        admins = conn.execute("SELECT COUNT(*) FROM users WHERE role=? AND active=1", (config.ADMIN_ROLE,)).fetchone()[0]
        if loses_admin and admins <= 1:
            raise ValueError("There must be at least one active Admin.")
        conn.execute("UPDATE users SET role=?, active=?, full_name=? WHERE id=?", (role, active, full_name, user_id))
    if not active:
        auth.end_user_sessions(user_id)

def set_password(user_id, new_password, end_sessions=True):
    _check_password(new_password)
    salt, digest = auth.hash_password(new_password)
    with db() as conn:
        conn.execute("UPDATE users SET salt=?, password_hash=? WHERE id=?", (salt, digest, user_id))
    if end_sessions:
        auth.end_user_sessions(user_id)

def change_own_password(user, d):
    with db() as conn:
        row = conn.execute("SELECT salt, password_hash FROM users WHERE id=?", (user["id"],)).fetchone()
    if not auth.verify_password(str(d.get("old_password") or ""), row["salt"], row["password_hash"]):
        raise ValueError("Current password is wrong.")
    set_password(user["id"], d.get("new_password"), end_sessions=False)
