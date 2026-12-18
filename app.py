import os
import secrets
from functools import wraps

from flask import (
    Flask,
    abort,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from sqlalchemy import func, or_
from werkzeug.exceptions import BadRequest

from models import CartItem, Item, Order, OrderItem, Reservation, User, db, utcnow

MAX_QTY = 20
CATEGORIES = ["coffee", "patisserie", "boulangerie"]
CATEGORY_TITLES = {
    "coffee": ("The Coffee Bar", "Brewed Like Gold"),
    "patisserie": ("Patisserie", "The Golden Sweet"),
    "boulangerie": ("Boulangerie", "From the Oven"),
}
ORDER_STATUSES = ["received", "preparing", "ready", "completed"]
ITEM_IMAGES = [
    "assets/img/croissant.jpg",
    "assets/img/croissants.jpg",
    "assets/img/bread.jpg",
    "assets/img/cake.jpg",
    "assets/img/dessert.jpg",
    "assets/img/cupcakes.jpg",
    "assets/img/pretzel.jpg",
    "assets/img/kitchen.jpg",
]


def create_app():
    app = Flask(__name__)
    secret_key = os.environ.get("SECRET_KEY")
    is_production = os.environ.get("APP_ENV", "").lower() == "production"
    if is_production and not secret_key:
        raise RuntimeError("SECRET_KEY must be configured in production.")

    app.config["SECRET_KEY"] = secret_key or secrets.token_hex(32)
    app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///aurum.db")
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    admin_secret = os.environ.get("ADMIN_SECRET_WORD")
    if is_production and not admin_secret:
        raise RuntimeError("ADMIN_SECRET_WORD must be configured in production.")
    app.config["ADMIN_SECRET_WORD"] = admin_secret or secrets.token_urlsafe(32)
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["SESSION_COOKIE_SECURE"] = os.environ.get("SESSION_COOKIE_SECURE", "").lower() in ("1", "true", "yes")

    db.init_app(app)
    register_routes(app)
    register_error_pages(app)

    @app.context_processor
    def inject_common():
        return {
            "user": current_user(),
            "cart_count": cart_count(),
            "csrf_token": csrf_token(),
        }

    return app


def current_user():
    user_id = session.get("user_id")
    return db.session.get(User, user_id) if user_id else None


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not current_user():
            flash("Please sign in to continue.", "warning")
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)

    return wrapped


def admin_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if not current_user().is_admin:
            abort(403)
        if not session.get("admin_unlocked"):
            return redirect(url_for("admin_unlock"))
        return view(*args, **kwargs)

    return wrapped


def csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(32)
    return session["csrf_token"]


def check_csrf():
    sent = request.headers.get("X-CSRFToken") or request.form.get("csrf_token")
    expected = session.get("csrf_token")
    if not isinstance(sent, str) or not isinstance(expected, str) or not secrets.compare_digest(sent, expected):
        abort(400, description="Invalid or missing CSRF token.")


def cart_items_db(user):
    return CartItem.query.filter_by(user_id=user.id).order_by(CartItem.id).all()


def session_cart():
    raw_cart = session.get("cart", [])
    if not isinstance(raw_cart, list):
        return []

    cleaned = []
    for entry in raw_cart:
        if not isinstance(entry, dict):
            continue
        item_id, quantity = entry.get("id"), entry.get("qty")
        if type(item_id) is not int or item_id <= 0 or type(quantity) is not int:
            continue
        if quantity <= 0:
            continue
        cleaned.append({"id": item_id, "qty": min(MAX_QTY, quantity)})
    return cleaned


def cart_count():
    user = current_user()
    if user:
        return int(db.session.query(func.coalesce(func.sum(CartItem.quantity), 0)).filter_by(user_id=user.id).scalar())
    return sum(entry["qty"] for entry in session_cart())


def merge_session_cart(user, guest_cart=None):
    for entry in guest_cart if guest_cart is not None else session_cart():
        item = db.session.get(Item, entry["id"])
        if not item or not item.active:
            continue
        existing = CartItem.query.filter_by(user_id=user.id, item_id=item.id).first()
        if existing:
            existing.quantity = min(MAX_QTY, existing.quantity + entry["qty"])
        else:
            db.session.add(CartItem(user_id=user.id, item_id=item.id, quantity=min(MAX_QTY, entry["qty"])))
    session.pop("cart", None)
    db.session.commit()


def safe_next_url(value):
    if not isinstance(value, str) or not value.startswith("/") or value.startswith("//"):
        return None
    if "\\\\" in value or any(ord(char) < 32 or ord(char) == 127 for char in value):
        return None
    from urllib.parse import urlsplit
    parsed = urlsplit(value)
    if parsed.scheme or parsed.netloc:
        return None
    return value


def register_routes(app):
    @app.route("/")
    def home():
        featured = Item.query.filter_by(active=True, featured=True).all()
        if not featured:
            featured = Item.query.filter_by(active=True).limit(3).all()
        return render_template("index.html", featured=featured)

    @app.route("/menu/")
    def menu():
        items = Item.query.filter_by(active=True).order_by(Item.category, Item.name).all()
        grouped = {cat: [i for i in items if i.category == cat] for cat in CATEGORIES}
        grouped = {cat: grouped[cat] for cat in CATEGORIES if grouped[cat]}
        return render_template("menu.html", grouped=grouped, titles=CATEGORY_TITLES)

    @app.route("/about/")
    def about():
        return render_template("about.html")

    @app.route("/bakers/")
    def bakers():
        return render_template("bakers.html")

    @app.route("/register/", methods=["GET", "POST"])
    def register():
        if current_user():
            return redirect(url_for("home"))
        if request.method == "POST":
            check_csrf()
            username = request.form.get("username", "").strip()
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            confirm = request.form.get("confirm", "")
            errors = []
            if not 3 <= len(username) <= 40 or not username.replace("_", "").replace("-", "").isalnum():
                errors.append("Username must be 3-40 characters (letters, digits, - or _).")
            if "@" not in email or "." not in email.split("@")[-1]:
                errors.append("Please enter a valid email address.")
            if len(password) < 8:
                errors.append("Password must be at least 8 characters.")
            if password != confirm:
                errors.append("Passwords do not match.")
            if User.query.filter(or_(func.lower(User.username) == username.lower(), User.email == email)).first():
                errors.append("That username or email is already taken.")
            if errors:
                for error in errors:
                    flash(error, "error")
                return render_template("register.html", username=username, email=email), 400
            user = User(username=username, email=email)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            guest_cart = session_cart()
            session.clear()
            session["user_id"] = user.id
            merge_session_cart(user, guest_cart)
            flash("Welcome to Aurum — your account is ready.", "success")
            return redirect(url_for("home"))
        return render_template("register.html")

    @app.route("/login/", methods=["GET", "POST"])
    def login():
        if current_user():
            return redirect(url_for("home"))
        if request.method == "POST":
            check_csrf()
            identifier = request.form.get("username", "").strip().lower()
            password = request.form.get("password", "")
            user = User.query.filter(or_(func.lower(User.username) == identifier, User.email == identifier)).first()
            if not user or not user.check_password(password):
                flash("Invalid credentials. Please try again.", "error")
                return render_template("login.html", username=request.form.get("username", "")), 401
            guest_cart = session_cart()
            session.clear()
            session["user_id"] = user.id
            merge_session_cart(user, guest_cart)
            flash(f"Welcome back, {user.username}.", "success")
            next_url = safe_next_url(request.args.get("next") or request.form.get("next"))
            if next_url:
                return redirect(next_url)
            return redirect(url_for("home"))
        return render_template("login.html")

    @app.route("/logout/", methods=["POST"])
    def logout():
        check_csrf()
        session.clear()
        flash("You have been signed out.", "info")
        return redirect(url_for("home"))

    @app.route("/cart/")
    def cart():
        lines, total_cents = collect_cart()
        return render_template("cart.html", lines=lines, total=total_cents / 100)

    @app.route("/checkout/", methods=["POST"])
    @login_required
    def checkout():
        check_csrf()
        lines, total_cents = collect_cart()
        if not lines:
            flash("Your cart is empty.", "warning")
            return redirect(url_for("cart"))
        name = request.form.get("name", "").strip() or current_user().username
        fulfillment = request.form.get("fulfillment", "pickup")
        if fulfillment not in ("pickup", "table"):
            fulfillment = "pickup"
        order = Order(
            user_id=current_user().id,
            customer_name=name[:80],
            fulfillment=fulfillment,
            note=request.form.get("note", "").strip()[:500],
            total_cents=total_cents,
        )
        for line in lines:
            order.items.append(
                OrderItem(
                    item_name=line["item"].name,
                    unit_price_cents=line["item"].price_cents,
                    quantity=line["qty"],
                )
            )
        db.session.add(order)
        if current_user().id:
            CartItem.query.filter_by(user_id=current_user().id).delete()
        session.pop("cart", None)
        db.session.commit()
        flash(f"Order #{order.id} confirmed — merci!", "success")
        return redirect(url_for("order_detail", order_id=order.id))

    @app.route("/orders/")
    @login_required
    def orders():
        user_orders = Order.query.filter_by(user_id=current_user().id).order_by(Order.created_at.desc()).all()
        return render_template("orders.html", orders=user_orders)

    @app.route("/orders/<int:order_id>/")
    @login_required
    def order_detail(order_id):
        order = db.session.get(Order, order_id)
        if not order or order.user_id != current_user().id:
            abort(404)
        return render_template("order_detail.html", order=order)

    @app.route("/reserve/", methods=["POST"])
    def reserve():
        check_csrf()
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        date = request.form.get("date", "").strip()
        time = request.form.get("time", "").strip()
        guests = request.form.get("guests", "2")
        if not name or "@" not in email or not date or not time:
            flash("Please fill in your name, email, date and time to reserve a table.", "error")
            return redirect(request.referrer or url_for("home"))
        try:
            guests = max(1, min(12, int(guests)))
        except ValueError:
            guests = 2
        user = current_user()
        db.session.add(
            Reservation(
                user_id=user.id if user else None,
                name=name[:80],
                email=email[:120],
                guests=guests,
                date=date[:10],
                time=time[:5],
                note=request.form.get("note", "").strip()[:500],
            )
        )
        db.session.commit()
        flash(f"Table for {guests} reserved on {date} at {time}. We look forward to you.", "success")
        return redirect(request.referrer or url_for("home"))

    @app.route("/admin/")
    @admin_required
    def admin_dashboard():
        stats = {
            "users": User.query.count(),
            "items": Item.query.count(),
            "orders": Order.query.count(),
            "reservations": Reservation.query.count(),
            "revenue": db.session.query(func.coalesce(func.sum(Order.total_cents), 0)).scalar() / 100,
        }
        recent_orders = Order.query.order_by(Order.created_at.desc()).limit(5).all()
        recent_reservations = Reservation.query.order_by(Reservation.created_at.desc()).limit(5).all()
        return render_template(
            "admin/dashboard.html",
            stats=stats,
            recent_orders=recent_orders,
            recent_reservations=recent_reservations,
        )

    @app.route("/admin/unlock/", methods=["GET", "POST"])
    @login_required
    def admin_unlock():
        if not current_user().is_admin:
            abort(403)
        if request.method == "POST":
            check_csrf()
            secret = request.form.get("secret_word", "")
            expected_secret = app.config["ADMIN_SECRET_WORD"]
            if isinstance(secret, str) and secrets.compare_digest(secret, expected_secret):
                session["admin_unlocked"] = True
                flash("Admin panel unlocked.", "success")
                return redirect(url_for("admin_dashboard"))
            flash("Wrong secret word.", "error")
            return render_template("admin/unlock.html"), 401
        if session.get("admin_unlocked"):
            return redirect(url_for("admin_dashboard"))
        return render_template("admin/unlock.html")

    @app.route("/admin/orders/")
    @admin_required
    def admin_orders():
        all_orders = Order.query.order_by(Order.created_at.desc()).all()
        return render_template("admin/orders.html", orders=all_orders, statuses=ORDER_STATUSES)

    @app.route("/admin/orders/<int:order_id>/status", methods=["POST"])
    @admin_required
    def admin_order_status(order_id):
        check_csrf()
        order = db.session.get(Order, order_id)
        if not order:
            abort(404)
        status = request.form.get("status", "")
        if status not in ORDER_STATUSES:
            flash("Unknown status.", "error")
            return redirect(url_for("admin_orders"))
        order.status = status
        db.session.commit()
        flash(f"Order #{order.id} marked as {status}.", "success")
        return redirect(url_for("admin_orders"))

    @app.route("/admin/items/")
    @admin_required
    def admin_items():
        items = Item.query.order_by(Item.category, Item.name).all()
        return render_template("admin/items.html", items=items, categories=CATEGORIES)

    @app.route("/admin/items/new", methods=["GET", "POST"])
    @admin_required
    def admin_item_new():
        return save_item_form(None)

    @app.route("/admin/items/<int:item_id>/edit", methods=["GET", "POST"])
    @admin_required
    def admin_item_edit(item_id):
        item = db.session.get(Item, item_id)
        if not item:
            abort(404)
        return save_item_form(item)

    @app.route("/admin/items/<int:item_id>/toggle", methods=["POST"])
    @admin_required
    def admin_item_toggle(item_id):
        check_csrf()
        item = db.session.get(Item, item_id)
        if not item:
            abort(404)
        item.active = not item.active
        db.session.commit()
        flash(f"{item.name} is now {'active' if item.active else 'hidden'}.", "success")
        return redirect(url_for("admin_items"))

    @app.route("/admin/items/<int:item_id>/delete", methods=["POST"])
    @admin_required
    def admin_item_delete(item_id):
        check_csrf()
        item = db.session.get(Item, item_id)
        if not item:
            abort(404)
        name = item.name
        CartItem.query.filter_by(item_id=item.id).delete()
        db.session.delete(item)
        db.session.commit()
        flash(f"{name} removed from the menu.", "success")
        return redirect(url_for("admin_items"))

    @app.route("/admin/reservations/")
    @admin_required
    def admin_reservations():
        all_reservations = Reservation.query.order_by(Reservation.created_at.desc()).all()
        return render_template("admin/reservations.html", reservations=all_reservations)

    @app.route("/admin/reservations/<int:reservation_id>/delete", methods=["POST"])
    @admin_required
    def admin_reservation_delete(reservation_id):
        check_csrf()
        reservation = db.session.get(Reservation, reservation_id)
        if not reservation:
            abort(404)
        db.session.delete(reservation)
        db.session.commit()
        flash("Reservation removed.", "success")
        return redirect(url_for("admin_reservations"))

    @app.route("/admin/users/")
    @admin_required
    def admin_users():
        all_users = User.query.order_by(User.created_at.desc()).all()
        return render_template("admin/users.html", users=all_users)

    @app.route("/api/cart/add", methods=["POST"])
    def api_cart_add():
        data = request.get_json(silent=True) or {}
        check_csrf()
        try:
            item_id = int(data.get("item_id"))
        except (TypeError, ValueError):
            raise BadRequest()
        if item_id <= 0:
            raise BadRequest()
        item = db.session.get(Item, item_id)
        if not item or not item.active:
            return jsonify(error="Item not found."), 404
        try:
            qty = int(data.get("qty", 1))
        except (TypeError, ValueError):
            raise BadRequest()
        qty = max(1, min(MAX_QTY, qty))
        user = current_user()
        if user:
            line = CartItem.query.filter_by(user_id=user.id, item_id=item.id).first()
            if line:
                line.quantity = min(MAX_QTY, line.quantity + qty)
            else:
                db.session.add(CartItem(user_id=user.id, item_id=item.id, quantity=qty))
            db.session.commit()
        else:
            cart = session_cart()
            for entry in cart:
                if entry["id"] == item.id:
                    entry["qty"] = min(MAX_QTY, int(entry["qty"]) + qty)
                    break
            else:
                cart.append({"id": item.id, "qty": qty})
            session["cart"] = cart
        return jsonify(ok=True, count=cart_count(), name=item.name)

    @app.route("/api/cart/update", methods=["POST"])
    def api_cart_update():
        data = request.get_json(silent=True) or {}
        check_csrf()
        try:
            qty = max(0, min(MAX_QTY, int(data.get("qty", 0))))
        except (TypeError, ValueError):
            raise BadRequest()
        apply_cart_change(data.get("item_id"), qty)
        return jsonify(ok=True, count=cart_count())

    @app.route("/api/cart/remove", methods=["POST"])
    def api_cart_remove():
        data = request.get_json(silent=True) or {}
        check_csrf()
        apply_cart_change(data.get("item_id"), 0)
        return jsonify(ok=True, count=cart_count())

    @app.route("/api/cart/count")
    def api_cart_count():
        return jsonify(count=cart_count())


def save_item_form(item):
    categories = CATEGORIES
    images = ITEM_IMAGES
    if request.method == "POST":
        check_csrf()
        name = request.form.get("name", "").strip()
        category = request.form.get("category", "")
        description = request.form.get("description", "").strip()
        price_raw = request.form.get("price", "").strip().replace(",", ".")
        image = request.form.get("image", "").strip() or ITEM_IMAGES[0]
        errors = []
        try:
            price = round(float(price_raw) * 100)
            if price <= 0:
                raise ValueError
        except ValueError:
            errors.append("Price must be a positive number, e.g. 4.50")
            price = None
        if not 1 <= len(name) <= 80:
            errors.append("Name must be 1-80 characters.")
        if category not in CATEGORIES:
            errors.append("Please choose a category.")
        if len(description) > 280:
            errors.append("Description must be at most 280 characters.")
        if errors:
            for error in errors:
                flash(error, "error")
            return render_template(
                "admin/item_form.html",
                item=item,
                categories=categories,
                images=images,
                form=request.form,
            ), 400
        if item is None:
            if Item.query.filter_by(name=name).first():
                flash("An item with that name already exists.", "error")
                return render_template(
                    "admin/item_form.html",
                    item=None,
                    categories=categories,
                    images=images,
                    form=request.form,
                ), 400
            item = Item(name=name)
            db.session.add(item)
        elif Item.query.filter(Item.name == name, Item.id != item.id).first():
            flash("An item with that name already exists.", "error")
            return render_template(
                "admin/item_form.html",
                item=item,
                categories=categories,
                images=images,
                form=request.form,
            ), 400
        item.name = name
        item.category = category
        item.description = description[:280]
        item.price_cents = price
        item.image = image[:160]
        item.featured = request.form.get("featured") == "on"
        item.active = request.form.get("active", "on") == "on"
        db.session.commit()
        flash(f"{name} saved.", "success")
        return redirect(url_for("admin_items"))
    return render_template("admin/item_form.html", item=item, categories=categories, images=images, form=None)


def apply_cart_change(item_id, qty):
    try:
        item_id = int(item_id)
    except (TypeError, ValueError):
        raise BadRequest()
    if item_id <= 0:
        raise BadRequest()
    user = current_user()
    if user:
        line = CartItem.query.filter_by(user_id=user.id, item_id=item_id).first()
        if line:
            if qty == 0:
                db.session.delete(line)
            else:
                line.quantity = qty
            db.session.commit()
    else:
        cart = [entry for entry in session_cart() if entry["id"] != item_id]
        if qty > 0:
            cart.append({"id": item_id, "qty": qty})
        session["cart"] = cart


def collect_cart():
    lines = []
    total_cents = 0
    user = current_user()
    if user:
        rows = cart_items_db(user)
        lines = [{"item": row.item, "qty": row.quantity} for row in rows if row.item]
        total_cents = sum(row.subtotal_cents for row in rows if row.item)
    else:
        for entry in session_cart():
            item = db.session.get(Item, entry["id"])
            if item:
                lines.append({"item": item, "qty": int(entry["qty"])})
                total_cents += item.price_cents * int(entry["qty"])
    return lines, total_cents


def register_error_pages(app):
    @app.errorhandler(400)
    def bad_request(error):
        return render_template("error.html", code=400, message=error.description), 400

    @app.errorhandler(404)
    def not_found(error):
        return render_template("error.html", code=404, message="This page has melted away."), 404

    @app.errorhandler(403)
    def forbidden(error):
        return render_template("error.html", code=403, message="This door is for the staff only."), 403

    @app.errorhandler(500)
    def server_error(error):
        return render_template("error.html", code=500, message="Something went wrong on our side."), 500


app = create_app()

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
