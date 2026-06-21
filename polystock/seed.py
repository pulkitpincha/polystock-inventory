from .extensions import db
from .models import Item, Setting, User


ITEMS = [
    ("PP-R-NAT", "PP Repro Natural", "PP", "Natural", "normal", 25),
    ("PP-R-YLW", "PP Repro Yellowish", "PP", "Yellowish", "normal", 25),
    ("PP-R-BLK", "PP Repro Black", "PP", "Black", "normal", 25),
    ("PP-R-WHT", "PP Repro White", "PP", "White", "normal", 25),
    ("PP-R-NAT-X", "PP Repro Natural Excess", "PP", "Natural", "excess", 25),
    ("PP-R-YLW-X", "PP Repro Yellowish Excess", "PP", "Yellowish", "excess", 25),
    ("PP-R-BLK-X", "PP Repro Black Excess", "PP", "Black", "excess", 25),
    ("PP-R-WHT-X", "PP Repro White Excess", "PP", "White", "excess", 25),
    ("PP-R-MIXED", "PP Repro Mixed", "PP", "Mixed", "source", 25),
    ("HDPE-OFF", "HDPE Off-grade", "HDPE", "Off-grade", "normal", 25),
    ("LDPE-R", "LDPE Reprocessed", "LDPE", "Reprocessed", "normal", 25),
    ("PP-PRIME", "PP Prime", "PP", "Prime", "normal", 25),
    ("DAMAGE-HOLD", "Damaged / Hold Material", "Mixed", "Hold", "hold", 25),
]


USERS = [
    ("Admin User", "admin", "admin123", "admin"),
    ("Warehouse Worker", "worker", "worker123", "worker"),
    ("Viewer", "viewer", "viewer123", "viewer"),
    ("Accountant", "accountant", "accountant123", "accountant"),
]


SETTINGS = {
    "allow_negative_stock": "false",
    "require_vehicle_customer": "false",
    "default_bag_weight_kg": "25",
    "currency": "INR",
    "warehouse_name": "Main Warehouse",
}


def seed_defaults() -> None:
    changed = False

    for name, username, password, role in USERS:
        if not User.query.filter_by(username=username).first():
            user = User(name=name, username=username, role=role)
            user.set_password(password)
            db.session.add(user)
            changed = True

    for code, name, family, grade, stock_type, bag_weight in ITEMS:
        if not Item.query.filter_by(code=code).first():
            db.session.add(
                Item(
                    code=code,
                    name=name,
                    material_family=family,
                    grade=grade,
                    stock_type=stock_type,
                    bag_weight_kg=bag_weight,
                )
            )
            changed = True

    for key, value in SETTINGS.items():
        if not db.session.get(Setting, key):
            db.session.add(Setting(key=key, value=value))
            changed = True

    if changed:
        db.session.commit()
