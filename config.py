"""All settings in one place. Edit this file to change ports, dropdown lists and workflow names."""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
DB_PATH = os.path.join(BASE_DIR, "tracker.db")   # copy your old tracker.db here to keep your data

# ---- Company branding (edit these to customise the look) -----------------------
COMPANY_NAME = "Chesco Hi-Tech"
APP_TITLE = "Complaints & Work Orders"
COMPANY_TAGLINE = "Green Energy for a Green Future"                   # optional line shown on the login screen and printed work orders
COMPANY_ADDRESS = "Atlabara, Opposite Juba University, Juba, South Sudan"                   # printed on work orders, e.g. "Juba, South Sudan"
COMPANY_PHONE = "+211920346500"
COMPANY_EMAIL = "info@chescohitech.com"
BRAND_COLOR = "#0b5ed7"                # main colour: buttons, top bar, highlights
BRAND_COLOR_DARK = "#5b9dff"           # the same colour, used when the phone/computer is in dark mode
LOGO_FILE = "logo.png"                 # put your logo in the static/ folder with this name (png, svg, jpg...)
#   If no logo file is found, a coloured badge with the company initials is shown instead.

# ---- Network ----------------------------------------------------------------
HOST = "0.0.0.0"        # "0.0.0.0" = reachable from phones on your network, "127.0.0.1" = this computer only
PORT = 8080
OPEN_BROWSER = True     # open the app in your browser on start
REFRESH_SECONDS = 15    # how often open pages check for changes made by other people (0 = off)

LOGO_URL = "/" + LOGO_FILE if os.path.isfile(os.path.join(STATIC_DIR, LOGO_FILE)) else ""
INITIALS = "".join(w[0] for w in COMPANY_NAME.replace("-", " ").split())[:2].upper()
BRAND = {"name": COMPANY_NAME, "title": APP_TITLE, "tagline": COMPANY_TAGLINE, "address": COMPANY_ADDRESS,
         "phone": COMPANY_PHONE, "email": COMPANY_EMAIL, "logo": LOGO_URL, "color": BRAND_COLOR}

# ---- Reference numbers: CMP-0001, WO-0001 ------------------------------------
COMPLAINT_PREFIX = "CMP"
WORKORDER_PREFIX = "WO"

# ---- Dropdown lists (edit freely) -------------------------------------------
PRIORITIES = ["Low", "Medium", "High", "Urgent"]
CATEGORIES = ["No power / outage", "Inverter fault", "Low output", "Battery issue",
              "Wiring / protection", "Maintenance request", "Billing", "Other"]
WORK_TYPES = ["Installation", "Complaint repair", "Maintenance", "Inspection / commissioning", "Other"]
COMPLAINT_STATUSES = ["Open", "In Progress", "Resolved", "Closed"]
WORKORDER_STATUSES = ["Issued", "In Progress", "Completed", "Cancelled"]

# ---- Workflow rules (must use names from the lists above) -------------------
COMPLAINT_NEW = "Open"            # status of a new complaint
COMPLAINT_ACTIVE = "In Progress"  # set when a work order is issued for it
COMPLAINT_DONE = "Resolved"       # set when its work order is completed
WORKORDER_NEW = "Issued"
WORKORDER_ACTIVE = ["Issued", "In Progress"]   # counted as "active" on the dashboard
WORKORDER_DONE = "Completed"
INSTALLATION_TYPE = "Installation"             # counted separately on the dashboard

# ---- Users & roles -------------------------------------------------------------
SESSION_HOURS = 12            # how long a login lasts
MIN_PASSWORD_LENGTH = 8
MAX_FAILED_LOGINS = 5         # then the username is locked for LOCKOUT_MINUTES
LOCKOUT_MINUTES = 5
ADMIN_ROLE = "Admin"          # role given to the first account; must always exist
ASSIGNABLE_ROLES = ["Technician"]  # only active users with these roles can be picked as a work order's technician

# What each role may do. Edit the sets to change a role, or add a new role.
#   view_all             see all complaints and work orders
#   manage_complaints    create complaints and change their status
#   issue_workorders     create work orders
#   update_workorders    change the status of any work order
#   update_own_workorders  see and update only the work orders assigned to them
#   export               download CSV files
#   manage_users         add users, change roles, disable users, reset passwords
ROLES = {
    "Admin":      {"view_all", "manage_complaints", "issue_workorders", "update_workorders", "export", "manage_users"},
    "Manager":    {"view_all", "manage_complaints", "issue_workorders", "update_workorders", "export"},
    "Technician": {"update_own_workorders"},
    "Viewer":     {"view_all"},
}

# Sent to the web page so the dropdowns always match this file
CLIENT_CONFIG = {
    "brand": BRAND,
    "refreshSeconds": REFRESH_SECONDS,
    "roles": list(ROLES),
    "priorities": PRIORITIES, "categories": CATEGORIES, "workTypes": WORK_TYPES,
    "complaintStatuses": COMPLAINT_STATUSES, "workOrderStatuses": WORKORDER_STATUSES,
    "workflow": {"complaintNew": COMPLAINT_NEW, "complaintActive": COMPLAINT_ACTIVE,
                 "complaintDone": COMPLAINT_DONE, "woActive": WORKORDER_ACTIVE,
                 "woDone": WORKORDER_DONE, "installation": INSTALLATION_TYPE},
}
