import os
import random
import string
from datetime import datetime
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__, static_folder="static", static_url_path="")
CORS(app)

basedir = os.path.abspath(os.path.dirname(__file__))
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(basedir, "ourwash.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

# ---------------- MODELS ----------------
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(80), nullable=False)
    last_name = db.Column(db.String(80), nullable=False)
    address = db.Column(db.String(200), default="")
    city = db.Column(db.String(80), default="")
    state = db.Column(db.String(20), default="")
    zip_code = db.Column(db.String(20), default="")
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(120), nullable=False)
    balance = db.Column(db.Float, default=0.0)

    def to_dict(self):
        return {
            "id": self.id,
            "firstName": self.first_name,
            "lastName": self.last_name,
            "address": self.address,
            "city": self.city,
            "state": self.state,
            "zipCode": self.zip_code,
            "email": self.email,
            "balance": round(self.balance, 2),
        }

class Laundromat(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    address = db.Column(db.String(200), nullable=False)
    distance = db.Column(db.String(40), nullable=False)
    crowd = db.Column(db.String(80), nullable=False)
    rating = db.Column(db.Float, default=4.8)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "address": self.address,
            "distance": self.distance,
            "crowd": self.crowd,
            "rating": self.rating,
        }

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_code = db.Column(db.String(20), unique=True, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    laundromat_name = db.Column(db.String(120), nullable=False)
    bags = db.Column(db.Integer, default=1)
    washer_price = db.Column(db.Float, nullable=False)
    liquid_cups = db.Column(db.Integer, default=1)
    softener_cups = db.Column(db.Integer, default=0)
    dryer_count = db.Column(db.Integer, default=1)
    dryer_minutes = db.Column(db.String(100), default="28")
    mode = db.Column(db.String(20), nullable=False)  # "dropoff" or "pickup"
    pickup_time = db.Column(db.String(60), default="")
    rush = db.Column(db.Boolean, default=False)
    payment_method = db.Column(db.String(40), default="balance")
    total = db.Column(db.Float, nullable=False)
    pin_code = db.Column(db.String(10), nullable=False)
    status = db.Column(db.String(40), default="Order Placed")
    created_at = db.Column(db.String(40), default=lambda: datetime.now().strftime("%b %d, %I:%M %p"))

    def to_dict(self):
        return {
            "id": self.id,
            "orderCode": self.order_code,
            "userId": self.user_id,
            "laundromatName": self.laundromat_name,
            "bags": self.bags,
            "washerPrice": self.washer_price,
            "liquidCups": self.liquid_cups,
            "softenerCups": self.softener_cups,
            "dryerCount": self.dryer_count,
            "dryerMinutes": self.dryer_minutes,
            "mode": self.mode,
            "pickupTime": self.pickup_time,
            "rush": self.rush,
            "paymentMethod": self.payment_method,
            "total": round(self.total, 2),
            "pinCode": self.pin_code,
            "status": self.status,
            "createdAt": self.created_at,
        }

STATUS_STEPS = ["Order Placed", "Bag Verified / Tagged", "Washing", "Drying", "Ready"]

# ---------------- SEED DB ----------------
def seed_database():
    db.create_all()
    if not User.query.filter_by(email="demo@ourwash.com").first():
        demo = User(
            first_name="Daanial",
            last_name="Ahmad",
            address="123 Flatbush Ave",
            city="Brooklyn",
            state="NY",
            zip_code="11217",
            email="demo@ourwash.com",
            password="demo",
            balance=42.50,
        )
        db.session.add(demo)
        db.session.commit()

        sample_order = Order(
            order_code="OW-4821",
            user_id=demo.id,
            laundromat_name="Lexington Fresh Spin",
            bags=1,
            washer_price=4.75,
            liquid_cups=2,
            softener_cups=1,
            dryer_count=2,
            dryer_minutes="28, 28",
            mode="dropoff",
            total=9.00,
            pin_code="5829",
            status="Ready",
            created_at="Dec 14, 6:15 PM",
        )
        db.session.add(sample_order)

    if Laundromat.query.count() == 0:
        spots = [
            Laundromat(name="Lexington Fresh Spin", address="412 Lexington Ave, NY", distance="0.2 mi", crowd="Quiet • 6 open", rating=4.8),
            Laundromat(name="Flatbush Clean & Fold", address="210 Flatbush Ave, Brooklyn", distance="0.4 mi", crowd="Moderate • 3 open", rating=4.6),
            Laundromat(name="Crown Coinless Laundry", address="88 Kingston Ave, Brooklyn", distance="0.6 mi", crowd="Quiet • 8 open", rating=4.9),
            Laundromat(name="Atlantic Speed Wash", address="554 Atlantic Ave, Brooklyn", distance="0.9 mi", crowd="Busy • 1 open", rating=4.4),
        ]
        db.session.add_all(spots)
    db.session.commit()

# ---------------- API ROUTES ----------------
@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "app": "OurWash"})

@app.route("/api/laundromats", methods=["GET"])
def get_laundromats():
    return jsonify([l.to_dict() for l in Laundromat.query.all()])

@app.route("/api/signup", methods=["POST"])
def signup():
    data = request.get_json()
    if User.query.filter_by(email=data.get("email", "").lower()).first():
        return jsonify({"error": "Email already registered"}), 400
    user = User(
        first_name=data.get("firstName", ""),
        last_name=data.get("lastName", ""),
        address=data.get("address", ""),
        city=data.get("city", ""),
        state=data.get("state", ""),
        zip_code=data.get("zipCode", ""),
        email=data.get("email", "").lower(),
        password=data.get("password", ""),
        balance=25.00,  # welcome credit for demo
    )
    db.session.add(user)
    db.session.commit()
    return jsonify(user.to_dict()), 201

@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json()
    email = data.get("email", "").lower()
    password = data.get("password", "")
    user = User.query.filter_by(email=email, password=password).first()
    if not user:
        return jsonify({"error": "Invalid email or password"}), 401
    return jsonify(user.to_dict())

@app.route("/api/user/<int:user_id>/balance", methods=["POST"])
def add_balance(user_id):
    user = User.query.get_or_404(user_id)
    amount = float(request.get_json().get("amount", 0))
    if amount <= 0:
        return jsonify({"error": "Amount must be positive"}), 400
    user.balance += amount
    db.session.commit()
    return jsonify(user.to_dict())

@app.route("/api/user/<int:user_id>/orders", methods=["GET"])
def get_orders(user_id):
    orders = Order.query.filter_by(user_id=user_id).order_by(Order.id.desc()).all()
    return jsonify([o.to_dict() for o in orders])

@app.route("/api/orders", methods=["POST"])
def create_order():
    data = request.get_json()
    user = User.query.get_or_404(data["userId"])

    washer_price = float(data["washerPrice"])
    liquid_cups = int(data.get("liquidCups", 1))
    softener_cups = int(data.get("softenerCups", 0))
    dryer_mins_list = data.get("dryerMinutesList", [28])
    mode = data.get("mode", "dropoff")
    rush = bool(data.get("rush", False))
    payment_method = data.get("paymentMethod", "balance")

    liquid_cost = liquid_cups * 0.50
    softener_cost = softener_cups * 0.40
    dryer_cost = sum((m / 7) * 0.25 for m in dryer_mins_list)
    mode_fee = 4.99 if mode == "pickup" else 0.0
    rush_fee = 3.50 if rush else 0.0
    total = round(washer_price + liquid_cost + softener_cost + dryer_cost + mode_fee + rush_fee, 2)

    if payment_method == "balance":
        if user.balance < total:
            return jsonify({"error": "Insufficient wallet balance"}), 400
        user.balance = round(user.balance - total, 2)

    order_code = "OW-" + "".join(random.choices(string.digits, k=4))
    pin_code = "".join(random.choices(string.digits, k=4))

    order = Order(
        order_code=order_code,
        user_id=user.id,
        laundromat_name=data.get("laundromatName", "Lexington Fresh Spin"),
        bags=int(data.get("bags", 1)),
        washer_price=washer_price,
        liquid_cups=liquid_cups,
        softener_cups=softener_cups,
        dryer_count=len(dryer_mins_list),
        dryer_minutes=", ".join(str(m) for m in dryer_mins_list),
        mode=mode,
        pickup_time=data.get("pickupTime", ""),
        rush=rush,
        payment_method=payment_method,
        total=total,
        pin_code=pin_code,
        status="Order Placed",
    )
    db.session.add(order)
    db.session.commit()
    return jsonify({"order": order.to_dict(), "user": user.to_dict()}), 201

@app.route("/api/orders/<int:order_id>/advance", methods=["POST"])
def advance_status(order_id):
    order = Order.query.get_or_404(order_id)
    if order.status in STATUS_STEPS:
        idx = STATUS_STEPS.index(order.status)
        if idx < len(STATUS_STEPS) - 1:
            order.status = STATUS_STEPS[idx + 1]
            db.session.commit()
    return jsonify(order.to_dict())

# Serve front end
@app.route("/")
def serve_index():
    if os.path.exists(os.path.join(app.static_folder, "index.html")):
        return send_from_directory(app.static_folder, "index.html")
    return jsonify({"message": "OurWash API is running! Add static/index.html next."})

if __name__ == "__main__":
    with app.app_context():
        seed_database()
    app.run(debug=True, port=5000)