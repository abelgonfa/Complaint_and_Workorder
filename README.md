# Complaint & Work Order System

Runs on your computer with plain Python 3 (no installs). Data is stored in `tracker.db`.

## Run
    python app.py
Opens http://localhost:8080. Phones on the same network use `http://<computer-IP>:8080` (type the `http://`, not https).

## Company branding and phones
Everything is set at the top of `config.py` (restart the app after changing it):
- `COMPANY_NAME`, `APP_TITLE`, `COMPANY_TAGLINE`, `COMPANY_ADDRESS`, `COMPANY_PHONE`, `COMPANY_EMAIL`: shown in the top bar, login screen, browser tab and the header of printed work orders.
- `BRAND_COLOR` / `BRAND_COLOR_DARK`: buttons, the top bar line and highlights (normal and dark mode).
- **Logo:** copy your logo into the `static/` folder as `logo.png` (or change `LOGO_FILE` for svg/jpg). Without a file, a badge with the company initials is shown. The logo is also the browser tab icon and is printed on work orders.
- On phones the screens switch to a card layout automatically (tables become one card per record, forms fill the screen). On a phone, use "Add to Home Screen" for a shortcut named after the company.

## Live updates
Open pages check for changes by other people every `REFRESH_SECONDS` (default 15, set in `config.py`; 0 turns it off). The screen only redraws when something changed, and checking pauses while a form is open or the browser tab is hidden.

## First start
The first page asks you to **create the first Admin account**. Do this straight away, before sharing the address.
Then use the **Users** tab to add everyone else. Existing data in `tracker.db` is kept.

## Roles (edit them in `config.py`)
| Permission | Admin | Manager | Technician | Viewer |
|---|:-:|:-:|:-:|:-:|
| See all complaints and work orders | yes | yes | - | yes |
| Create complaints / change their status | yes | yes | - | - |
| Issue work orders | yes | yes | - | - |
| Update any work order status | yes | yes | - | - |
| See and update only their own work orders | - | - | yes | - |
| Export CSV | yes | yes | - | - |
| Manage users | yes | - | - | - |

- **Choosing a technician:** the work order form only offers active registered users whose role is listed in `ASSIGNABLE_ROLES` (default: Technician), plus **Freelancer / external**, which asks for the freelancer's name. Typed names are rejected. Work orders are linked to the user's account, so a technician sees and updates exactly the work orders assigned to them, and a renamed user keeps their jobs. Freelancers have no login; to give one access, create a Technician user for them.
- Work orders created before this change (assigned by typed name) are still matched to a technician by name.
- Role changes take effect immediately. Disabling a user or resetting their password logs them out.
- The system always keeps at least one active Admin, and you can't disable your own account.
- Passwords: minimum 8 characters, stored hashed. 5 wrong passwords lock that username for 5 minutes. A login lasts 12 hours (restarting the app logs everyone out).
- Settings for all of this are in `config.py` (`ROLES`, `SESSION_HOURS`, `MIN_PASSWORD_LENGTH`, ...).

## Files
| File | What it does | Edit it to... |
|---|---|---|
| `config.py` | Port, host, dropdown lists, status names, prefixes, **roles and permissions** | add categories/roles, change the port |
| `app.py` | Starts the server | rarely needed |
| `branding.py` | Fills company name, logo and colours into the page | rarely needed (settings are in `config.py`) |
| `server.py` | Web routes, login cookie, permission checks | add a new URL/feature |
| `auth.py` | Password hashing, sessions, lockout, `can()` checks | change security rules |
| `users.py` | Create/disable users, roles, passwords | change user rules |
| `services.py` | Complaints and work orders, what each role can see | change workflow behaviour or required fields |
| `database.py` | Tables and upgrades for older databases | add a new column |
| `exports.py` | CSV exports | change exported columns |
| `static/index.html` | Page layout, login screen, forms | add/remove form fields |
| `static/style.css` | Colours and layout | restyle |
| `static/app.js` | Screens, tables, buttons shown per role, printed work order | change tables, printout |

## Adding a role
In `config.py`, add a line to `ROLES` with the permissions you want, e.g.
`"Dispatcher": {"view_all", "issue_workorders", "update_workorders"}`. It appears in the Users tab automatically.

## Adding a field (example: "Warranty" on work orders)
1. `database.py`: add `warranty` to the table and to the `_add_columns` list for `workorders`.
2. `services.py`: add `warranty` to the INSERT in `create_workorder`.
3. `static/index.html`: add an input `id="w-warranty"`.
4. `static/app.js`: send it in `saveWorkOrder`, show it in `renderWorkOrders` / `printWorkOrder`.

## Security notes
- There is no HTTPS, so passwords travel unencrypted on your network. Use it on a trusted network (or over Tailscale), not the open internet.
- Back up by copying `tracker.db`. It contains the users (passwords hashed).
- Forgot the only Admin password? Stop the app, delete `tracker.db`'s `users` rows (e.g. with DB Browser for SQLite), and the setup screen appears again.
