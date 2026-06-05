
import csv
from dataclasses import dataclass
from datetime import date, datetime
from math import atan2, cos, radians, sin, sqrt
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk

try:
    import customtkinter as ctk
except ImportError:  
    ctk = None

try:
    from PIL import Image, ImageTk
except ImportError:
    Image = None
    ImageTk = None

BASE_dir = Path(__file__).parent
DATA_dir = BASE_dir / "data"
Assest_dir = BASE_dir / "assets"
don_file = DATA_dir / "donations.csv"
need_file = DATA_dir / "needs.csv"
match_file = DATA_dir / "matches.csv"
imgg = Assest_dir / "img1.png"

CATEGORIES = ["Food", "Clothes", "Essentials", "Medicine", "Books"]
URGENCIES = ["Low", "Medium", "High"]
LOCATIONS = {
    "Connaught Place": (28.6315, 77.2167),
    "India Gate": (28.6129, 77.2295),
    "Karol Bagh": (28.6519, 77.1909),
    "Patel Nagar": (28.6598, 77.1564),
    "Lajpat Nagar": (28.5700, 77.2400),
    "Lajpur road, Delhi": (28.5700, 77.2400),
    "South Extension": (28.5689, 77.2197),
    "Delhi": (28.7041, 77.1025),
    "Dehradun": (30.3165, 78.0322),
    "Rishikesh": (30.0869, 78.2676),
    "Haridwar": (29.9457, 78.1642),
}

COLORS = {
    "app_bg": "#f3f7fc",
    "sidebar": "#0f2f5f",
    "sidebar_button": "#1f64ca",
    "sidebar_hover": "#174f9e",
    "primary": "#1f64ca",
    "primary_hover": "#174f9e",
    "secondary": "#315c8a",
    "secondary_hover": "#24476d",
    "heading": "#0b264f",
    "muted": "#53687f",
    "sidebar_muted": "#d9e8ff",
    "card": "white",
    "warning": "#b86b17",
    "danger": "#b63a3a",
}

don_fields = [
    "id",
    "donor_name",
    "donor_contact",
    "category",
    "item_name",
    "quantity",
    "expiry_date",
    "location",
    "status",
]
need_field = [
    "id",
    "ngo_name",
    "ngo_contact",
    "category",
    "item_name",
    "quantity_needed",
    "urgency",
    "location",
    "status",
]
MATCH_FIELDS = ["match_id", "donation_id", "need_id", "score", "status"]


@dataclass
class Donation:
    id: str
    donor_name: str
    donor_contact: str
    category: str
    item_name: str
    quantity: int
    expiry_date: str
    location: str
    status: str


@dataclass
class Need:
    id: str
    ngo_name: str
    ngo_contact: str
    category: str
    item_name: str
    quantity_needed: int
    urgency: str
    location: str
    status: str


def read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def append_csv(path: Path, row: dict[str, str], fieldnames: list[str]) -> None:
    file_exists = path.exists() and path.stat().st_size > 0
    with path.open("a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        if not file_exists:
            writer.writeheader()
        writer.writerow(row)


def write_csv(path: Path, rows: list[dict[str, str]], fieldnames: list[str]) -> None:
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({field: row.get(field, "") for field in fieldnames})


def next_id(rows: list[dict[str, str]]) -> str:
    if not rows:
        return "1"
    return str(max(int(row.get("id", row.get("match_id", "0"))) for row in rows) + 1)


def expiry_score(expiry_text: str) -> int:
    if not expiry_text:
        return 0
    try:
        expiry = datetime.strptime(expiry_text, "%Y-%m-%d").date()
    except ValueError:
        return 0

    days_left = (expiry - date.today()).days
    if days_left < 0:
        return -20
    if days_left <= 1:
        return 20
    if days_left <= 3:
        return 12
    if days_left <= 7:
        return 6
    return 0


def match_score(donation: dict[str, str], need: dict[str, str]) -> int:
    score = 0
    if donation["category"].lower() == need["category"].lower():
        score += 40

    urgency = need["urgency"].lower()
    if urgency == "high":
        score += 25
    elif urgency == "medium":
        score += 15
    else:
        score += 5

    score += expiry_score(donation.get("expiry_date", ""))

    donation_qty = int(donation.get("quantity") or 0)
    need_qty = int(need.get("quantity_needed") or 0)
    if donation_qty >= need_qty:
        score += 10
    elif donation_qty > 0:
        score += 5

    distance = haversine_distance(donation.get("location", ""), need.get("location", ""))
    if distance is not None:
        if distance <= 5:
            score += 15
        elif distance <= 20:
            score += 10
        elif distance <= 50:
            score += 5

    return score


def by_id(rows: list[dict[str, str]]) -> dict[str, dict[str, str]]:
    return {row.get("id", ""): row for row in rows}


def haversine_distance(donor_location: str, ngo_location: str) -> float | None:
    if donor_location not in LOCATIONS or ngo_location not in LOCATIONS:
        return None

    lat1, lon1 = LOCATIONS[donor_location]
    lat2, lon2 = LOCATIONS[ngo_location]
    earth_radius_km = 6371

    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = (
        sin(dlat / 2) ** 2
        + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2) ** 2
    )
    c = 2 * atan2(sqrt(a), sqrt(1 - a))
    return round(earth_radius_km * c, 2)


def estimated_distance(donor_location: str, ngo_location: str) -> str:
    distance = haversine_distance(donor_location, ngo_location)
    if distance is None:
        return "Unknown"
    return f"{distance} km"


def enriched_matches() -> list[dict[str, str]]:
    donations = by_id(read_csv(don_file))
    needs = by_id(read_csv(need_file))
    rows = []

    for match in read_csv(match_file):
        donation = donations.get(match.get("donation_id", ""), {})
        need = needs.get(match.get("need_id", ""), {})
        rows.append({
            "match_id": match.get("match_id", ""),
            "donor_name": donation.get("donor_name", ""),
            "donor_contact": donation.get("donor_contact", ""),
            "ngo_name": need.get("ngo_name", ""),
            "ngo_contact": need.get("ngo_contact", ""),
            "donation_item": donation.get("item_name", ""),
            "needed_item": need.get("item_name", ""),
            "category": donation.get("category", need.get("category", "")),
            "quantity": f"{donation.get('quantity', '')} donated / {need.get('quantity_needed', '')} needed",
            "distance": estimated_distance(donation.get("location", ""), need.get("location", "")),
            "score": match.get("score", ""),
            "status": match.get("status", ""),
        })

    return rows


class Waste2WorthApp:
    def __init__(self) -> None:
        if ctk:
            ctk.set_appearance_mode("light")
            ctk.set_default_color_theme("blue")
            self.root = ctk.CTk()
        else:
            self.root = tk.Tk()

        self.root.title("Waste2Worth")
        self.root.geometry("1120x700")
        self.root.minsize(980, 620)
        self.current_view = None
        if ctk:
            self.root.configure(fg_color=COLORS["app_bg"])
        else:
            self.root.configure(bg=COLORS["app_bg"])
        self.hero_image = None
        self.show_entry_page()

    def widget(self, cls, *args, **kwargs):
        if ctk:
            kwargs = {key: value for key, value in kwargs.items() if value is not None}
            kwargs.pop("bg", None)
            kwargs.pop("fg", None)
            kwargs.pop("relief", None)
            custom_cls = getattr(ctk, f"CTk{cls}")
            return custom_cls(*args, **kwargs)
        kwargs = {key: value for key, value in kwargs.items() if value is not None}
        kwargs.pop("fg_color", None)
        kwargs.pop("text_color", None)
        kwargs.pop("hover_color", None)
        return getattr(tk, cls)(*args, **kwargs)

    def clear_root(self) -> None:
        for child in self.root.winfo_children():
            child.destroy()

    def show_entry_page(self) -> None:
        self.clear_root()
        page = self.widget("Frame", self.root, fg_color=COLORS["app_bg"] if ctk else None, bg=COLORS["app_bg"])
        page.pack(fill="both", expand=True)

        left = self.widget("Frame", page, fg_color=COLORS["app_bg"] if ctk else None, bg=COLORS["app_bg"])
        left.pack(side="left", fill="both", expand=True, padx=(56, 22), pady=54)

        right = self.widget("Frame", page, fg_color=COLORS["app_bg"] if ctk else None, bg=COLORS["app_bg"])
        right.pack(side="right", fill="both", expand=True, padx=(22, 56), pady=54)

        badge = self.widget("Label", left, text="A KINDER WAY TO DONATE", font=("CAMBRIA", 16, "bold"), text_color=COLORS["secondary"] if ctk else None, fg=COLORS["primary"], bg=COLORS["app_bg"])
        badge.pack(anchor="w", pady=(32, 14))

        title = self.widget("Label", left, text="Waste2Worth", font=("Segoe UI", 44, "bold"), text_color=COLORS["heading"] if ctk else None, fg=COLORS["heading"], bg=COLORS["app_bg"])
        title.pack(anchor="w")

        line = self.widget("Label", left, text="Turning extra into someone’s essential.", font=("Segoe UI", 24, "bold"), text_color=COLORS["secondary"] if ctk else None, fg=COLORS["secondary"], bg=COLORS["app_bg"])
        line.pack(anchor="w", pady=(8, 18))

        copy = (
            "A platform that connects extra food, clothes, and essential items "
            "with NGOs through need-based, expiry-aware, and category-based matching."
        )
        description = self.widget("Label", left, text=copy, font=("CAMBRIA", 12), wraplength=470, justify="left", text_color=COLORS["muted"] if ctk else None, fg=COLORS["muted"], bg=COLORS["app_bg"])
        description.pack(anchor="w", pady=(0, 26))

        highlights = self.widget("Frame", left, fg_color=COLORS["app_bg"] if ctk else None, bg=COLORS["app_bg"])
        highlights.pack(anchor="w", fill="x", pady=(0, 28))
        for text in ["📍 Nearby donation matches","⏳ Urgent food pickup alerts","🤝 Simple claim and delivery tracking"]:
            pill = self.widget("Label", highlights, text=text, font=("Segoe UI", 12, "bold"), text_color=COLORS["heading"] if ctk else None, fg=COLORS["heading"], bg=COLORS["app_bg"])
            pill.pack(anchor="w", pady=3)

        if ctk:
            start_button = ctk.CTkButton(left, text="Connect Now", command=self.start_main_app, height=48, width=170, fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"], font=("Segoe UI", 14, "bold"))
        else:
            start_button = tk.Button(left, text="Connect Now", command=self.start_main_app, bg=COLORS["primary"], fg="white", relief="flat", font=("Segoe UI", 13, "bold"), padx=18, pady=10)
        start_button.pack(anchor="w")

        footer = self.widget(
            "Label",
            left,
            text="Reduce waste • Support communities • Share with purpose",
            font=("Segoe UI", 11, "bold"),
            text_color=COLORS["muted"] if ctk else None,
            fg=COLORS["muted"],
            bg=COLORS["app_bg"],
        )
        footer.pack(side="bottom", anchor="w", pady=(0, 18))

        image_frame = self.widget("Frame", right, fg_color=COLORS["card"] if ctk else None, bg=COLORS["card"])
        image_frame.pack(fill="both", expand=True, padx=10, pady=18)
        self.add_hero_image(image_frame)

    def add_hero_image(self, parent) -> None:
        if not imgg.exists():
            self.widget("Label", parent, text="Waste2Worth", font=("Segoe UI", 30, "bold"), text_color=COLORS["heading"] if ctk else None, fg=COLORS["heading"], bg=COLORS["card"]).pack(expand=True)
            return

        if Image and ctk:
            image = Image.open(imgg)
            image.thumbnail((820, 620))
            self.hero_image = ctk.CTkImage(light_image=image, dark_image=image, size=image.size)
            ctk.CTkLabel(parent, image=self.hero_image, text="").pack(expand=True, padx=10, pady=10)
        elif Image and ImageTk:
            image = Image.open(imgg)
            image.thumbnail((820, 620))
            self.hero_image = ImageTk.PhotoImage(image)
            tk.Label(parent, image=self.hero_image, bg=COLORS["card"]).pack(expand=True, padx=10, pady=10)
        else:
            self.hero_image = tk.PhotoImage(file=str(imgg))
            tk.Label(parent, image=self.hero_image, bg=COLORS["card"]).pack(expand=True, padx=10, pady=10)

    def start_main_app(self) -> None:
        self.clear_root()
        self.build_shell()
        self.show_dashboard()

    def build_shell(self) -> None:
        if ctk:
            self.root.configure(fg_color=COLORS["app_bg"])
        else:
            self.root.configure(bg=COLORS["app_bg"])
        self.sidebar = self.widget("Frame", self.root, width=220, fg_color=COLORS["sidebar"] if ctk else None, bg=COLORS["sidebar"])
        self.sidebar.pack(side="left", fill="y")
        self.content = self.widget("Frame", self.root, fg_color=COLORS["app_bg"] if ctk else None, bg=COLORS["app_bg"])
        self.content.pack(side="right", fill="both", expand=True)

        title = self.widget("Label", self.sidebar, text="Waste2Worth", font=("Segoe UI", 24, "bold"), text_color="white" if ctk else None, fg="white", bg=COLORS["sidebar"])
        title.pack(pady=(32, 8), padx=20, anchor="w")
        subtitle = self.widget("Label", self.sidebar, text="Surplus to support", font=("Segoe UI", 11), text_color=COLORS["sidebar_muted"] if ctk else None, fg=COLORS["sidebar_muted"], bg=COLORS["sidebar"])
        subtitle.pack(pady=(0, 28), padx=20, anchor="w")

        self.nav_button("Dashboard", self.show_dashboard)
        self.nav_button("Add Donation", self.show_add_donation)
        self.nav_button("Add NGO Need", self.show_add_need)
        self.nav_button("Smart Matches", self.show_matches)

    def nav_button(self, text: str, command) -> None:
        if ctk:
            button = ctk.CTkButton(self.sidebar, text=text, command=command, height=42, fg_color=COLORS["sidebar_button"], hover_color=COLORS["sidebar_hover"], anchor="w")
        else:
            button = tk.Button(self.sidebar, text=text, command=command, bg=COLORS["sidebar_button"], fg="white", relief="flat", anchor="w")
        button.pack(fill="x", padx=18, pady=6)

    def clear_content(self) -> None:
        for child in self.content.winfo_children():
            child.destroy()

    def page_title(self, title: str, subtitle: str) -> None:
        header = self.widget("Frame", self.content, fg_color=COLORS["app_bg"] if ctk else None, bg=COLORS["app_bg"])
        header.pack(fill="x", padx=32, pady=(28, 16))
        self.widget("Label", header, text=title, font=("Segoe UI", 28, "bold"), text_color=COLORS["heading"] if ctk else None, fg=COLORS["heading"], bg=COLORS["app_bg"]).pack(anchor="w")
        self.widget("Label", header, text=subtitle, font=("Segoe UI", 12), text_color=COLORS["muted"] if ctk else None, fg=COLORS["muted"], bg=COLORS["app_bg"]).pack(anchor="w", pady=(4, 0))

    def show_dashboard(self) -> None:
        self.clear_content()
        donations = read_csv(don_file)
        needs = read_csv(need_file)
        matches = read_csv(match_file)
        expiring = sum(1 for item in donations if expiry_score(item.get("expiry_date", "")) >= 12)
        claimed = sum(1 for item in matches if item.get("status") == "Claimed")

        self.page_title("Welcome back to Waste2Worth", "Track surplus, active needs, and smart donation flow.")
        cards = self.widget("Frame", self.content, fg_color=COLORS["app_bg"] if ctk else None, bg=COLORS["app_bg"])
        cards.pack(fill="x", padx=32, pady=8)

        for label, value, color in [
            ("Available Donations", len(donations), COLORS["primary"]),
            ("Open NGO Needs", len(needs), COLORS["secondary"]),
            ("Generated Matches", len(matches), COLORS["warning"]),
            ("Claimed Donations", claimed, COLORS["danger"]),
        ]:
            self.stat_card(cards, label, value, color)

        self.table_section("Recent Donations", donations, ["donor_name", "donor_contact", "category", "item_name", "quantity", "expiry_date", "location", "status"])

    def stat_card(self, parent, label: str, value: int, color: str) -> None:
        card = self.widget("Frame", parent, fg_color=COLORS["card"] if ctk else None, bg=COLORS["card"])
        card.pack(side="left", fill="x", expand=True, padx=8, ipady=16)
        self.widget("Label", card, text=str(value), font=("Segoe UI", 26, "bold"), text_color=color if ctk else None, fg=color, bg=COLORS["card"]).pack(anchor="w", padx=18)
        self.widget("Label", card, text=label, font=("Segoe UI", 11), text_color=COLORS["muted"] if ctk else None, fg=COLORS["muted"], bg=COLORS["card"]).pack(anchor="w", padx=18)

    def table_section(self, title: str, rows: list[dict[str, str]], columns: list[str], iid_field: str | None = None) -> None:
        frame = self.widget("Frame", self.content, fg_color=COLORS["card"] if ctk else None, bg=COLORS["card"])
        frame.pack(fill="both", expand=True, padx=40, pady=22)
        self.widget("Label", frame, text=title, font=("Segoe UI", 18, "bold"), text_color=COLORS["heading"] if ctk else None, fg=COLORS["heading"], bg=COLORS["card"]).pack(anchor="w", padx=18, pady=(14, 8))

        style = ttk.Style()
        style.theme_use("default")
        style.configure(
            "Waste2Worth.Treeview",
            background="white",
            foreground=COLORS["heading"],
            fieldbackground="white",
            borderwidth=0,
            rowheight=34,
            font=("Segoe UI", 10),
        )
        style.configure(
            "Waste2Worth.Treeview.Heading",
            background=COLORS["sidebar"],
            foreground="white",
            relief="flat",
            font=("Segoe UI", 10, "bold"),
            padding=(8, 8),
        )
        style.map("Waste2Worth.Treeview.Heading", background=[("active", COLORS["secondary"])])

        tree = ttk.Treeview(frame, columns=columns, show="headings", height=10)
        tree.configure(style="Waste2Worth.Treeview")
        tree.tag_configure("oddrow", background="#ffffff")
        tree.tag_configure("evenrow", background="#edf4ff")

        column_titles = {
            "donor_name": "Donor Name",
            "donor_contact": "Contact",
            "ngo_name": "NGO Name",
            "ngo_contact": "NGO Contact",
            "item_name": "Item",
            "donation_item": "Donation Item",
            "needed_item": "Needed Item",
            "quantity_needed": "Qty Needed",
            "expiry_date": "Expiry",
        }
        column_widths = {
            "donor_name": 150,
            "donor_contact": 125,
            "ngo_name": 150,
            "ngo_contact": 125,
            "category": 105,
            "item_name": 165,
            "donation_item": 165,
            "needed_item": 165,
            "quantity": 130,
            "quantity_needed": 105,
            "expiry_date": 110,
            "location": 150,
            "distance": 90,
            "score": 80,
            "status": 105,
        }
        for column in columns:
            tree.heading(column, text=column_titles.get(column, column.replace("_", " ").title()))
            tree.column(column, width=column_widths.get(column, 120), anchor="center", stretch=True)
        for index, row in enumerate(rows[-12:]):
            iid = row.get(iid_field, "") if iid_field else ""
            row_tag = "evenrow" if index % 2 == 0 else "oddrow"
            if iid:
                tree.insert("", "end", iid=iid, values=[row.get(column, "") for column in columns], tags=(row_tag,))
            else:
                tree.insert("", "end", iid=str(index), values=[row.get(column, "") for column in columns], tags=(row_tag,))
        tree.pack(fill="both", expand=True, padx=18, pady=(0, 18))
        return tree

    def show_add_donation(self) -> None:
        self.clear_content()
        self.page_title("Add Donation", "Register surplus items from donors.")
        self.form([
            ("Donor Name", "donor_name"),
            ("Contact Number", "donor_contact"),
            ("Category", "category", CATEGORIES),
            ("Item Name", "item_name"),
            ("Quantity", "quantity"),
            ("Expiry Date YYYY-MM-DD", "expiry_date"),
            ("Location", "location", list(LOCATIONS.keys())),
        ], self.save_donation)

    def show_add_need(self) -> None:
        self.clear_content()
        self.page_title("Add NGO Need", "Capture verified needs from NGOs.")
        self.form([
            ("NGO Name", "ngo_name"),
            ("Contact Number", "ngo_contact"),
            ("Category", "category", CATEGORIES),
            ("Item Needed", "item_name"),
            ("Quantity Needed", "quantity_needed"),
            ("Urgency", "urgency", URGENCIES),
            ("Location", "location", list(LOCATIONS.keys())),
        ], self.save_need)

    def form(self, fields, on_submit) -> None:
        frame = self.widget("Frame", self.content, fg_color=COLORS["card"] if ctk else None, bg=COLORS["card"])
        frame.pack(fill="x", padx=40, pady=12)
        values = {}

        for label, key, *options in fields:
            row = self.widget("Frame", frame, fg_color=COLORS["card"] if ctk else None, bg=COLORS["card"])
            row.pack(fill="x", padx=22, pady=10)
            self.widget("Label", row, text=label, width=190, anchor="w", font=("Segoe UI", 11), text_color=COLORS["heading"] if ctk else None, fg=COLORS["heading"], bg=COLORS["card"]).pack(side="left")
            if options and ctk:
                entry = ctk.CTkOptionMenu(row, values=options[0], width=280)
            elif options:
                entry = ttk.Combobox(row, values=options[0], width=38)
                entry.set(options[0][0])
            elif ctk:
                entry = ctk.CTkEntry(row, width=280)
            else:
                entry = tk.Entry(row, width=42)
            entry.pack(side="left", fill="x", expand=True)
            values[key] = entry

        if ctk:
            button = ctk.CTkButton(frame, text="Save", command=lambda: on_submit(values), height=42, fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"])
        else:
            button = tk.Button(frame, text="Save", command=lambda: on_submit(values), bg=COLORS["primary"], fg="white", relief="flat")
        button.pack(anchor="e", padx=22, pady=(8, 22))

    def get_value(self, widget) -> str:
        return widget.get().strip()

    def save_donation(self, fields) -> None:
        donations = read_csv(don_file)
        row = {key: self.get_value(widget) for key, widget in fields.items()}
        if not row["donor_name"] or not row["donor_contact"] or not row["item_name"] or not row["quantity"]:
            messagebox.showwarning("Missing details", "Please fill donor name, contact number, item name, and quantity.")
            return
        row = {"id": next_id(donations), **row, "status": "Available"}
        append_csv(don_file, row, don_fields)
        messagebox.showinfo("Saved", "Donation added successfully.")
        self.show_dashboard()

    def save_need(self, fields) -> None:
        needs = read_csv(need_file)
        row = {key: self.get_value(widget) for key, widget in fields.items()}
        if not row["ngo_name"] or not row["ngo_contact"] or not row["item_name"] or not row["quantity_needed"]:
            messagebox.showwarning("Missing details", "Please fill NGO name, contact number, item name, and quantity.")
            return
        row = {"id": next_id(needs), **row, "status": "Open"}
        append_csv(need_file, row, need_field)
        messagebox.showinfo("Saved", "NGO need added successfully.")
        self.show_dashboard()

    def show_matches(self) -> None:
        self.clear_content()
        self.page_title("Smart Matches", "Rank donation-to-need matches using category, urgency, expiry, and quantity.")
        actions = self.widget("Frame", self.content, fg_color=COLORS["app_bg"] if ctk else None, bg=COLORS["app_bg"])
        actions.pack(fill="x", padx=40, pady=(0, 14))

        if ctk:
            generate_button = ctk.CTkButton(actions, text="Generate Smart Matches", command=self.generate_matches, height=42, fg_color=COLORS["secondary"], hover_color=COLORS["primary_hover"])
            claim_button = ctk.CTkButton(actions, text="Claim Selected Donation", command=self.claim_selected_match, height=42, fg_color=COLORS["secondary"], hover_color=COLORS["secondary_hover"])
        else:
            generate_button = tk.Button(actions, text="Generate Smart Matches", command=self.generate_matches, bg=COLORS["primary"], fg="white", relief="flat")
            claim_button = tk.Button(actions, text="Claim Selected Donation", command=self.claim_selected_match, bg=COLORS["secondary"], fg="white", relief="flat")
        generate_button.pack(side="left")
        claim_button.pack(side="left", padx=12)

        rows = enriched_matches()
        columns = [
            "donor_name",
            "donation_item",
            "ngo_name",
            "needed_item",
            "category",
            "quantity",
            "distance",
            "score",
            "status",
        ]
        self.matches_tree = self.table_section("Match Results", rows, columns, iid_field="match_id")

    def generate_matches(self) -> None:
        donations = [row for row in read_csv(don_file) if row.get("status") == "Available"]
        needs = [row for row in read_csv(need_file) if row.get("status") == "Open"]
        matches = []
        match_id = 1

        for donation in donations:
            ranked = sorted(
                ((need, match_score(donation, need)) for need in needs if donation["category"] == need["category"]),
                key=lambda item: item[1],
                reverse=True,
            )
            if ranked:
                need, score = ranked[0]
                matches.append({
                    "match_id": str(match_id),
                    "donation_id": donation["id"],
                    "need_id": need["id"],
                    "score": str(score),
                    "status": "Suggested",
                })
                match_id += 1

        write_csv(match_file, matches, MATCH_FIELDS)

        messagebox.showinfo("Matches generated", f"Created {len(matches)} smart match suggestions.")
        self.show_matches()

    def claim_selected_match(self) -> None:
        if not hasattr(self, "matches_tree"):
            return
        selected = self.matches_tree.selection()
        if not selected:
            messagebox.showwarning("No match selected", "Please select a suggested match to claim.")
            return

        match_id = str(selected[0])
        matches = read_csv(match_file)
        match = next((row for row in matches if row.get("match_id") == match_id), None)
        if not match:
            messagebox.showerror("Match not found", "This match could not be found in the CSV file.")
            return
        if match.get("status") == "Claimed":
            messagebox.showinfo("Already claimed", "This donation has already been claimed.")
            return

        match["status"] = "Claimed"
        donations = read_csv(don_file)
        needs = read_csv(need_file)
        for donation in donations:
            if donation.get("id") == match.get("donation_id"):
                donation["status"] = "Claimed"
        for need in needs:
            if need.get("id") == match.get("need_id"):
                need["status"] = "Matched"

        write_csv(match_file, matches, MATCH_FIELDS)
        write_csv(don_file, donations, don_fields)
        write_csv(need_file, needs, need_field)
        messagebox.showinfo("Donation claimed", "The selected donation is now claimed and ready for coordination.")
        self.show_matches()

    def run(self) -> None:
        self.root.mainloop()


if __name__ == "__main__":
    Waste2WorthApp().run()
