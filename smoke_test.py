"""Smoke test: exercises every route, the auth flow, guest + user cart, checkout, orders and reservations."""
import re
import sys

from app import app

failures = []


def check(name, condition, detail=""):
    status = "PASS" if condition else "FAIL"
    if not condition:
        failures.append(f"{name}: {detail}")
    print(f"[{status}] {name} {detail if not condition else ''}")


def csrf_of(html):
    match = re.search(r'name="csrf_token" value="([^"]+)"', html)
    return match.group(1) if match else ""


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
    data={"csrf_token": token, "username": "tester", "email": "tester@example.com", "password": "golden-test-1", "confirm": "golden-test-1"},
    follow_redirects=True,
)
check("register tester", response.status_code == 200 and b"Welcome to Aurum" in response.data)

# duplicate register rejected
client2 = app.test_client()
token2 = csrf_of(client2.get("/register/").get_data(as_text=True))
response = client2.post(
    "/register/",
    data={"csrf_token": token2, "username": "tester", "email": "other@example.com", "password": "golden-test-1", "confirm": "golden-test-1"},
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
    data={"csrf_token": token, "username": "tester", "password": "golden-test-1"},
    follow_redirects=True,
)
check("login with next redirect", response.status_code == 200 and b"Welcome back, tester" in response.data)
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
check("checkout creates order", response.status_code == 200 and b"Order #1" in response.data and b"confirmed" in response.data)

# order history + detail
orders_page = client.get("/orders/").get_data(as_text=True)
check("orders page lists order", "#1" in orders_page)
detail_page = client.get("/orders/1/").get_data(as_text=True)
check("order detail shows items", "Espresso Aureum" in detail_page and "extra hot" in detail_page)

# other user cannot see the order
client3 = app.test_client()
token3 = csrf_of(client3.get("/login/").get_data(as_text=True))
client3.post("/login/", data={"csrf_token": token3, "username": "aurum_demo", "password": "aurum-demo-2024"})
check("other user gets 404 on foreign order", client3.get("/orders/1/").status_code == 404)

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
    data={"csrf_token": token, "name": "Tester", "email": "tester@example.com", "guests": "4", "date": "2026-02-14", "time": "11:30"},
    follow_redirects=True,
)
check("reservation accepted", b"Table for 4 reserved" in response.data)

# --- Login failure ---
client4 = app.test_client()
token4 = csrf_of(client4.get("/login/").get_data(as_text=True))
response = client4.post("/login/", data={"csrf_token": token4, "username": "tester", "password": "wrong-password"})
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

print()
if failures:
    print(f"{len(failures)} FAILURE(S)")
    for failure in failures:
        print(" -", failure)
    sys.exit(1)
print("ALL CHECKS PASSED")
