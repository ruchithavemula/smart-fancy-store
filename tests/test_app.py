import pytest
from werkzeug.security import generate_password_hash
from app import create_app
from models import db, Admin, Category, Product, Enquiry, Sale

@pytest.fixture
def client(tmp_path):
    app = create_app({"TESTING": True, "SECRET_KEY": "test", "WTF_CSRF_ENABLED": False,
                      "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path/'t.db'}"})
    with app.app_context():
        db.create_all()
        db.session.add(Admin(username="a", password_hash=generate_password_hash("password123")))
        db.session.add(Product(name="Bangle", category=Category(name="Bangles"), price=50, stock=10))
        db.session.commit()
        yield app.test_client()

def login(c):
    return c.post("/admin/login", data={"username": "a", "password": "password123"})

def test_public_pages(client):
    assert client.get("/").status_code == 200
    assert client.get("/catalogue?q=Bang").status_code == 200

def test_login_and_protection(client):
    assert client.get("/admin/").status_code == 302
    assert login(client).status_code == 302
    for url in ["/", "/products", "/products/new", "/categories", "/inventory", "/enquiries",
                "/sales/new", "/reports", "/reports.csv"]:
        assert client.get("/admin" + url).status_code == 200, url

def test_create_product(client):
    login(client)
    client.post("/admin/products/new", data={"name": "Clip", "category_id": "1", "price": "10",
                "stock": "5", "reorder_level": "2", "active": "on"})
    assert Product.query.count() == 2

def test_enquiry(client):
    client.post("/enquiry", data={"name": "R", "mobile": "9876543210", "product_id": "1", "quantity": "2"})
    assert Enquiry.query.count() == 1

def test_inventory_never_negative(client):
    login(client)
    data = {"product_id": "1", "direction": "decrease", "reason": "x"}
    client.post("/admin/inventory", data={**data, "quantity": "4"})
    client.post("/admin/inventory", data={**data, "quantity": "40"})
    db.session.expire_all()
    assert db.session.get(Product, 1).stock == 6

def test_sale_and_invoice(client):
    login(client)
    r = client.post("/admin/sales/new", data={"product_id": "1", "quantity": "3"}, follow_redirects=True)
    assert b"Invoice SVA-" in r.data
    db.session.expire_all()
    assert db.session.get(Product, 1).stock == 7
    assert Sale.query.one().total == 150
