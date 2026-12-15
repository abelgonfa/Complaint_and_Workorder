"""HTTP layer: login cookie, permission checks, routing to services/exports, and serving static/."""
import json, mimetypes, os
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler
from urllib.parse import urlparse
import auth, branding, config, exports, services, users
from auth import NotLoggedIn

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):   # keep the console quiet
        pass

    # ---- helpers -------------------------------------------------------------
    def _send(self, body, content_type="application/json", status=200, headers=None):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(data)

    def _json(self, obj, status=200, headers=None):
        self._send(json.dumps(obj), status=status, headers=headers)

    def _static(self, url_path):
        rel = "index.html" if url_path in ("", "/") else url_path.lstrip("/")
        root = os.path.realpath(config.STATIC_DIR)
        full = os.path.realpath(os.path.join(root, rel))
        if not full.startswith(root + os.sep) or not os.path.isfile(full):   # blocks ../ tricks
            return self._send("Not found", "text/plain", 404)
        ctype = mimetypes.guess_type(full)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype.endswith("javascript"):
            ctype += "; charset=utf-8"
        with open(full, "rb") as f:
            content = f.read()
        if os.path.basename(full) == "index.html":   # fill in company name, logo and colours
            content = branding.render_index(content.decode("utf-8")).encode("utf-8")
        self._send(content, ctype)

    def _token(self):
        jar = SimpleCookie(self.headers.get("Cookie", ""))
        return jar["session"].value if "session" in jar else None

    def _user(self):
        user_id = auth.session_user_id(self._token())
        return users.get_user(user_id) if user_id else None

    def _cookie(self, value, max_age):
        return {"Set-Cookie": f"session={value}; Path=/; HttpOnly; SameSite=Strict; Max-Age={max_age}"}

    def _guard(self, action):
        """Run a request and turn errors into proper JSON responses."""
        try:
            action()
        except NotLoggedIn:
            self._json({"error": "Please log in."}, 401)
        except PermissionError as err:
            self._json({"error": str(err) or "Not allowed."}, 403)
        except (ValueError, KeyError) as err:
            self._json({"error": str(err)}, 400)

    # ---- GET -------------------------------------------------------------------
    def do_GET(self):
        self._guard(self._get)

    def _get(self):
        path = urlparse(self.path).path
        user = self._user()
        if path == "/brand.css":
            return self._send(branding.brand_css(), "text/css; charset=utf-8")
        if path == "/api/me":   # also tells the page whether first-time setup is needed
            perms = sorted(config.ROLES.get(user["role"], ())) if user else []
            return self._json({"setupNeeded": users.count_users() == 0, "user": user, "permissions": perms})
        if path == "/api/config":
            if not user:
                raise NotLoggedIn()
            return self._json(config.CLIENT_CONFIG)
        if path == "/api/data":
            if not user:
                raise NotLoggedIn()
            return self._json(services.list_all(user))
        if path == "/api/users":
            auth.require(user, "manage_users")
            return self._json(users.list_users())
        if path in ("/export/complaints.csv", "/export/workorders.csv"):
            auth.require(user, "export")
            text, name = ((exports.complaints_csv(), "complaints.csv") if "complaints" in path
                          else (exports.workorders_csv(), "work_orders.csv"))
            return self._send(text, "text/csv; charset=utf-8",
                              headers={"Content-Disposition": f"attachment; filename={name}"})
        self._static(path)   # the web page itself needs no login (the data does)

    # ---- POST ------------------------------------------------------------------
    def do_POST(self):
        self._guard(self._post)

    def _post(self):
        parts = urlparse(self.path).path.strip("/").split("/")
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length) or b"{}")

        # -- no login needed --
        if parts == ["api", "setup"]:
            users.create_first_admin(body)
            return self._json({"ok": True})
        if parts == ["api", "login"]:
            user = users.authenticate(body.get("username"), body.get("password"))
            token = auth.new_session(user["id"])
            return self._json({"ok": True}, headers=self._cookie(token, config.SESSION_HOURS * 3600))
        if parts == ["api", "logout"]:
            auth.end_session(self._token())
            return self._json({"ok": True}, headers=self._cookie("", 0))

        # -- everything below needs a login, and most need a permission --
        user = self._user()
        if not user:
            raise NotLoggedIn()
        if parts == ["api", "password"]:
            users.change_own_password(user, body)
        elif parts == ["api", "complaints"]:
            auth.require(user, "manage_complaints")
            services.create_complaint(body, user)
        elif len(parts) == 3 and parts[:2] == ["api", "complaints"]:
            auth.require(user, "manage_complaints")
            services.set_complaint_status(int(parts[2]), body.get("status"))
        elif parts == ["api", "workorders"]:
            auth.require(user, "issue_workorders")
            services.create_workorder(body, user)
        elif len(parts) == 3 and parts[:2] == ["api", "workorders"]:
            services.update_workorder(int(parts[2]), body, user)   # checks own/all permission itself
        elif parts == ["api", "users"]:
            auth.require(user, "manage_users")
            users.create_user(body)
        elif len(parts) == 3 and parts[:2] == ["api", "users"]:
            auth.require(user, "manage_users")
            users.update_user(int(parts[2]), body, user)
        elif len(parts) == 4 and parts[:2] == ["api", "users"] and parts[3] == "password":
            auth.require(user, "manage_users")
            users.set_password(int(parts[2]), body.get("password"))
        else:
            return self._json({"error": "Unknown action"}, 404)
        self._json({"ok": True})
