from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_mail import Mail, Message
import openai
import os

app = Flask(__name__)
app.secret_key = "supersecretkey"

# -------------------- Database Config --------------------
basedir = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'bookings.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# -------------------- Email Config --------------------
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = "gladytours3@gmail.com"       # your Gmail
app.config['MAIL_PASSWORD'] = "sqbcbkdfyklnaypb"            # Gmail App Password (NOT normal password!)
app.config['MAIL_DEFAULT_SENDER'] = "gladytours3@gmail.com" # sender email
mail = Mail(app)

# -------------------- OpenAI Config --------------------
openai.api_key = os.getenv("OPENAI_API_KEY")  # set in your system environment

# -------------------- Booking Model --------------------
class Booking(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    destination = db.Column(db.String(120), nullable=False)
    start_date = db.Column(db.String(50), nullable=False)
    end_date = db.Column(db.String(50), nullable=False)
    travelers = db.Column(db.Integer, nullable=False)
    message = db.Column(db.Text, nullable=True)

    def __repr__(self):
        return f"<Booking {self.name} - {self.destination}>"

# -------------------- Routes --------------------
@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        phone = request.form["phone"]
        destination = request.form["destination"]
        start_date = request.form["start_date"]
        end_date = request.form["end_date"]
        travelers = request.form["travelers"]
        message = request.form.get("message", "")

        # Validate fields
        if not name or not email or not phone or not destination or not start_date or not end_date or not travelers:
            flash("⚠ Please fill all required fields.")
            return redirect(url_for("index"))

        # Save to DB
        booking = Booking(
            name=name, email=email, phone=phone,
            destination=destination, start_date=start_date,
            end_date=end_date, travelers=travelers, message=message
        )
        db.session.add(booking)
        db.session.commit()

        # Email to admin
        try:
            msg = Message(
                subject=f"New Booking from {name}",
                recipients=["gladytours3@gmail.com"],  # admin email
                body=f"""
                New Booking Request ✈️

                Name: {name}
                Email: {email}
                Phone: {phone}
                Destination: {destination}
                Start Date: {start_date}
                End Date: {end_date}
                Travelers: {travelers}
                Message: {message}
                """
            )
            mail.send(msg)
            flash("✅ Booking saved & email sent successfully!")
        except Exception as e:
            flash(f"⚠ Booking saved but email failed: {e}")

        return redirect(url_for("index"))

    return render_template("index.html")

@app.route("/bookings")
def bookings():
    all_bookings = Booking.query.all()
    return render_template("bookings.html", bookings=all_bookings)

# -------------------- AI Assistant --------------------
@app.route("/ai_assistant", methods=["POST"])
def ai_assistant():
    user_query = request.json.get("message")
    try:
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",  # or gpt-4
            messages=[
                {"role": "system", "content": "You are a helpful AI travel assistant for Glady Tours. Suggest destinations, packages, and booking advice."},
                {"role": "user", "content": user_query}
            ]
        )
        reply = response["choices"][0]["message"]["content"]
        return jsonify({"reply": reply})
    except Exception as e:
        return jsonify({"reply": f"❌ AI error: {str(e)}"})

# -------------------- DB Reset Command --------------------
@app.cli.command("recreate-db")
def recreate_db():
    """Drops and recreates all database tables."""
    db.drop_all()
    db.create_all()
    print("✅ Database dropped and recreated successfully!")

# -------------------- Main --------------------
if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
