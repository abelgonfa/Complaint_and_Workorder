"""Passwords, login sessions, lockout and permission checks."""
import hashlib, hmac, secrets, time
import config

class NotLoggedIn(Exception):
    pass

_sessions = {}   # token -> (user_id, expires_at)   (kept in memory: restarting the app logs everyone out)
_failures = {}   # username -> (failed_count, locked_until)

# ---- Passwords ---------------------------------------------------------------
def hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 200_000).hex()
    return salt, digest

def verify_password(password, salt, digest):
    return hmac.compare_digest(hash_password(password, salt)[1], digest)

# ---- Lockout after repeated wrong passwords -------------------------------------
def check_lockout(username):
    count, until = _failures.get(username.lower(), (0, 0))
    if until > time.time():
        raise ValueError(f"Too many failed attempts. Try again in {int((until - time.time()) / 60) + 1} minute(s).")

def record_failure(username):
    key = username.lower()
    count = _failures.get(key, (0, 0))[0] + 1
    locked = time.time() + config.LOCKOUT_MINUTES * 60 if count >= config.MAX_FAILED_LOGINS else 0
    _failures[key] = (0 if locked else count, locked)

def clear_failures(username):
    _failures.pop(username.lower(), None)

# ---- Sessions -----------------------------------------------------------------
def new_session(user_id):
    token = secrets.token_urlsafe(32)
    _sessions[token] = (user_id, time.time() + config.SESSION_HOURS * 3600)
    return token

def session_user_id(token):
    entry = _sessions.get(token)
    if not entry:
        return None
    if entry[1] < time.time():
        _sessions.pop(token, None)
        return None
    return entry[0]

def end_session(token):
    _sessions.pop(token, None)

def end_user_sessions(user_id):
    for token in [t for t, (uid, _) in _sessions.items() if uid == user_id]:
        _sessions.pop(token, None)

# ---- Permissions --------------------------------------------------------------
def can(user, permission):
    return bool(user) and permission in config.ROLES.get(user["role"], ())

def require(user, permission):
    if not user:
        raise NotLoggedIn()
    if not can(user, permission):
        raise PermissionError("You don't have permission to do that.")
