import re
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from models import db, Category, Product, Enquiry
from helpers import text, whole, get_or_404

shop = Blueprint("shop", __name__)

def active():
    return Product.query.filter_by(active=True)

@shop.route("/")
def home():
    return render_template("home.html", products=active().limit(8).all(),
                           categories=Category.query.all(), choices=active().all())

@shop.route("/catalogue")
def catalogue():
    q = request.args.get("q", "").strip()
    cat = request.args.get("category", type=int)
    query = active()
    if q:
        query = query.filter(Product.name.icontains(q, autoescape=True))
    if cat:
        query = query.filter_by(category_id=cat)
    return render_template("catalogue.html", products=query.all(),
                           categories=Category.query.all(), q=q, cat=cat)

@shop.route("/product/<int:id>")
def product(id):
    p = get_or_404(Product, id)
    if not p.active:
        abort(404)
    return render_template("product.html", p=p, choices=[p])

@shop.route("/enquiry", methods=["POST"])
def enquiry():
    f = request.form
    try:
        p = db.session.get(Product, whole(f.get("product_id", ""), 1))
        mobile = text(f, "mobile", 10)
        email = text(f, "email", required=False)
        if not p or not p.active:
            raise ValueError("Choose an available product.")
        if not re.fullmatch(r"[6-9]\d{9}", mobile):
            raise ValueError("Enter a 10-digit mobile number.")
        if email and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            raise ValueError("Enter a valid email.")
        db.session.add(Enquiry(name=text(f, "name", 80), mobile=mobile, email=email, product_id=p.id,
                               quantity=whole(f.get("quantity", ""), 1),
                               message=text(f, "message", 500, False)))
        db.session.commit()
        flash("Enquiry sent. The store will contact you.", "success")
    except ValueError as e:
        flash(str(e), "danger")
    return redirect(url_for("shop.home") + "#enquiry")
