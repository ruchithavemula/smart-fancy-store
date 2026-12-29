from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
Money = db.Numeric(10, 2)

class Admin(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)

class Category(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False)
    products = db.relationship("Product", backref="category")

class Product(db.Model):
    __table_args__ = (db.CheckConstraint("price >= 0"), db.CheckConstraint("stock >= 0"),
                      db.CheckConstraint("reorder_level >= 0"))
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, default="")
    category_id = db.Column(db.ForeignKey("category.id"), nullable=False)
    price = db.Column(Money, nullable=False)
    stock = db.Column(db.Integer, nullable=False, default=0)
    reorder_level = db.Column(db.Integer, nullable=False, default=5)
    active = db.Column(db.Boolean, nullable=False, default=True)
    image = db.Column(db.String(100))

class Enquiry(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    mobile = db.Column(db.String(10), nullable=False)
    email = db.Column(db.String(120))
    product_id = db.Column(db.ForeignKey("product.id"), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    message = db.Column(db.Text)
    status = db.Column(db.String(10), nullable=False, default="New")
    created = db.Column(db.DateTime, default=datetime.now)
    product = db.relationship("Product")

class Sale(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    invoice = db.Column(db.String(30), unique=True, nullable=False)
    total = db.Column(Money, nullable=False)
    created = db.Column(db.DateTime, default=datetime.now)
    items = db.relationship("SaleItem", backref="sale", cascade="all, delete-orphan")

class SaleItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sale_id = db.Column(db.ForeignKey("sale.id"), nullable=False)
    product_id = db.Column(db.ForeignKey("product.id"), nullable=False)
    name = db.Column(db.String(120), nullable=False)
    price = db.Column(Money, nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    product = db.relationship("Product")

class StockHistory(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.ForeignKey("product.id"), nullable=False)
    change = db.Column(db.Integer, nullable=False)
    reason = db.Column(db.String(100), nullable=False)
    created = db.Column(db.DateTime, default=datetime.now)
    product = db.relationship("Product")
