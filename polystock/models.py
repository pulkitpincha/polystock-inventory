from datetime import datetime, timezone

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db


def utcnow():
    return datetime.now(timezone.utc)


class TimestampMixin:
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = db.Column(
        db.DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )


class User(UserMixin, TimestampMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(30), nullable=False, default="worker")
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    @property
    def is_adminish(self) -> bool:
        return self.role in {"admin", "viewer", "accountant"}


class Item(TimestampMixin, db.Model):
    __tablename__ = "items"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    name = db.Column(db.String(160), nullable=False)
    material_family = db.Column(db.String(80), nullable=False)
    grade = db.Column(db.String(80), nullable=False)
    stock_type = db.Column(db.String(30), nullable=False)
    bag_weight_kg = db.Column(db.Float, nullable=False, default=25.0)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    @property
    def base_code(self) -> str:
        return self.code[:-2] if self.code.endswith("-X") else self.code

    @property
    def is_excess(self) -> bool:
        return self.stock_type == "excess" or self.code.endswith("-X")


class Lot(TimestampMixin, db.Model):
    __tablename__ = "lots"

    id = db.Column(db.Integer, primary_key=True)
    lot_code = db.Column(db.String(80), unique=True, nullable=False, index=True)
    supplier = db.Column(db.String(160), nullable=False)
    source_material_code = db.Column(db.String(40), nullable=False)
    import_date = db.Column(db.Date, nullable=False)
    quantity_kg = db.Column(db.Float, nullable=False)
    landed_cost_per_kg = db.Column(db.Float, nullable=False)
    container_reference = db.Column(db.String(120))
    notes = db.Column(db.Text)
    created_by = db.Column(db.Integer, db.ForeignKey("users.id"))


class Transaction(TimestampMixin, db.Model):
    __tablename__ = "transactions"

    id = db.Column(db.Integer, primary_key=True)
    transaction_date = db.Column(db.Date, nullable=False, index=True)
    transaction_type = db.Column(db.String(40), nullable=False, index=True)
    item_code = db.Column(db.String(40), nullable=False, index=True)
    quantity_kg = db.Column(db.Float, nullable=False)
    unit_entered = db.Column(db.String(10), nullable=False, default="MT")
    quantity_entered = db.Column(db.Float, nullable=False)
    bags = db.Column(db.Float, nullable=False, default=0)
    cost_per_kg = db.Column(db.Float)
    lot_code = db.Column(db.String(80), index=True)
    vehicle_customer = db.Column(db.String(180))
    notes = db.Column(db.Text)
    entered_by = db.Column(db.Integer, db.ForeignKey("users.id"))
    is_active = db.Column(db.Boolean, nullable=False, default=True)


class DispatchAttemptLog(TimestampMixin, db.Model):
    __tablename__ = "dispatch_attempt_logs"

    id = db.Column(db.Integer, primary_key=True)
    item_code = db.Column(db.String(40), nullable=False, index=True)
    requested_quantity_kg = db.Column(db.Float, nullable=False)
    available_quantity_kg = db.Column(db.Float, nullable=False)
    unit_entered = db.Column(db.String(10), nullable=False)
    quantity_entered = db.Column(db.Float, nullable=False)
    vehicle_customer = db.Column(db.String(180))
    reason = db.Column(db.String(255), nullable=False)
    entered_by = db.Column(db.Integer, db.ForeignKey("users.id"))


class Setting(TimestampMixin, db.Model):
    __tablename__ = "settings"

    key = db.Column(db.String(80), primary_key=True)
    value = db.Column(db.String(255), nullable=False)
