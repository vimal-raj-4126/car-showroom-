
from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
import webbrowser
from threading import Timer
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import os
import uuid

app = Flask(__name__)
app.secret_key = "elite_motors_dev_secret_change_later"

DATABASE = "database.db"

# Car Image Upload Settings
UPLOAD_FOLDER = os.path.join("static", "uploads", "cars")
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}


# Database connection
def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


# Check Allowed Image Extension
def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


# Save Car Image
def save_car_image(file):

    if not file or file.filename == "":
        return None

    if not allowed_file(file.filename):
        return False

    original_name = secure_filename(file.filename)

    extension = original_name.rsplit(".", 1)[1].lower()

    unique_name = f"{uuid.uuid4().hex}.{extension}"

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    file_path = os.path.join(
        app.config["UPLOAD_FOLDER"],
        unique_name
    )

    file.save(file_path)

    # Store path relative to static folder
    return f"uploads/cars/{unique_name}"


# Create database tables
def create_tables():

    conn = get_db()

    # Admin Table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS admins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    # Cars Table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS cars (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            price REAL NOT NULL,
            status TEXT DEFAULT 'Available'
        )
    """)

    # Customers Table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT
        )
    """)

    # Bookings Table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT NOT NULL,
            car_name TEXT NOT NULL,
            phone TEXT,
            email TEXT,
            booking_date TEXT,
            message TEXT,
            status TEXT DEFAULT 'Pending'
        )
    """)

    # Sales Table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            car_name TEXT NOT NULL,
            amount REAL NOT NULL
        )
    """)

    # Check Existing Sales Columns
    sales_columns = [
        row["name"]
        for row in conn.execute(
            "PRAGMA table_info(sales)"
        ).fetchall()
    ]

    # Add Sale Date Column if Missing
    if "sale_date" not in sales_columns:
        conn.execute(
            "ALTER TABLE sales ADD COLUMN sale_date TEXT"
        )

    # Check Existing Car Columns
    car_columns = [
        row["name"]
        for row in conn.execute(
            "PRAGMA table_info(cars)"
        ).fetchall()
    ]

    # Add Image Column if Missing
    if "image" not in car_columns:
        conn.execute(
            "ALTER TABLE cars ADD COLUMN image TEXT"
        )

    # Check Existing Booking Columns
    columns = [
        row["name"]
        for row in conn.execute(
            "PRAGMA table_info(bookings)"
        ).fetchall()
    ]

    # Add Missing Booking Columns
    new_columns = {
        "phone": "TEXT",
        "email": "TEXT",
        "booking_date": "TEXT",
        "message": "TEXT",
        "status": "TEXT DEFAULT 'Pending'"
    }

    for column, datatype in new_columns.items():

        if column not in columns:

            conn.execute(
                f"ALTER TABLE bookings ADD COLUMN {column} {datatype}"
            )

    # Default Admin Account
    admin = conn.execute(
        "SELECT * FROM admins WHERE username = ?",
        ("admin",)
    ).fetchone()

    if admin is None:

        password = generate_password_hash("admin123")

        conn.execute(
            "INSERT INTO admins (username, password) VALUES (?, ?)",
            ("admin", password)
        )

    conn.commit()
    conn.close()

    # Create Image Folder
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# Home page
@app.route("/")
def home():
    return render_template("index.html")


# About Us page
@app.route("/about")
def about():
    return render_template("about.html")


# Contact page
@app.route("/contact")
def contact():
    return render_template("contact.html")


# Customer Booking
@app.route("/booking", methods=["GET", "POST"])
def booking():

    if request.method == "POST":

        name = request.form.get("customer_name")
        phone = request.form.get("phone")
        email = request.form.get("email")
        car = request.form.get("car_name")
        date = request.form.get("booking_date")
        message = request.form.get("message")

        if not all([name, phone, email, car, date]):
            flash("Please fill all required fields!", "error")
            return redirect(url_for("booking"))

        conn = get_db()

        conn.execute("""
            INSERT INTO bookings
            (customer_name, car_name, phone, email, booking_date, message)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (name, car, phone, email, date, message))

        conn.commit()
        conn.close()

        flash("Your booking request submitted successfully!", "success")

        return redirect(url_for("booking"))

    return render_template("booking.html")


# Cars Collection page
@app.route("/cars")
def cars():
    return render_template("cars.html")


# Car Details page
@app.route("/car-details/<int:car_id>")
def car_details(car_id):

    car_list = {
        1: {
            "name": "BMW 5 Series",
            "price": "₹75,00,000",
            "image": "https://images.unsplash.com/photo-1555215695-3004980ad54e?w=1200",
            "fuel": "Petrol",
            "transmission": "Automatic",
            "engine": "1998 cc",
            "seats": "5",
            "description": "Luxury sedan with premium comfort and advanced technology."
        },
        2: {
            "name": "Mercedes-Benz",
            "price": "₹85,00,000",
            "image": "https://images.unsplash.com/photo-1618843479313-40f8afb4b4d8?w=1200",
            "fuel": "Petrol",
            "transmission": "Automatic",
            "engine": "1991 cc",
            "seats": "5",
            "description": "Elegant design with outstanding comfort and performance."
        },
        3: {
            "name": "Porsche 911",
            "price": "₹2,00,00,000",
            "image": "https://images.unsplash.com/photo-1503376780353-7e6692767b70?w=1200",
            "fuel": "Petrol",
            "transmission": "Automatic",
            "engine": "2981 cc",
            "seats": "4",
            "description": "Powerful sports car with stunning performance."
        },
        4: {
            "name": "Audi A6",
            "price": "₹70,00,000",
            "image": "https://images.unsplash.com/photo-1606664515524-ed2f786a0bd6?w=1200",
            "fuel": "Petrol",
            "transmission": "Automatic",
            "engine": "1984 cc",
            "seats": "5",
            "description": "Modern luxury with excellent comfort."
        },
        5: {
            "name": "Range Rover",
            "price": "₹1,50,00,000",
            "image": "https://images.unsplash.com/photo-1511919884226-fd3cad34687c?w=1200",
            "fuel": "Diesel",
            "transmission": "Automatic",
            "engine": "2997 cc",
            "seats": "5",
            "description": "Premium SUV with powerful performance."
        },
        6: {
            "name": "Lamborghini",
            "price": "₹4,00,00,000",
            "image": "https://images.unsplash.com/photo-1614200187524-dc4b892acf16?w=1200",
            "fuel": "Petrol",
            "transmission": "Automatic",
            "engine": "5204 cc",
            "seats": "2",
            "description": "Supercar with stunning speed and design."
        }
    }

    car = car_list.get(car_id)

    if car is None:
        return "Car not found", 404

    return render_template("car_details.html", car=car)


# Admin Login
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        conn = get_db()

        admin = conn.execute(
            "SELECT * FROM admins WHERE username = ?",
            (username,)
        ).fetchone()

        conn.close()

        if admin and check_password_hash(admin["password"], password):

            session["admin"] = admin["username"]

            return redirect(url_for("dashboard"))

        flash("Invalid username or password!")

    return render_template("login.html")


# Admin Dashboard
@app.route("/dashboard")
def dashboard():

    if "admin" not in session:
        return redirect(url_for("login"))

    conn = get_db()

    total_cars = conn.execute(
        "SELECT COUNT(*) FROM cars"
    ).fetchone()[0]

    available_cars = conn.execute(
        "SELECT COUNT(*) FROM cars WHERE status = 'Available'"
    ).fetchone()[0]

    total_customers = conn.execute(
        "SELECT COUNT(*) FROM customers"
    ).fetchone()[0]

    total_bookings = conn.execute(
        "SELECT COUNT(*) FROM bookings"
    ).fetchone()[0]

    total_sales = conn.execute(
        "SELECT COUNT(*) FROM sales"
    ).fetchone()[0]

    total_revenue = conn.execute(
        "SELECT COALESCE(SUM(amount), 0) FROM sales"
    ).fetchone()[0]

    conn.close()

    return render_template(
        "dashboard.html",
        total_cars=total_cars,
        available_cars=available_cars,
        total_customers=total_customers,
        total_bookings=total_bookings,
        total_sales=total_sales,
        total_revenue=total_revenue
    )


# Car Management - Add and View Cars
@app.route("/manage-cars", methods=["GET", "POST"])
def manage_cars():

    if "admin" not in session:
        return redirect(url_for("login"))

    conn = get_db()

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        price = request.form.get("price", "").strip()
        status = request.form.get("status", "Available")

        if not name or not price:
            conn.close()
            flash("Please fill all fields!")
            return redirect(url_for("manage_cars"))

        if status not in ["Available", "Sold"]:
            conn.close()
            flash("Invalid car status!")
            return redirect(url_for("manage_cars"))

        try:
            price = float(price)

            if price <= 0:
                conn.close()
                flash("Price must be greater than zero!")
                return redirect(url_for("manage_cars"))

        except ValueError:
            conn.close()
            flash("Please enter a valid price!")
            return redirect(url_for("manage_cars"))

        # Upload Car Image
        image_file = request.files.get("image")
        image_path = None

        if image_file and image_file.filename:

            image_path = save_car_image(image_file)

            if image_path is False:
                conn.close()
                flash("Only JPG, JPEG, PNG and WEBP images are allowed!", "error")
                return redirect(url_for("manage_cars"))

        conn.execute(
            """
            INSERT INTO cars (name, price, status, image)
            VALUES (?, ?, ?, ?)
            """,
            (name, price, status, image_path)
        )

        conn.commit()
        conn.close()

        flash("Car added successfully!", "success")

        return redirect(url_for("manage_cars"))

    cars = conn.execute(
        "SELECT * FROM cars ORDER BY id DESC"
    ).fetchall()

    conn.close()

    return render_template("manage_cars.html", cars=cars)


# Delete Car
@app.route("/delete-car/<int:car_id>", methods=["POST"])
def delete_car(car_id):

    if "admin" not in session:
        return redirect(url_for("login"))

    conn = get_db()

    conn.execute(
        "DELETE FROM cars WHERE id = ?",
        (car_id,)
    )

    conn.commit()
    conn.close()

    flash("Car deleted successfully!")

    return redirect(url_for("manage_cars"))


# Edit Car
@app.route("/edit-car/<int:car_id>", methods=["GET", "POST"])
def edit_car(car_id):

    if "admin" not in session:
        return redirect(url_for("login"))

    conn = get_db()

    car = conn.execute(
        "SELECT * FROM cars WHERE id = ?",
        (car_id,)
    ).fetchone()

    if car is None:
        conn.close()
        flash("Car not found!", "error")
        return redirect(url_for("manage_cars"))

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        price = request.form.get("price", "").strip()
        status = request.form.get("status", "")

        if not name or not price:
            conn.close()
            flash("Please fill all fields!", "error")
            return redirect(url_for("edit_car", car_id=car_id))

        if status not in ["Available", "Sold"]:
            conn.close()
            flash("Invalid car status!", "error")
            return redirect(url_for("edit_car", car_id=car_id))

        try:
            price = float(price)

            if price <= 0:
                conn.close()
                flash("Price must be greater than zero!", "error")
                return redirect(url_for("edit_car", car_id=car_id))

        except ValueError:
            conn.close()
            flash("Please enter a valid price!", "error")
            return redirect(url_for("edit_car", car_id=car_id))

        # Keep Existing Image
        image_path = car["image"]

        # Check New Image
        image_file = request.files.get("image")

        if image_file and image_file.filename:

            new_image_path = save_car_image(image_file)

            if new_image_path is False:
                conn.close()
                flash("Only JPG, JPEG, PNG and WEBP images are allowed!", "error")
                return redirect(url_for("edit_car", car_id=car_id))

            image_path = new_image_path

        conn.execute(
            """
            UPDATE cars
            SET name = ?, price = ?, status = ?, image = ?
            WHERE id = ?
            """,
            (name, price, status, image_path, car_id)
        )

        conn.commit()
        conn.close()

        flash("Car details updated successfully!", "success")

        return redirect(url_for("manage_cars"))

    conn.close()

    return render_template("edit_car.html", car=car)


# Customer Management
@app.route("/manage-customers", methods=["GET", "POST"])
def manage_customers():

    if "admin" not in session:
        return redirect(url_for("login"))

    conn = get_db()

    if request.method == "POST":

        name = request.form["name"].strip()
        phone = request.form["phone"].strip()

        if not name or not phone:
            conn.close()
            flash("Please fill all fields!")
            return redirect(url_for("manage_customers"))

        conn.execute(
            "INSERT INTO customers (name, phone) VALUES (?, ?)",
            (name, phone)
        )

        conn.commit()
        conn.close()

        flash("Customer added successfully!")

        return redirect(url_for("manage_customers"))

    customers = conn.execute(
        "SELECT * FROM customers ORDER BY id DESC"
    ).fetchall()

    conn.close()

    return render_template(
        "manage_customers.html",
        customers=customers
    )


# Delete Customer
@app.route("/delete-customer/<int:customer_id>", methods=["POST"])
def delete_customer(customer_id):

    if "admin" not in session:
        return redirect(url_for("login"))

    conn = get_db()

    conn.execute(
        "DELETE FROM customers WHERE id = ?",
        (customer_id,)
    )

    conn.commit()
    conn.close()

    flash("Customer deleted successfully!")

    return redirect(url_for("manage_customers"))


# Manage Bookings
@app.route("/manage-bookings")
def manage_bookings():

    if "admin" not in session:
        return redirect(url_for("login"))

    conn = get_db()

    bookings = conn.execute(
        "SELECT * FROM bookings ORDER BY id DESC"
    ).fetchall()

    conn.close()

    return render_template(
        "manage_bookings.html",
        bookings=bookings
    )


# Manage Sales


# Manage Sales
@app.route("/manage-sales", methods=["GET", "POST"])
def manage_sales():

    if "admin" not in session:
        return redirect(url_for("login"))

    from datetime import datetime

    conn = get_db()

    if request.method == "POST":

        car_name = request.form.get("car_name", "").strip()
        amount = request.form.get("amount", "").strip()

        if not car_name or not amount:
            flash("Please fill all fields!", "error")
            conn.close()
            return redirect(url_for("manage_sales"))

        try:
            amount = float(amount)

            if amount <= 0:
                flash("Amount must be greater than zero!", "error")
                conn.close()
                return redirect(url_for("manage_sales"))

            conn.execute(
                """
                INSERT INTO sales (car_name, amount, sale_date)
                VALUES (?, ?, DATE('now', 'localtime'))
                """,
                (car_name, amount)
            )

            conn.commit()
            flash("Sale added successfully!", "success")

        except ValueError:
            flash("Please enter a valid amount!", "error")

        conn.close()
        return redirect(url_for("manage_sales"))

    # Current Year
    current_year = datetime.now().year

    # Get Available Years
    year_rows = conn.execute("""
        SELECT DISTINCT strftime('%Y', sale_date) AS year
        FROM sales
        WHERE sale_date IS NOT NULL
        ORDER BY year DESC
    """).fetchall()

    years = sorted(
        set(
            [current_year] +
            [int(row["year"]) for row in year_rows if row["year"]]
        ),
        reverse=True
    )

    # Selected Year Filter
    selected_year = request.args.get("year", str(current_year))

    try:
        selected_year = int(selected_year)

        if selected_year not in years:
            selected_year = current_year

    except ValueError:
        selected_year = current_year

    # Total Sales Count
    total_sales = conn.execute("""
        SELECT COUNT(*) FROM sales
    """).fetchone()[0]

    # Total Revenue
    total_revenue = conn.execute("""
        SELECT COALESCE(SUM(amount), 0) FROM sales
    """).fetchone()[0]

    # Monthly Report
    monthly_rows = conn.execute("""
        SELECT
            CAST(strftime('%m', sale_date) AS INTEGER) AS month,
            COUNT(*) AS sales_count,
            COALESCE(SUM(amount), 0) AS revenue
        FROM sales
        WHERE strftime('%Y', sale_date) = ?
        GROUP BY strftime('%m', sale_date)
        ORDER BY month
    """, (str(selected_year),)).fetchall()

    monthly_data = {
        row["month"]: {
            "sales_count": row["sales_count"],
            "revenue": row["revenue"]
        }
        for row in monthly_rows
    }

    month_names = [
        "January", "February", "March",
        "April", "May", "June",
        "July", "August", "September",
        "October", "November", "December"
    ]

    monthly_report = []

    for month_number in range(1, 13):

        data = monthly_data.get(
            month_number,
            {"sales_count": 0, "revenue": 0}
        )

        monthly_report.append({
            "month": month_names[month_number - 1],
            "sales_count": data["sales_count"],
            "revenue": data["revenue"]
        })

    # Chart Data
    chart_labels = [item["month"] for item in monthly_report]

    chart_revenue = [
        item["revenue"] for item in monthly_report
    ]

    chart_sales = [
        item["sales_count"] for item in monthly_report
    ]

    # Sales History
    sales = conn.execute(
        "SELECT * FROM sales ORDER BY id DESC"
    ).fetchall()

    conn.close()

    return render_template(
        "manage_sales.html",
        sales=sales,
        total_sales=total_sales,
        total_revenue=total_revenue,
        selected_year=selected_year,
        years=years,
        monthly_report=monthly_report,
        chart_labels=chart_labels,
        chart_revenue=chart_revenue,
        chart_sales=chart_sales
    )




# Delete Sale
@app.route("/delete-sale/<int:sale_id>", methods=["POST"])
def delete_sale(sale_id):

    if "admin" not in session:
        return redirect(url_for("login"))

    conn = get_db()

    conn.execute(
        "DELETE FROM sales WHERE id = ?",
        (sale_id,)
    )

    conn.commit()
    conn.close()

    flash("Sale deleted successfully!", "success")

    return redirect(url_for("manage_sales"))


# Update Booking Status
@app.route("/update-booking-status/<int:booking_id>", methods=["POST"])
def update_booking_status(booking_id):

    if "admin" not in session:
        return redirect(url_for("login"))

    status = request.form.get("status")

    if status not in ["Pending", "Approved", "Rejected"]:
        flash("Invalid booking status!", "error")
        return redirect(url_for("manage_bookings"))

    conn = get_db()

    conn.execute(
        "UPDATE bookings SET status = ? WHERE id = ?",
        (status, booking_id)
    )

    conn.commit()
    conn.close()

    flash("Booking status updated successfully!", "success")

    return redirect(url_for("manage_bookings"))


# Delete Booking
@app.route("/delete-booking/<int:booking_id>", methods=["POST"])
def delete_booking(booking_id):

    if "admin" not in session:
        return redirect(url_for("login"))

    conn = get_db()

    conn.execute(
        "DELETE FROM bookings WHERE id = ?",
        (booking_id,)
    )

    conn.commit()
    conn.close()

    flash("Booking deleted successfully!", "success")

    return redirect(url_for("manage_bookings"))


# Logout
@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("login"))


# Automatically open browser
def open_browser():
    webbrowser.open_new("http://127.0.0.1:5000/")


# Run Flask application
if __name__ == "__main__":

    create_tables()

    Timer(1, open_browser).start()

    app.run(debug=True, use_reloader=False)
