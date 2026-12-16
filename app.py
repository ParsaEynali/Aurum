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


def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-key-change-me-in-production")
    app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///aurum.db")
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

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


def csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(32)
    return session["csrf_token"]


def check_csrf():
    sent = request.headers.get("X-CSRFToken") or request.form.get("csrf_token")
    if not sent or sent != session.get("csrf_token"):
        abort(400, description="Invalid or missing CSRF token.")


def cart_items_db(user):
    return CartItem.query.filter_by(user_id=user.id).order_by(CartItem.id).all()


def session_cart():
    cart = session.get("cart", [])
    return [entry for entry in cart if isinstance(entry, dict) and "id" in entry and "qty" in entry]


def cart_count():
    user = current_user()
    if user:
        return int(db.session.query(func.coalesce(func.sum(CartItem.quantity), 0)).filter_by(user_id=user.id).scalar())
    return sum(max(1, int(entry["qty"])) for entry in session_cart())


def merge_session_cart(user):
    for entry in session_cart():
        existing = CartItem.query.filter_by(user_id=user.id, item_id=entry["id"]).first()
        if existing:
            existing.quantity = min(MAX_QTY, existing.quantity + max(1, int(entry["qty"])))
        else:
            db.session.add(CartItem(user_id=user.id, item_id=entry["id"], quantity=min(MAX_QTY, max(1, int(entry["qty"])))))
    session.pop("cart", None)
    db.session.commit()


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
            session["user_id"] = user.id
            merge_session_cart(user)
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
            session["user_id"] = user.id
            merge_session_cart(user)
            flash(f"Welcome back, {user.username}.", "success")
            next_url = request.args.get("next") or request.form.get("next")
            if next_url and next_url.startswith("/") and not next_url.startswith("//"):
                return redirect(next_url)
            return redirect(url_for("home"))
        return render_template("login.html")

    @app.route("/logout/", methods=["POST"])
    def logout():
        check_csrf()
        session.pop("user_id", None)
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

    @app.route("/api/cart/add", methods=["POST"])
    def api_cart_add():
        data = request.get_json(silent=True) or {}
        check_csrf()
        item = db.session.get(Item, data.get("item_id"))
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


def apply_cart_change(item_id, qty):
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

    @app.errorhandler(500)
    def server_error(error):
        return render_template("error.html", code=500, message="Something went wrong on our side."), 500


app = create_app()

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
