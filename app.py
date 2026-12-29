import os
import click
from flask import Flask, render_template
from flask_wtf import CSRFProtect
from werkzeug.security import generate_password_hash
from config import Config
from models import db, Admin, Category, Product, StockHistory
from shop import shop
from admin import admin

def create_app(overrides=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    app.config.update(overrides or {})
    if not app.config["SECRET_KEY"]:
        raise RuntimeError("Set SECRET_KEY in the .env file.")
    db.init_app(app)
    CSRFProtect(app)
    app.register_blueprint(shop)
    app.register_blueprint(admin)
    for code in (400, 404, 413, 500):
        app.register_error_handler(code, lambda e: (render_template("error.html", e=e), getattr(e, "code", 500)))

    @app.cli.command("init-db")
    def init_db():
        db.create_all()
        click.echo("Database ready.")

    @app.cli.command("create-admin")
    def create_admin():
        user, password = os.getenv("ADMIN_USERNAME"), os.getenv("ADMIN_PASSWORD", "")
        if not user or len(password) < 8:
            raise click.ClickException("Set ADMIN_USERNAME and ADMIN_PASSWORD (8+ characters) in .env")
        row = Admin.query.filter_by(username=user).first() or Admin(username=user)
        row.password_hash = generate_password_hash(password)
        db.session.add(row)
        db.session.commit()
        click.echo("Admin saved.")

    @app.cli.command("seed")
    def seed():
        if Category.query.first():
            return click.echo("Data already exists; nothing added.")
        data = {"Bangles": ["Glass bangle set", "Bridal bangles", "Metal kada"],
                "Jewellery": ["Jhumka earrings", "Pearl necklace", "Anklet pair"],
                "Cosmetics": ["Matte lipstick", "Kajal pencil", "Nail polish"],
                "Hair accessories": ["Hair clips", "Scrunchie pack", "Hair band"],
                "Bags": ["Ladies handbag", "Coin purse", "Sling bag"],
                "Gifts and toys": ["Photo frame", "Soft toy", "Gift box"]}
        n = 0
        for cname, names in data.items():
            c = Category(name=cname)
            for name in names:
                p = Product(name=f"{name} (Demo)", description="Demo data. Replace with real details.",
                            category=c, price=40 + n * 25, stock=3 if n % 5 == 0 else 20 + n)
                db.session.add(p)
                db.session.add(StockHistory(product=p, change=p.stock, reason="Demo opening stock"))
                n += 1
        db.session.commit()
        click.echo(f"Added {n} demo products.")

    return app
