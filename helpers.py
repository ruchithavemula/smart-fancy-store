import re, uuid
from decimal import Decimal, InvalidOperation
from functools import wraps
from pathlib import Path
from flask import abort, current_app, redirect, session, url_for
from models import db, Product, StockHistory

def login_required(f):
    @wraps(f)
    def wrap(*a, **k):
        if "admin" not in session:
            return redirect(url_for("admin.login"))
        return f(*a, **k)
    return wrap

def text(form, key, limit=120, required=True):
    v = form.get(key, "").strip()
    if (required and not v) or len(v) > limit:
        raise ValueError(f"Check the {key} field.")
    return v

def whole(value, minimum=0):
    if not re.fullmatch(r"\d{1,6}", str(value).strip()) or int(value) < minimum:
        raise ValueError(f"Enter a whole number, {minimum} or more.")
    return int(value)

def money(value):
    try:
        d = Decimal(value)
    except (InvalidOperation, TypeError):
        raise ValueError("Enter a valid price.")
    if not d.is_finite() or not 0 <= d <= 1000000:
        raise ValueError("Price is out of range.")
    return d.quantize(Decimal("0.01"))

def save_image(file):
    if not file or not file.filename:
        return None
    head = file.stream.read(12)
    file.stream.seek(0)
    ext = ("png" if head.startswith(b"\x89PNG") else "jpg" if head.startswith(b"\xff\xd8\xff")
           else "webp" if head[:4] == b"RIFF" and head[8:] == b"WEBP" else None)
    if not ext:
        raise ValueError("Upload a PNG, JPG or WEBP image.")
    name = f"{uuid.uuid4().hex}.{ext}"
    file.save(Path(current_app.static_folder) / "uploads" / name)
    return name

def move_stock(product_id, change, reason):
    """Atomic update: stock can never go below zero. Caller commits."""
    rows = Product.query.filter(Product.id == product_id, Product.stock + change >= 0).update(
        {Product.stock: Product.stock + change}, synchronize_session=False)
    if not rows:
        raise ValueError("Not enough stock.")
    db.session.add(StockHistory(product_id=product_id, change=change, reason=reason))

def get_or_404(model, id):
    return db.session.get(model, id) or abort(404)
