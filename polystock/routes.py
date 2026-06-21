from datetime import date
from io import BytesIO

from flask import (
    Blueprint,
    abort,
    flash,
    redirect,
    render_template,
    request,
    send_file,
    url_for,
)
from flask_login import current_user, login_required
from openpyxl import Workbook

from .extensions import db
from .inventory import (
    calculate_balances,
    dashboard_rows,
    get_item_balance,
    source_lot_available_kg,
    totals_from_rows,
)
from .models import DispatchAttemptLog, Item, Lot, Transaction
from .utils import bags_from_kg, kg_from_entered, parse_date, to_float


main_bp = Blueprint("main", __name__)


def admin_required(write: bool = False):
    if current_user.role == "worker":
        abort(403)
    if write and current_user.role not in {"admin"}:
        abort(403)


def active_items(include_source=False):
    query = Item.query.filter_by(is_active=True)
    if not include_source:
        query = query.filter(Item.stock_type.in_(("normal", "excess")))
    return query.order_by(Item.material_family.asc(), Item.grade.asc(), Item.code.asc()).all()


def normal_materials():
    return (
        Item.query.filter_by(is_active=True)
        .filter(Item.stock_type == "normal")
        .order_by(Item.material_family.asc(), Item.grade.asc())
        .all()
    )


def item_or_404(code):
    return Item.query.filter_by(code=code, is_active=True).first_or_404()


@main_bp.context_processor
def template_helpers():
    from .utils import format_bags, format_cost, format_money, format_mt

    return dict(
        format_bags=format_bags,
        format_cost=format_cost,
        format_money=format_money,
        format_mt=format_mt,
        today=date.today,
    )


@main_bp.route("/dispatch", methods=["GET", "POST"])
@login_required
def dispatch():
    if current_user.role != "worker" and request.args.get("admin") != "1":
        if current_user.role != "admin":
            abort(403)

    balances = calculate_balances()
    materials = normal_materials()
    selected_code = request.form.get("material_code") or request.args.get("material")
    stock_type = request.form.get("stock_type", "normal")
    quantity = to_float(request.form.get("quantity"))
    unit = request.form.get("unit", "MT")
    vehicle_customer = request.form.get("vehicle_customer", "").strip()

    selected_item = None
    requested_item_code = None
    requested_item = None
    requested_kg = 0
    available_kg = 0
    stock_after_kg = 0

    if selected_code:
        selected_item = item_or_404(selected_code)
        requested_item_code = (
            f"{selected_item.code}-X" if stock_type == "excess" else selected_item.code
        )
        requested_item = item_or_404(requested_item_code)
        requested_kg = kg_from_entered(quantity, unit, requested_item.bag_weight_kg)
        available_kg = balances.get(requested_item_code, None).quantity_kg if balances.get(requested_item_code) else 0
        stock_after_kg = available_kg - requested_kg

    if request.method == "POST":
        action = request.form.get("action")
        if not selected_item or not requested_item:
            flash("Select a material.", "danger")
        elif quantity <= 0:
            flash("Enter a quantity greater than zero.", "danger")
        elif action == "review":
            if requested_kg > available_kg:
                db.session.add(
                    DispatchAttemptLog(
                        item_code=requested_item_code,
                        requested_quantity_kg=requested_kg,
                        available_quantity_kg=available_kg,
                        unit_entered=unit,
                        quantity_entered=quantity,
                        vehicle_customer=vehicle_customer,
                        reason="Insufficient stock",
                        entered_by=current_user.id,
                    )
                )
                db.session.commit()
                flash("Dispatch blocked: requested quantity exceeds available stock. The attempt was logged.", "danger")
            else:
                return render_template(
                    "dispatch/review.html",
                    selected_item=selected_item,
                    requested_item=requested_item,
                    stock_type=stock_type,
                    quantity=quantity,
                    unit=unit,
                    requested_kg=requested_kg,
                    available_kg=available_kg,
                    stock_after_kg=stock_after_kg,
                    vehicle_customer=vehicle_customer,
                )
        elif action == "confirm":
            if requested_kg > available_kg:
                db.session.add(
                    DispatchAttemptLog(
                        item_code=requested_item_code,
                        requested_quantity_kg=requested_kg,
                        available_quantity_kg=available_kg,
                        unit_entered=unit,
                        quantity_entered=quantity,
                        vehicle_customer=vehicle_customer,
                        reason="Insufficient stock on confirmation",
                        entered_by=current_user.id,
                    )
                )
                db.session.commit()
                flash("Dispatch blocked: stock changed before confirmation. The attempt was logged.", "danger")
            else:
                tx = Transaction(
                    transaction_date=date.today(),
                    transaction_type="dispatch",
                    item_code=requested_item_code,
                    quantity_kg=-requested_kg,
                    unit_entered=unit,
                    quantity_entered=quantity,
                    bags=bags_from_kg(requested_kg, requested_item.bag_weight_kg),
                    vehicle_customer=vehicle_customer,
                    entered_by=current_user.id,
                )
                db.session.add(tx)
                db.session.commit()
                return redirect(url_for("main.dispatch_success", tx_id=tx.id))

    return render_template(
        "dispatch/form.html",
        materials=materials,
        balances=balances,
        selected_code=selected_code,
        stock_type=stock_type,
        quantity=quantity if quantity else "",
        unit=unit,
        vehicle_customer=vehicle_customer,
        available_kg=available_kg,
        stock_after_kg=stock_after_kg,
    )


@main_bp.route("/dispatch/success/<int:tx_id>")
@login_required
def dispatch_success(tx_id):
    tx = Transaction.query.get_or_404(tx_id)
    return render_template("dispatch/success.html", tx=tx, item=item_or_404(tx.item_code))


@main_bp.route("/dispatch/today")
@login_required
def dispatch_today():
    rows = (
        Transaction.query.filter_by(transaction_type="dispatch", is_active=True)
        .filter(Transaction.transaction_date == date.today())
        .order_by(Transaction.id.desc())
        .all()
    )
    return render_template("dispatch/today.html", rows=rows)


@main_bp.route("/dashboard")
@login_required
def dashboard():
    admin_required()
    rows = dashboard_rows()
    totals = totals_from_rows(rows)
    recent = (
        Transaction.query.filter_by(transaction_type="dispatch", is_active=True)
        .order_by(Transaction.transaction_date.desc(), Transaction.id.desc())
        .limit(6)
        .all()
    )
    return render_template("dashboard.html", rows=rows, totals=totals, recent=recent)


@main_bp.route("/inventory/<item_code>")
@login_required
def item_detail(item_code):
    admin_required()
    item = item_or_404(item_code)
    excess_item = Item.query.filter_by(code=f"{item.base_code}-X", is_active=True).first()
    normal_balance = get_item_balance(item.base_code)
    excess_balance = get_item_balance(excess_item.code) if excess_item else None
    movements = (
        Transaction.query.filter(Transaction.item_code.in_([item.base_code, f"{item.base_code}-X"]))
        .filter_by(is_active=True)
        .order_by(Transaction.transaction_date.desc(), Transaction.id.desc())
        .all()
    )
    return render_template(
        "item_detail.html",
        item=item,
        excess_item=excess_item,
        normal_balance=normal_balance,
        excess_balance=excess_balance,
        movements=movements,
    )


@main_bp.route("/admin/imports/new", methods=["GET", "POST"])
@login_required
def import_new():
    admin_required(write=request.method == "POST")
    if request.method == "POST":
        import_date = parse_date(request.form.get("import_date"))
        supplier = request.form.get("supplier", "").strip()
        material_code = request.form.get("material_code", "PP-R-MIXED")
        quantity = to_float(request.form.get("quantity"))
        unit = request.form.get("unit", "MT")
        cost = to_float(request.form.get("cost_per_kg"))
        lot_code = request.form.get("lot_code", "").strip()
        notes = request.form.get("notes", "").strip()
        item = item_or_404(material_code)
        quantity_kg = kg_from_entered(quantity, unit, item.bag_weight_kg)

        if not supplier or not lot_code or quantity_kg <= 0 or cost <= 0:
            flash("Supplier, lot code, positive quantity, and cost are required.", "danger")
        elif Lot.query.filter_by(lot_code=lot_code).first():
            flash("Lot code already exists.", "danger")
        else:
            lot = Lot(
                lot_code=lot_code,
                supplier=supplier,
                source_material_code=material_code,
                import_date=import_date,
                quantity_kg=quantity_kg,
                landed_cost_per_kg=cost,
                container_reference=lot_code,
                notes=notes,
                created_by=current_user.id,
            )
            tx = Transaction(
                transaction_date=import_date,
                transaction_type="import_in",
                item_code=material_code,
                quantity_kg=quantity_kg,
                unit_entered=unit,
                quantity_entered=quantity,
                bags=bags_from_kg(quantity_kg, item.bag_weight_kg),
                cost_per_kg=cost,
                lot_code=lot_code,
                notes=notes,
                entered_by=current_user.id,
            )
            db.session.add_all([lot, tx])
            db.session.commit()
            if request.form.get("next") == "repack":
                return redirect(url_for("main.repacking_new", lot=lot_code))
            flash("Import saved.", "success")
            return redirect(url_for("main.dashboard"))

    return render_template("admin/import_new.html", source_items=active_items(include_source=True))


@main_bp.route("/admin/repacking/new", methods=["GET", "POST"])
@login_required
def repacking_new():
    admin_required(write=request.method == "POST")
    lots = Lot.query.order_by(Lot.import_date.desc(), Lot.id.desc()).all()
    selected_lot_code = request.values.get("lot") or (lots[0].lot_code if lots else "")
    selected_lot = Lot.query.filter_by(lot_code=selected_lot_code).first() if selected_lot_code else None
    output_items = Item.query.filter(Item.code.in_(["PP-R-NAT", "PP-R-YLW", "PP-R-BLK", "PP-R-WHT"])).order_by(Item.code).all()
    excess_items = Item.query.filter(Item.code.in_(["PP-R-NAT-X", "PP-R-YLW-X", "PP-R-BLK-X", "PP-R-WHT-X"])).order_by(Item.code).all()

    if request.method == "POST" and selected_lot:
        tx_date = parse_date(request.form.get("transaction_date"))
        input_qty = to_float(request.form.get("input_qty"))
        input_unit = request.form.get("input_unit", "MT")
        source_item = item_or_404(selected_lot.source_material_code)
        input_kg = kg_from_entered(input_qty, input_unit, source_item.bag_weight_kg)
        outputs = []
        total_output_kg = 0

        for item in output_items + excess_items:
            qty = to_float(request.form.get(f"qty_{item.code}"))
            if qty > 0:
                qty_kg = qty * 1000
                total_output_kg += qty_kg
                tx_type = "excess_in" if item.is_excess else "repack_in"
                outputs.append((item, qty, qty_kg, tx_type))

        damage_qty = to_float(request.form.get("damage_qty"))
        damage_kg = damage_qty * 1000

        if input_kg <= 0:
            flash("Input quantity must be greater than zero.", "danger")
        elif input_kg > source_lot_available_kg(selected_lot.lot_code):
            flash("Input quantity exceeds available source lot stock.", "danger")
        elif not outputs and damage_kg <= 0:
            flash("Enter at least one output or damage quantity.", "danger")
        else:
            transactions = [
                Transaction(
                    transaction_date=tx_date,
                    transaction_type="repack_source_out",
                    item_code=selected_lot.source_material_code,
                    quantity_kg=-input_kg,
                    unit_entered=input_unit,
                    quantity_entered=input_qty,
                    bags=bags_from_kg(input_kg, source_item.bag_weight_kg),
                    cost_per_kg=selected_lot.landed_cost_per_kg,
                    lot_code=selected_lot.lot_code,
                    notes=request.form.get("notes", ""),
                    entered_by=current_user.id,
                )
            ]
            for item, qty, qty_kg, tx_type in outputs:
                transactions.append(
                    Transaction(
                        transaction_date=tx_date,
                        transaction_type=tx_type,
                        item_code=item.code,
                        quantity_kg=qty_kg,
                        unit_entered="MT",
                        quantity_entered=qty,
                        bags=bags_from_kg(qty_kg, item.bag_weight_kg),
                        cost_per_kg=selected_lot.landed_cost_per_kg,
                        lot_code=selected_lot.lot_code,
                        notes=request.form.get("notes", ""),
                        entered_by=current_user.id,
                    )
                )
            if damage_kg > 0:
                damage = item_or_404("DAMAGE-HOLD")
                transactions.append(
                    Transaction(
                        transaction_date=tx_date,
                        transaction_type="damage_hold",
                        item_code="DAMAGE-HOLD",
                        quantity_kg=damage_kg,
                        unit_entered="MT",
                        quantity_entered=damage_qty,
                        bags=bags_from_kg(damage_kg, damage.bag_weight_kg),
                        cost_per_kg=selected_lot.landed_cost_per_kg,
                        lot_code=selected_lot.lot_code,
                        notes=request.form.get("notes", ""),
                        entered_by=current_user.id,
                    )
                )
            db.session.add_all(transactions)
            db.session.commit()
            flash("Repacking saved.", "success")
            return redirect(url_for("main.dashboard"))

    return render_template(
        "admin/repacking_new.html",
        lots=lots,
        selected_lot=selected_lot,
        output_items=output_items,
        excess_items=excess_items,
    )


@main_bp.route("/admin/transactions", methods=["GET", "POST"])
@login_required
def transactions():
    admin_required(write=request.method == "POST")
    items = active_items(include_source=True)
    if request.method == "POST":
        action = request.form.get("action")
        selected_ids = [int(v) for v in request.form.getlist("selected") if v.isdigit()]
        if action == "delete" and selected_ids:
            Transaction.query.filter(Transaction.id.in_(selected_ids)).update(
                {"is_active": False}, synchronize_session=False
            )
            db.session.commit()
            flash("Selected transactions deleted.", "success")
            return redirect(url_for("main.transactions"))
        if action == "add":
            item = item_or_404(request.form.get("new_item_code"))
            qty = to_float(request.form.get("new_quantity"))
            unit = request.form.get("new_unit", "MT")
            tx_type = request.form.get("new_transaction_type", "adjustment_in")
            kg = kg_from_entered(abs(qty), unit, item.bag_weight_kg)
            if tx_type in {"dispatch", "adjustment_out", "repack_source_out", "reclassification_out"}:
                kg = -kg
            tx = Transaction(
                transaction_date=parse_date(request.form.get("new_date")),
                transaction_type=tx_type,
                item_code=item.code,
                quantity_kg=kg,
                unit_entered=unit,
                quantity_entered=abs(qty),
                bags=bags_from_kg(abs(kg), item.bag_weight_kg),
                cost_per_kg=to_float(request.form.get("new_cost"), None),
                lot_code=request.form.get("new_lot", "").strip(),
                vehicle_customer=request.form.get("new_vehicle_customer", "").strip(),
                notes=request.form.get("new_notes", "").strip(),
                entered_by=current_user.id,
            )
            db.session.add(tx)
            db.session.commit()
            flash("Transaction added.", "success")
            return redirect(url_for("main.transactions"))
        if action == "save":
            for tx in Transaction.query.all():
                if f"date_{tx.id}" not in request.form:
                    continue
                item = item_or_404(request.form.get(f"item_{tx.id}"))
                tx.transaction_date = parse_date(request.form.get(f"date_{tx.id}"), tx.transaction_date)
                tx.transaction_type = request.form.get(f"type_{tx.id}")
                tx.item_code = item.code
                tx.unit_entered = request.form.get(f"unit_{tx.id}")
                tx.quantity_entered = abs(to_float(request.form.get(f"qty_{tx.id}")))
                signed = kg_from_entered(tx.quantity_entered, tx.unit_entered, item.bag_weight_kg)
                if tx.transaction_type in {"dispatch", "adjustment_out", "repack_source_out", "reclassification_out"}:
                    signed = -signed
                tx.quantity_kg = signed
                tx.bags = bags_from_kg(abs(signed), item.bag_weight_kg)
                cost_raw = request.form.get(f"cost_{tx.id}")
                tx.cost_per_kg = to_float(cost_raw, None) if cost_raw else None
                tx.vehicle_customer = request.form.get(f"vehicle_{tx.id}", "").strip()
                tx.notes = request.form.get(f"notes_{tx.id}", "").strip()
            db.session.commit()
            flash("Changes saved.", "success")
            return redirect(url_for("main.transactions"))

    query = Transaction.query.filter_by(is_active=True)
    item_filter = request.args.get("item")
    type_filter = request.args.get("type")
    search = request.args.get("search", "").strip()
    if item_filter:
        query = query.filter_by(item_code=item_filter)
    if type_filter:
        query = query.filter_by(transaction_type=type_filter)
    if search:
        query = query.filter(Transaction.vehicle_customer.ilike(f"%{search}%"))
    rows = query.order_by(Transaction.transaction_date.desc(), Transaction.id.desc()).all()
    return render_template("admin/transactions.html", rows=rows, items=items)


@main_bp.route("/admin/items", methods=["GET", "POST"])
@login_required
def items():
    admin_required(write=request.method == "POST")
    if request.method == "POST":
        code = request.form.get("code", "").strip().upper()
        existing = Item.query.filter_by(code=code).first()
        if request.form.get("id"):
            item = Item.query.get_or_404(int(request.form["id"]))
        elif existing:
            flash("Item code already exists.", "danger")
            return redirect(url_for("main.items"))
        else:
            item = Item(code=code)
            db.session.add(item)
        item.name = request.form.get("name", "").strip()
        item.material_family = request.form.get("material_family", "").strip()
        item.grade = request.form.get("grade", "").strip()
        item.stock_type = request.form.get("stock_type", "normal")
        item.bag_weight_kg = to_float(request.form.get("bag_weight_kg"), 25)
        item.is_active = request.form.get("is_active") == "on"
        db.session.commit()
        flash("Item saved.", "success")
        return redirect(url_for("main.items"))
    rows = Item.query.order_by(Item.code).all()
    return render_template("admin/items.html", rows=rows)


@main_bp.route("/reports")
@login_required
def reports():
    admin_required()
    report = request.args.get("report", "closing")
    rows = dashboard_rows()
    totals = totals_from_rows(rows)
    dispatches = (
        Transaction.query.filter_by(transaction_type="dispatch", is_active=True)
        .order_by(Transaction.transaction_date.desc(), Transaction.id.desc())
        .limit(100)
        .all()
    )
    imports = (
        Transaction.query.filter_by(transaction_type="import_in", is_active=True)
        .order_by(Transaction.transaction_date.desc(), Transaction.id.desc())
        .limit(100)
        .all()
    )
    return render_template(
        "reports.html",
        report=report,
        rows=rows,
        totals=totals,
        dispatches=dispatches,
        imports=imports,
    )


@main_bp.route("/export/closing-stock.xlsx")
@login_required
def export_closing_stock():
    admin_required()
    rows = dashboard_rows()
    wb = Workbook()
    ws = wb.active
    ws.title = "Closing Stock"
    ws.append(["Item Code", "Normal MT", "Excess MT", "Total MT", "Avg Cost", "Stock Value"])
    for row in rows:
        total_kg = row["normal_kg"] + row["excess_kg"]
        avg = row["normal_avg_cost"] or row["excess_avg_cost"] or 0
        ws.append(
            [
                row["base_code"],
                row["normal_kg"] / 1000,
                row["excess_kg"] / 1000,
                total_kg / 1000,
                avg,
                row["value"],
            ]
        )
    bio = BytesIO()
    wb.save(bio)
    bio.seek(0)
    return send_file(
        bio,
        as_attachment=True,
        download_name="closing-stock.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
