"""Smoke test: exercises every route, the auth flow, guest + user cart, checkout, orders and reservations."""
import re
import secrets
import sys

from app import app, db
from models import User

SUFFIX = secrets.token_hex(3)
TESTER = f"tester_{SUFFIX}"
TESTER_EMAIL = f"tester-{SUFFIX}@example.com"
OTHER_USER = f"other_{SUFFIX}"
ADMIN_USER = f"admin_{SUFFIX}"

failures = []


def check(name, condition, detail=""):
    status = "PASS" if condition else "FAIL"
    if not condition:
        failures.append(f"{name}: {detail}")
    print(f"[{status}] {name} {detail if not condition else ''}")


def csrf_of(html):
    match = re.search(r'name="csrf_token" value="([^"]+)"', html)
    return match.group(1) if match else ""


with app.app_context():
    app.config["ADMIN_SECRET_WORD"] = "test-admin-secret"
    for username, email, password, is_admin in [
        (OTHER_USER, f"other-{SUFFIX}@example.com", "other-test-1", False),
        (ADMIN_USER, f"admin-{SUFFIX}@example.com", "admin-test-1", True),
    ]:
        user = User(username=username, email=email, is_admin=is_admin)
        user.set_password(password)
        db.session.add(user)
    db.session.commit()

client = app.test_client()

# --- Public pages ---
for path in ["/", "/menu/", "/about/", "/bakers/", "/login/", "/register/", "/cart/"]:
    response = client.get(path)
    check(f"GET {path}", response.status_code == 200, f"status={response.status_code}")

# 404 page
check("GET /nope/ returns 404 page", client.get("/nope/").status_code == 404)

# --- Register a new user ---
response = client.get("/register/")
token = csrf_of(response.get_data(as_text=True))
response = client.post(
    "/register/",
    data={"csrf_token": token, "username": TESTER, "email": TESTER_EMAIL, "password": "golden-test-1", "confirm": "golden-test-1"},
    follow_redirects=True,
)
check("register tester", response.status_code == 200 and b"Welcome to Aurum" in response.data)

# duplicate register rejected
client2 = app.test_client()
token2 = csrf_of(client2.get("/register/").get_data(as_text=True))
response = client2.post(
    "/register/",
    data={"csrf_token": token2, "username": TESTER, "email": f"other-{SUFFIX}@example.com", "password": "golden-test-1", "confirm": "golden-test-1"},
)
check("duplicate register rejected", response.status_code == 400)

# CSRF rejection without token
response = client.post("/reserve/", data={"name": "x", "email": "x@x.com", "date": "2026-01-01", "time": "10:00"})
check("reserve without CSRF rejected", response.status_code == 400)

# sign out so the guest-cart flow below really uses the session
token = csrf_of(client.get("/").get_data(as_text=True))
client.post("/logout/", data={"csrf_token": token})

# --- Guest cart (session-based) ---
page = client.get("/menu/").get_data(as_text=True)
token = csrf_of(page)
espresso_id = re.search(r'data-item-id="(\d+)"[^>]*data-item-name="Espresso Aureum"', page).group(1)
response = client.post("/api/cart/add", json={"item_id": int(espresso_id), "qty": 2}, headers={"X-CSRFToken": token})
data = response.get_json()
check("guest cart add", response.status_code == 200 and data.get("count") == 2, str(data))

# cart page shows the item
cart_page = client.get("/cart/").get_data(as_text=True)
check("cart page lists item", "Espresso Aureum" in cart_page)

# update quantity
response = client.post("/api/cart/update", json={"item_id": int(espresso_id), "qty": 3}, headers={"X-CSRFToken": token})
check("guest cart update", response.get_json().get("count") == 3, str(response.get_json()))

# --- Login: guest cart must merge ---
response = client.post(
    "/login/?next=/cart/",
    data={"csrf_token": token, "username": TESTER, "password": "golden-test-1"},
    follow_redirects=True,
)
check("login with next redirect", response.status_code == 200 and f"Welcome back, {TESTER}".encode() in response.data)
cart_page = client.get("/cart/").get_data(as_text=True)
check("session cart merged into user cart", "Espresso Aureum" in cart_page and "3" in cart_page)

# --- Checkout ---
checkout_page = client.get("/cart/").get_data(as_text=True)
token = csrf_of(checkout_page)
response = client.post(
    "/checkout/",
    data={"csrf_token": token, "name": "Tester", "fulfillment": "table", "note": "extra hot"},
    follow_redirects=True,
)
check("checkout creates order", response.status_code == 200 and b"confirmed" in response.data)
order_id_match = re.search(rb"Order #(\d+)", response.data)
check("order id present", order_id_match is not None)
ORDER = int(order_id_match.group(1)) if order_id_match else 0
ORDER_PATH = f"/orders/{ORDER}/"

# order history + detail
orders_page = client.get("/orders/").get_data(as_text=True)
check("orders page lists order", f"#{ORDER}" in orders_page)
detail_page = client.get(ORDER_PATH).get_data(as_text=True)
check("order detail shows items", "Espresso Aureum" in detail_page and "extra hot" in detail_page)

# other user cannot see the order
client3 = app.test_client()
token3 = csrf_of(client3.get("/login/").get_data(as_text=True))
client3.post("/login/", data={"csrf_token": token3, "username": OTHER_USER, "password": "other-test-1"})
check("other user gets 404 on foreign order", client3.get(ORDER_PATH).status_code == 404)

# cart emptied after checkout
count = client.get("/api/cart/count").get_json()
check("cart emptied after checkout", count.get("count") == 0, str(count))

# --- Empty checkout rejected ---
token = csrf_of(client.get("/cart/").get_data(as_text=True))
response = client.post("/checkout/", data={"csrf_token": token}, follow_redirects=True)
check("empty checkout rejected", b"cart is empty" in response.data)

# --- Reservation ---
token = csrf_of(client.get("/").get_data(as_text=True))
response = client.post(
    "/reserve/",
    data={"csrf_token": token, "name": "Tester", "email": TESTER_EMAIL, "guests": "4", "date": "2026-02-14", "time": "11:30"},
    follow_redirects=True,
)
check("reservation accepted", b"Table for 4 reserved" in response.data)

# --- Login failure ---
client4 = app.test_client()
token4 = csrf_of(client4.get("/login/").get_data(as_text=True))
response = client4.post("/login/", data={"csrf_token": token4, "username": TESTER, "password": "wrong-password"})
check("bad login rejected", response.status_code == 401)

# --- Cart API guards ---
response = client4.post("/api/cart/add", json={"item_id": 99999}, headers={"X-CSRFToken": token4})
check("add unknown item 404", response.status_code == 404)
response = client4.get("/orders/")
check("orders requires login", response.status_code == 302)

# --- Logout ---
token = csrf_of(client.get("/").get_data(as_text=True))
response = client.post("/logout/", data={"csrf_token": token}, follow_redirects=True)
check("logout works", b"signed out" in response.data)

# --- Admin panel ---
admin = app.test_client()
token = csrf_of(admin.get("/login/").get_data(as_text=True))
admin.post("/login/", data={"csrf_token": token, "username": ADMIN_USER, "password": "admin-test-1"})

# sign a regular user back in to test the admin gate
token = csrf_of(client.get("/login/").get_data(as_text=True))
client.post("/login/", data={"csrf_token": token, "username": TESTER, "password": "golden-test-1"})

# non-admin blocked
check("non-admin blocked from /admin/", client.get("/admin/").status_code == 403)

# secret word gate
check("admin dashboard redirects to unlock", admin.get("/admin/").status_code == 302)
unlock_page = admin.get("/admin/unlock/").get_data(as_text=True)
token = csrf_of(unlock_page)
response = admin.post("/admin/unlock/", data={"csrf_token": token, "secret_word": "wrong-word"})
check("wrong secret word rejected", response.status_code == 401)
response = admin.post("/admin/unlock/", data={"csrf_token": token, "secret_word": "test-admin-secret"}, follow_redirects=True)
check("correct secret word unlocks", response.status_code == 200 and b"Admin Panel" in response.data and b"Total revenue" in response.data)

# dashboard shows the earlier order and reservation
dashboard = admin.get("/admin/").get_data(as_text=True)
check("dashboard lists order and reservation", f"#{ORDER}" in dashboard and "2026-02-14" in dashboard)

# create a new item
items_page = admin.get("/admin/items/").get_data(as_text=True)
token = csrf_of(items_page)
response = admin.post(
    "/admin/items/new",
    data={"csrf_token": token, "name": "Ristretto Regis", "category": "coffee", "description": "Short and royal.", "price": "3.80", "image": "assets/img/croissant.jpg", "active": "on"},
    follow_redirects=True,
)
check("admin creates item", b"Ristretto Regis saved" in response.data)

# duplicate item name rejected
response = admin.post(
    "/admin/items/new",
    data={"csrf_token": token, "name": "Ristretto Regis", "category": "coffee", "description": "", "price": "3.80", "image": "assets/img/croissant.jpg"},
)
check("duplicate item rejected", response.status_code == 400 and b"already exists" in response.data)

# invalid price rejected
response = admin.post(
    "/admin/items/new",
    data={"csrf_token": token, "name": "Broken Brew", "category": "coffee", "description": "", "price": "free", "image": "assets/img/croissant.jpg"},
)
check("invalid price rejected", response.status_code == 400 and b"positive number" in response.data)

# edit the new item
with app.app_context():
    from models import Item
    created_item = Item.query.filter_by(name="Ristretto Regis").first()
    item_id = created_item.id if created_item else None
check("created item can be loaded for edit", item_id is not None)
if item_id is None:
    print("Cannot continue item edit/toggle/delete checks because item creation failed.")
    failures.append("item lifecycle checks skipped: Ristretto Regis was not created")
    item_id = -1
response = admin.post(
    f"/admin/items/{item_id}/edit",
    data={"csrf_token": token, "name": "Ristretto Regis", "category": "coffee", "description": "Short, dark and royal.", "price": "4.20", "image": "assets/img/croissant.jpg", "featured": "on", "active": "on"},
    follow_redirects=True,
)
check("admin edits item", b"Ristretto Regis saved" in response.data)

# new item is live on the public menu with the edited price
menu_page = client.get("/menu/").get_data(as_text=True)
check("edited item on public menu", "Ristretto Regis" in menu_page and "4.20" in menu_page)

# toggle hidden removes it from the menu
response = admin.post(f"/admin/items/{item_id}/toggle", data={"csrf_token": token}, follow_redirects=True)
check("admin toggles item", b"now hidden" in response.data)
menu_page = client.get("/menu/").get_data(as_text=True)
check("hidden item gone from menu", "Ristretto Regis" not in menu_page)

# admin deletes the item
response = admin.post(f"/admin/items/{item_id}/delete", data={"csrf_token": token}, follow_redirects=True)
check("admin deletes item", b"removed from the menu" in response.data)

# change order status
token = csrf_of(admin.get("/admin/orders/").get_data(as_text=True))
response = admin.post(f"/admin/orders/{ORDER}/status", data={"csrf_token": token, "status": "ready"}, follow_redirects=True)
check("admin updates order status", f"Order #{ORDER} marked as ready".encode() in response.data)
check("status visible to customer", "status-ready" in client.get(ORDER_PATH).get_data(as_text=True))

# invalid status rejected
response = admin.post(f"/admin/orders/{ORDER}/status", data={"csrf_token": token, "status": "teleported"}, follow_redirects=True)
check("invalid status rejected", b"Unknown status" in response.data)

# reservations page shows the earlier booking
reservations_page = admin.get("/admin/reservations/").get_data(as_text=True)
check("admin sees reservations", "2026-02-14" in reservations_page and "Tester" in reservations_page)

# users page lists users
users_page = admin.get("/admin/users/").get_data(as_text=True)
check("admin sees users", TESTER in users_page and OTHER_USER in users_page and ADMIN_USER in users_page)

# admin CSRF still enforced
response = admin.post(f"/admin/orders/{ORDER}/status", data={"status": "ready"})
check("admin POST without CSRF rejected", response.status_code == 400)

print()
if failures:
    print(f"{len(failures)} FAILURE(S)")
    for failure in failures:
        print(" -", failure)
    sys.exit(1)
print("ALL CHECKS PASSED")
