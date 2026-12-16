"""Seed the Aurum database with the menu and a demo account.

Usage:
    python seed.py
"""
from app import app, db
from models import Item, User

ITEMS = [
    # Coffee
    ("Espresso Aureum", "coffee", "A double shot pulled short — thick crema, dark cocoa and a golden finish.", 350, "croissant.jpg", True),
    ("Cappuccinus", "coffee", "Velvety micro-foam over a double espresso, dusted with 24-karat cocoa.", 480, "cupcakes.jpg", True),
    ("Latte Regalis", "coffee", "Silky steamed milk, a whisper of vanilla bean and a double shot beneath.", 520, "dessert.jpg", True),
    ("Mocha Dominicus", "coffee", "Espresso folded into single-origin dark chocolate and steamed milk.", 560, "cake.jpg", False),
    ("Cold Brew Glacialis", "coffee", "Steeped 18 hours over ice — smooth, bright and never bitter.", 490, "pretzel.jpg", False),
    ("Turca Aurea", "coffee", "Finely ground beans simmered in copper, served with a rose-petal loukoumi.", 450, "bread.jpg", False),
    # Patisserie
    ("Dulcis Aurea", "patisserie", "Three layers of dark chocolate sponge, ganache and edible gold leaf.", 1800, "cake.jpg", True),
    ("Saccharum Regis", "patisserie", "Caramelised custard, torched sugar crust and a crown of berries.", 1500, "dessert.jpg", False),
    ("Magna Cupcake", "patisserie", "Madagascar vanilla bean sponge with a silky buttercream swirl.", 1000, "cupcakes.jpg", False),
    ("Cornu Volatile", "patisserie", "Our croissant, filled with almond frangipane and toasted flaked almonds.", 800, "croissant.jpg", False),
    # Boulangerie
    ("Croissant Aureum", "boulangerie", "Laminated over three days, 72 folds of cultured butter and patience.", 600, "croissants.jpg", True),
    ("Panis Rusticus", "boulangerie", "Naturally leavened sourdough with a crackling, deep amber crust.", 900, "bread.jpg", False),
    ("Pretzel Regalis", "boulangerie", "Hand-rolled, lye-dipped and finished with coarse sea salt.", 700, "pretzel.jpg", False),
    ("Panis Aurum", "boulangerie", "Brioche enriched with egg yolk and honey — soft as candlelight.", 1200, "kitchen.jpg", False),
]

DEMO_USERS = [
    ("aurum_demo", "demo@aurum.cafe", "aurum-demo-2024"),
    ("aurelius", "aurelius@aurum.cafe", "aurelius-2024"),
]


def run():
    with app.app_context():
        db.create_all()
        for name, category, description, price_cents, image, featured in ITEMS:
            if Item.query.filter_by(name=name).first():
                continue
            db.session.add(
                Item(
                    name=name,
                    category=category,
                    description=description,
                    price_cents=price_cents,
                    image=f"assets/img/{image}",
                    featured=featured,
                )
            )
        for username, email, password in DEMO_USERS:
            user = User.query.filter_by(email=email).first()
            if not user:
                user = User(username=username, email=email)
                user.set_password(password)
                db.session.add(user)
            if username == "aurelius":
                user.is_admin = True
        db.session.commit()
        print(f"Seeded {Item.query.count()} items and {User.query.count()} users.")


if __name__ == "__main__":
    run()
