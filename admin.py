import csv, io, uuid
from datetime import datetime
from flask import Blueprint, Response, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash
from models import db, Admin, Category, Product, Enquiry, Sale, SaleItem, StockHistory
from helpers import login_required, text, whole, money, save_image, move_stock, get_or_404

admin = Blueprint("admin", __name__, url_prefix="/admin")

def attempt(action, message):
    try:
        action()
        db.session.commit()
        flash(message, "success")
    except ValueError as e:
        db.session.rollback()
        flash(str(e), "danger")

@admin.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = Admin.query.filter_by(username=request.form.get("username", "")).first()
        if user and check_password_hash(user.password_hash, request.form.get("password", "")):
            session.clear()
            session["admin"] = user.id
            return redirect(url_for("admin.dashboard"))
        flash("Wrong username or password.", "danger")
    return render_template("admin/login.html")

@admin.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("shop.home"))

def monthly():
    totals = {}
    for s in Sale.query.order_by(Sale.created):
        key = s.created.strftime("%Y-%m")
        totals[key] = totals.get(key, 0) + float(s.total)
    return totals

def low_stock():
    return Product.query.filter(Product.active, Product.stock <= Product.reorder_level).all()

@admin.route("/")
@login_required
def dashboard():
    stats = {"Products": Product.query.count(), "Categories": Category.query.count(),
             "Stock units": db.session.query(db.func.sum(Product.stock)).scalar() or 0,
             "Low stock": len(low_stock()), "Enquiries": Enquiry.query.count(),
             "Revenue (₹)": db.session.query(db.func.sum(Sale.total)).scalar() or 0}
    return render_template("admin/dashboard.html", stats=stats, low=low_stock(), months=monthly(),
                           sales=Sale.query.order_by(Sale.id.desc()).limit(10).all())

@admin.route("/products")
@login_required
def products():
    return render_template("admin/products.html", products=Product.query.all())

@admin.route("/products/new", methods=["GET", "POST"])
@admin.route("/products/<int:id>", methods=["GET", "POST"])
@login_required
def product_form(id=None):
    p = get_or_404(Product, id) if id else None
    if request.method == "POST":
        f = request.form
        try:
            data = dict(name=text(f, "name"), description=text(f, "description", 1000, False),
                        category_id=get_or_404(Category, whole(f.get("category_id", ""), 1)).id,
                        price=money(f.get("price")), reorder_level=whole(f.get("reorder_level", "")),
                        active="active" in f)
            opening = None if p else whole(f.get("stock", ""))
            image = save_image(request.files.get("image"))
            if image:
                data["image"] = image
            if p:
                for key, value in data.items():
                    setattr(p, key, value)
            else:
                new = Product(stock=opening, **data)
                db.session.add(new)
                db.session.flush()
                db.session.add(StockHistory(product_id=new.id, change=opening, reason="Opening stock"))
            db.session.commit()
            flash("Product saved.", "success")
            return redirect(url_for("admin.products"))
        except ValueError as e:
            db.session.rollback()
            flash(str(e), "danger")
    return render_template("admin/product_form.html", p=p, categories=Category.query.all())

@admin.route("/products/<int:id>/delete", methods=["POST"])
@login_required
def product_delete(id):
    p = get_or_404(Product, id)
    def action():
        if SaleItem.query.filter_by(product_id=id).first() or Enquiry.query.filter_by(product_id=id).first():
            p.active = False
        else:
            StockHistory.query.filter_by(product_id=id).delete()
            db.session.delete(p)
    attempt(action, "Product removed (kept as inactive if it has history).")
    return redirect(url_for("admin.products"))

@admin.route("/categories", methods=["GET", "POST"])
@login_required
def categories():
    if request.method == "POST":
        def action():
            f = request.form
            id = f.get("id", type=int)
            c = get_or_404(Category, id) if id else None
            if f.get("delete"):
                if c.products:
                    raise ValueError("Move or delete its products first.")
                db.session.delete(c)
                return
            name = text(f, "name", 80)
            other = Category.query.filter(db.func.lower(Category.name) == name.lower()).first()
            if other and other != c:
                raise ValueError("That category already exists.")
            if c:
                c.name = name
            else:
                db.session.add(Category(name=name))
        attempt(action, "Categories updated.")
        return redirect(url_for("admin.categories"))
    return render_template("admin/categories.html", categories=Category.query.all())

@admin.route("/inventory", methods=["GET", "POST"])
@login_required
def inventory():
    if request.method == "POST":
        def action():
            f = request.form
            sign = -1 if f.get("direction") == "decrease" else 1
            move_stock(whole(f.get("product_id", ""), 1), sign * whole(f.get("quantity", ""), 1),
                       text(f, "reason", 100))
        attempt(action, "Stock updated.")
        return redirect(url_for("admin.inventory"))
    return render_template("admin/inventory.html", products=Product.query.all(),
                           history=StockHistory.query.order_by(StockHistory.id.desc()).limit(50).all())

@admin.route("/enquiries", methods=["GET", "POST"])
@login_required
def enquiries():
    if request.method == "POST":
        e = get_or_404(Enquiry, request.form.get("id", type=int))
        def action():
            status = request.form.get("status")
            if request.form.get("delete"):
                db.session.delete(e)
            elif status in ("New", "Contacted", "Completed"):
                e.status = status
            else:
                raise ValueError("Unknown status.")
        attempt(action, "Enquiry updated.")
        return redirect(url_for("admin.enquiries"))
    return render_template("admin/enquiries.html", enquiries=Enquiry.query.order_by(Enquiry.id.desc()).all())

@admin.route("/sales/new", methods=["GET", "POST"])
@login_required
def new_sale():
    if request.method == "POST":
        try:
            wanted = {}
            for pid, qty in zip(request.form.getlist("product_id"), request.form.getlist("quantity")):
                pid = whole(pid, 1)
                wanted[pid] = wanted.get(pid, 0) + whole(qty, 1)
            if not wanted:
                raise ValueError("Add at least one product.")
            sale = Sale(invoice=f"SVA-{datetime.now():%Y%m%d}-{uuid.uuid4().hex[:8].upper()}", total=0)
            for pid, qty in wanted.items():
                p = get_or_404(Product, pid)
                if not p.active:
                    raise ValueError(f"{p.name} is inactive.")
                move_stock(pid, -qty, f"Sale {sale.invoice}")
                sale.items.append(SaleItem(product_id=pid, name=p.name, price=p.price, quantity=qty))
                sale.total += p.price * qty
            db.session.add(sale)
            db.session.commit()
            return redirect(url_for("admin.invoice", id=sale.id))
        except ValueError as e:
            db.session.rollback()
            flash(str(e), "danger")
    return render_template("admin/new_sale.html",
                           products=Product.query.filter(Product.active, Product.stock > 0).all())

@admin.route("/sales/<int:id>")
@login_required
def invoice(id):
    return render_template("admin/invoice.html", sale=get_or_404(Sale, id))

@admin.route("/reports")
@login_required
def reports():
    sales = Sale.query.order_by(Sale.id.desc()).all()
    return render_template("admin/reports.html", sales=sales, months=monthly(), low=low_stock(),
                           total=sum(s.total for s in sales))

@admin.route("/reports.csv")
@login_required
def export():
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["Invoice", "Date", "Total"])
    for s in Sale.query.all():
        w.writerow([s.invoice, s.created.strftime("%Y-%m-%d %H:%M"), s.total])
    return Response(out.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=sales.csv"})
