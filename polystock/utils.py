from datetime import date, datetime


def parse_date(value: str | None, fallback: date | None = None) -> date:
    if not value:
        return fallback or date.today()
    return datetime.strptime(value, "%Y-%m-%d").date()


def to_float(value, default=0.0) -> float:
    try:
        if value is None or value == "":
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def kg_from_entered(quantity: float, unit: str, bag_weight_kg: float = 25.0) -> float:
    return quantity * 1000 if unit == "MT" else quantity * bag_weight_kg


def entered_from_kg(quantity_kg: float, unit: str, bag_weight_kg: float = 25.0) -> float:
    return quantity_kg / 1000 if unit == "MT" else quantity_kg / bag_weight_kg


def bags_from_kg(quantity_kg: float, bag_weight_kg: float = 25.0) -> float:
    if bag_weight_kg <= 0:
        return 0
    return quantity_kg / bag_weight_kg


def mt(quantity_kg: float) -> float:
    return quantity_kg / 1000


def format_mt(quantity_kg: float) -> str:
    return f"{mt(quantity_kg):,.2f} MT"


def format_bags(quantity_kg: float, bag_weight_kg: float = 25.0) -> str:
    bags = bags_from_kg(quantity_kg, bag_weight_kg)
    return f"{bags:,.0f} bags"


def format_money(value: float) -> str:
    abs_value = abs(value)
    if abs_value >= 100000:
        return f"Rs {value / 100000:.2f}L"
    return f"Rs {value:,.0f}"


def format_cost(value: float | None) -> str:
    if value is None:
        return "-"
    return f"Rs {value:,.2f}/kg".replace(".00", "")
