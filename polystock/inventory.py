from collections import defaultdict
from dataclasses import dataclass, field

from .models import Item, Transaction


INWARD_TYPES = {
    "import_in",
    "repack_in",
    "excess_in",
    "adjustment_in",
    "damage_hold",
    "reclassification_in",
}


OUTWARD_TYPES = {
    "dispatch",
    "repack_source_out",
    "adjustment_out",
    "reclassification_out",
}


@dataclass
class Balance:
    item_code: str
    quantity_kg: float = 0.0
    avg_cost_per_kg: float | None = None
    value: float = 0.0
    movements: list[Transaction] = field(default_factory=list)


def canonical_quantity(transaction: Transaction) -> float:
    qty = abs(transaction.quantity_kg)
    if transaction.transaction_type in OUTWARD_TYPES:
        return -qty
    if transaction.transaction_type in INWARD_TYPES:
        return qty
    return transaction.quantity_kg


def calculate_balances(transactions: list[Transaction] | None = None) -> dict[str, Balance]:
    if transactions is None:
        transactions = (
            Transaction.query.filter_by(is_active=True)
            .order_by(Transaction.transaction_date.asc(), Transaction.id.asc())
            .all()
        )

    balances: dict[str, Balance] = {}
    for tx in transactions:
        code = tx.item_code
        balance = balances.setdefault(code, Balance(item_code=code))
        signed_qty = canonical_quantity(tx)

        if signed_qty > 0 and tx.cost_per_kg is not None:
            old_qty = max(balance.quantity_kg, 0)
            old_cost = balance.avg_cost_per_kg or 0
            new_qty = signed_qty
            total_qty = old_qty + new_qty
            if total_qty > 0:
                balance.avg_cost_per_kg = (
                    (old_qty * old_cost) + (new_qty * tx.cost_per_kg)
                ) / total_qty

        balance.quantity_kg += signed_qty
        if balance.quantity_kg <= 0 and signed_qty < 0:
            balance.value = 0
        else:
            balance.value = balance.quantity_kg * (balance.avg_cost_per_kg or 0)
        balance.movements.append(tx)

    return balances


def get_item_balance(item_code: str) -> Balance:
    return calculate_balances().get(item_code, Balance(item_code=item_code))


def dashboard_rows() -> list[dict]:
    items = Item.query.order_by(Item.code.asc()).all()
    item_map = {item.code: item for item in items}
    balances = calculate_balances()
    rows_by_base = defaultdict(
        lambda: {
            "base_code": "",
            "name": "",
            "family": "",
            "normal_code": "",
            "excess_code": "",
            "normal_kg": 0.0,
            "excess_kg": 0.0,
            "normal_avg_cost": None,
            "excess_avg_cost": None,
            "value": 0.0,
        }
    )

    for item in items:
        if item.stock_type in {"source", "hold"}:
            continue
        base = item.base_code
        row = rows_by_base[base]
        row["base_code"] = base
        row["family"] = item.material_family
        if not row["name"] or not item.is_excess:
            row["name"] = item.name.replace(" Excess", "")
        balance = balances.get(item.code, Balance(item.code))
        if item.is_excess:
            row["excess_code"] = item.code
            row["excess_kg"] += balance.quantity_kg
            row["excess_avg_cost"] = balance.avg_cost_per_kg
        else:
            row["normal_code"] = item.code
            row["normal_kg"] += balance.quantity_kg
            row["normal_avg_cost"] = balance.avg_cost_per_kg
        row["value"] += balance.value

    rows = list(rows_by_base.values())
    rows.sort(key=lambda row: row["base_code"])
    return rows


def source_lot_available_kg(lot_code: str) -> float:
    lot_transactions = Transaction.query.filter_by(
        lot_code=lot_code, item_code="PP-R-MIXED", is_active=True
    ).all()
    return sum(canonical_quantity(tx) for tx in lot_transactions)


def totals_from_rows(rows: list[dict]) -> dict:
    normal = sum(row["normal_kg"] for row in rows)
    excess = sum(row["excess_kg"] for row in rows)
    value = sum(row["value"] for row in rows)
    return {
        "normal_kg": normal,
        "excess_kg": excess,
        "physical_kg": normal + excess,
        "value": value,
    }
