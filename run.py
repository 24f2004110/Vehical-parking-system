from flask import Flask, render_template, request, jsonify
from datetime import datetime

from app.models import db, User, Vehicle, ParkingLot, ParkingSpot, Reservation
from app.routes import bp as api_bp
from app.config import Config
from flask import Flask, render_template, request, redirect, url_for, session
from datetime import datetime
from datetime import date
from flask import send_file, jsonify
from datetime import datetime, timedelta
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4
import os
import io


def create_app():
    app = Flask(__name__, template_folder="app/templates", static_folder="app/static")
    app.config.from_object(Config)

    db.init_app(app)
    app.register_blueprint(api_bp, url_prefix="/api")

    # FRONTEND ROUTES
    @app.route('/')
    def home():
        return render_template('home.html', title="Home")

  

    @app.route('/register', methods=['GET', 'POST'])
    def register():
        if request.method == 'POST':
            username = request.form.get('username')
            password = request.form.get('password')
            role = request.form.get('role', 'user')

            if User.query.filter_by(username=username).first():
                return render_template("register.html", message="Username already exists")

            user = User(username=username, role=role)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()

            return render_template("register.html", message=f"{role.capitalize()} registered successfully!")

        return render_template("register.html")
    @app.route('/login', methods=['GET', 'POST'])
    def login():
        if request.method == "POST":
            username = request.form.get('username')
            password = request.form.get('password')

            user = User.query.filter_by(username=username).first()

            if not user or not user.check_password(password):
                return render_template("login.html", message="Invalid username or password")
                
            session['user_id'] = user.id
            session['user_role'] = user.role
            session['user_username']=user.username
            if user.role=="user":
                return redirect('/dashboard')
            elif user.role=='admin':
                return redirect('/admin')

        return render_template("login.html")
    @app.route('/admin')
    def admin_panel():
        reservations = Reservation.query.all()
        revenue = 0
        today = date.today()

        for r in reservations:
            ts = r.leaving_timestamp

            if ts is None:   # <-- skip rows without timestamp
                continue

            date_only = ts.date()
            if date_only == today:
                revenue += r.parking_cost
        total_vehicles = Vehicle.query.count()

        active = []

        active_sessions = Vehicle.query.filter_by(is_parked=True).all()
        for v in active_sessions:
            active.append({
                "vehicle_number": v.vehicle_number,
                "spot_name": f"{v.spot_id}",
                
                "entry_time": v.entry_time,
                "duration": "1 hour",
                "amount": 25.0
            })

        return render_template("admin.html",
                            revenue=revenue,
                            total_vehicles=total_vehicles,
                            active=active)
    @app.route('/add_lot', methods=['GET', 'POST'])
    def add_lot():
        if request.method == 'GET':
            return render_template("add_lot.html")

        data = request.get_json()
        name = data.get('name')
        address = data.get('address')
        price = data.get('price_per_hour')

        if not name or not address or not price:
            return jsonify({'message': 'All fields are required!'}), 400

        lot = ParkingLot(name=name, address=address, price_per_hour=price)
        db.session.add(lot)
        db.session.commit()

        return jsonify({'message': f'Parking lot {name} added successfully!'}), 201
    @app.route('/add_spot', methods=['GET', 'POST'])
    def add_spot():
        lots = ParkingLot.query.all()

        if request.method == 'POST':
            lot_id = request.form.get('lot_id')
            spot_number = request.form.get('spot_number')

            if not lot_id or not spot_number:
                return render_template("add_spot.html", lots=lots,
                                    message="All fields are required!",
                                    success=False)

            lot = ParkingLot.query.get(lot_id)
            if not lot:
                return render_template("add_spot.html", lots=lots,
                                    message="Parking lot not found!",
                                    success=False)

            existing = ParkingSpot.query.filter_by(lot_id=lot_id,
                                                spot_number=spot_number).first()

            if existing:
                return render_template("add_spot.html", lots=lots,
                                    message="Spot already exists in this lot!",
                                    success=False)

            new_spot = ParkingSpot(lot_id=lot_id, spot_number=spot_number)
            db.session.add(new_spot)
            db.session.commit()

            return render_template("add_spot.html", lots=lots,
                                message="Spot added successfully!",
                                success=True)

        return render_template("add_spot.html", lots=lots)
    @app.route('/delete_spot', methods=['GET'])
    def delete_spot_page():
        lots = ParkingLot.query.all()
        return render_template('delete_spot.html', lots=lots)
    @app.route('/get_spots/<int:lot_id>')
    def get_spots(lot_id):
        spots = ParkingSpot.query.filter_by(lot_id=lot_id).all()
        return jsonify([{"id": s.id, "number": s.spot_number} for s in spots])
    @app.route('/delete_spot', methods=['POST'])
    def delete_spot():
        lot_id = request.form.get('lot_id')
        spot_id = request.form.get('spot_id')

        if not lot_id or not spot_id:
            return render_template(
                "delete_spot.html",
                lots=ParkingLot.query.all(),
                message="Please select both lot and spot!",
                success=False
            )

        spot = ParkingSpot.query.get(spot_id)

        if not spot:
            return render_template(
                "delete_spot.html",
                lots=ParkingLot.query.all(),
                message="Spot not found!",
                success=False
            )

        db.session.delete(spot)
        db.session.commit()

        return render_template(
            "delete_spot.html",
            lots=ParkingLot.query.all(),
            message=f"Spot {spot.spot_number} deleted successfully!",
            success=True
        )
    @app.route('/delete_lot', methods=['GET'])
    def delete_lot_page():
        lots = ParkingLot.query.all()
        return render_template("delete_lot.html", lots=lots)
    @app.route('/delete_lot', methods=['POST'])
    def delete_lot():
        lot_id = request.form.get('lot_id')

        if not lot_id:
            return render_template(
                "delete_lot.html",
                lots=ParkingLot.query.all(),
                message="Please select a parking lot!",
                success=False
            )

        lot = ParkingLot.query.get(lot_id)

        if not lot:
            return render_template(
                "delete_lot.html",
                lots=ParkingLot.query.all(),
                message="Parking lot not found!",
                success=False
            )

        # Check if the lot still has spots
        if ParkingSpot.query.filter_by(lot_id=lot_id).count() > 0:
            return render_template(
                "delete_lot.html",
                lots=ParkingLot.query.all(),
                message="Cannot delete lot! Remove all spots first.",
                success=False
            )

        db.session.delete(lot)
        db.session.commit()

        return render_template(
            "delete_lot.html",
            lots=ParkingLot.query.all(),
            message=f"Parking lot '{lot.name}' deleted successfully!",
            success=True
        )








    @app.route('/dashboard')
    def dashboard():
        if 'user_id' not in session:
            return redirect('/login')
        

        parking_lots = ParkingLot.query.all()

        # Dashboard stats
        total_spots = ParkingSpot.query.count()
        available_spots = ParkingSpot.query.filter_by(is_occupied=0).count()
        occupied_spots = ParkingSpot.query.filter_by(is_occupied=1).count()

        # If you have a reserved column, fix here. If not, set to 0
        reserved_spots = ParkingSpot.query.filter_by(is_occupied=2).count() \
            if hasattr(ParkingSpot, "is_occupied") else 0

        # Convert each spot's is_occupied to status string
        for lot in parking_lots:
            for spot in lot.spots:
                if spot.is_occupied == 0:
                    spot.status = "available"
                    spot.vehicle_number = ""
                elif spot.is_occupied == 1:
                    spot.status = "occupied"
                else:
                    spot.status = "reserved"

        return render_template(
            "Main.html",
            parking_lots=parking_lots,
            total_spots=total_spots,
            available_spots=available_spots,
            occupied_spots=occupied_spots,
            reserved_spots=reserved_spots,
            role=session.get('role'),
            id= session.get('id'),
            username= session.get('user_username')
        )
    @app.route("/vehicles")
    def vehicles_page():
        if 'user_id' not in session:
            return redirect('/login')

        user_id = session['user_id']
        vehicles = Vehicle.query.filter_by(owner_name=session.get("user_username")).all()

        return render_template("vehicle.html", vehicles=vehicles)
    @app.route("/add_vehicle", methods=["POST"])
    def add_vehicle():
        if 'user_id' not in session:
            return redirect('/login')

        vehicle_number = request.form.get("vehicle_number")
        owner_name = session.get("user_username")

        if Vehicle.query.filter_by(vehicle_number=vehicle_number).first():
            return "Vehicle already exists!"

        new_vehicle = Vehicle(
            vehicle_number=vehicle_number,
            owner_name=owner_name,
            
        )
        db.session.add(new_vehicle)
        db.session.commit()
        return redirect("/vehicles")



    @app.route('/allocate_clicked_slot', methods=['POST'])
    def allocate_clicked_slot():
        data = request.get_json()

        vehicle_number = data.get("vehicle_number")
        lot_id = data.get("lot_id")
        spot_id = data.get("spot_id")

        if not vehicle_number or not lot_id or not spot_id:
            return jsonify({"message": "Missing data"}), 400

        # ---- Fetch vehicle ----
        vehicle = Vehicle.query.filter_by(vehicle_number=vehicle_number, is_parked=False).first()
        if not vehicle:
            return jsonify({"message": "Vehicle not found or already parked"}), 400

        # ---- Fetch slot ----
        slot = ParkingSpot.query.filter_by(id=spot_id, lot_id=lot_id, is_occupied=False).first()
        if not slot:
            return jsonify({"message": "Slot is not available"}), 400

        # ---- Update slot and vehicle ----
        slot.is_occupied = True
        vehicle.spot_id = spot_id
        vehicle.entry_time = datetime.utcnow()
        vehicle.is_parked = True

        reservation = Reservation(
            vehicle_id=vehicle.id,
            spot_id=slot.id,
            parking_timestamp=vehicle.entry_time
        )

        db.session.add(reservation)
        db.session.commit()

        return jsonify({"message": "Slot allocated successfully"})
    @app.route("/release")
    def release_page():
        if 'user_id' not in session:
            return redirect('/login')
        return render_template("release.html")
    

    @app.route('/release_slot', methods=['POST'])
    def release_slot():
        vehicle_number = request.form.get('vehicle_number')

        vehicle = Vehicle.query.filter_by(
            vehicle_number=vehicle_number,
            is_parked=True
        ).first()

        if not vehicle:
            return render_template(
                "release.html",
                result={"error": f"Vehicle {vehicle_number} not found or not parked."}
            )

        reservation = Reservation.query.filter_by(
            vehicle_id=vehicle.id,
            parking_timestamp=vehicle.entry_time
        ).first()

        spot = ParkingSpot.query.get(vehicle.spot_id)
        lot = ParkingLot.query.get(spot.lot_id)

        # Release slot
        spot.is_occupied = False
        vehicle.exit_time = datetime.utcnow()
        vehicle.is_parked = False

        # Billing Calculation
        reservation.leaving_timestamp = datetime.utcnow()
        time_diff = reservation.leaving_timestamp - reservation.parking_timestamp
        hours = round(time_diff.total_seconds() / 3600, 2)
        cost = round(hours * lot.price_per_hour, 2)

        reservation.parking_cost = cost

        db.session.commit()

        return render_template(
            "release.html",
            result={
                "vehicle": vehicle_number,
                "slot": spot.spot_number,
                "lot": lot.name,
                "hours": hours,
                "cost": cost
            }
        )


    @app.route('/download_monthly_report')
    def download_monthly_report():
        # 1. Calculate current month range
        now = datetime.now()
        month_start = datetime(now.year, now.month, 1)
        if now.month == 12:
            month_end = datetime(now.year + 1, 1, 1)
        else:
            month_end = datetime(now.year, now.month + 1, 1)

        # 2. Query all reservations in this month
        reservations = Reservation.query.filter(
            Reservation.parking_timestamp >= month_start,
            Reservation.parking_timestamp < month_end
        ).all()

        # 3. Create PDF in memory
        buffer = io.BytesIO()
        pdf = SimpleDocTemplate(buffer, pagesize=A4)
        styles = getSampleStyleSheet()
        story = []

        # Title
        story.append(Paragraph(
            f"<b>Monthly Parking Report - {now.strftime('%B %Y')}</b>",
            styles['Title']
        ))
        story.append(Spacer(1, 20))

        # Add table-like text
        if not reservations:
            story.append(Paragraph("No parking records found for this month.", styles['Normal']))
        else:
            for r in reservations:
                vehicle = Vehicle.query.get(r.vehicle_id)
                spot = ParkingSpot.query.get(r.spot_id)

                line = (
                    f"<b>Vehicle:</b> {vehicle.vehicle_number} | "
                    f"<b>Owner:</b> {vehicle.owner_name} <br/>"
                    f"<b>Spot:</b> {spot.spot_number if spot else 'N/A'} | "
                    f"<b>Entry:</b> {r.parking_timestamp} | "
                    f"<b>Exit:</b> {r.leaving_timestamp} | "
                    f"<b>Cost:</b> ₹{r.parking_cost}"
                )

                story.append(Paragraph(line, styles['Normal']))
                story.append(Spacer(1, 12))

        # Build PDF
        pdf.build(story)

        # 4. Return file as response
        buffer.seek(0)
        filename = f"parking_report_{now.strftime('%Y_%m')}.pdf"

        return send_file(
            buffer,
            as_attachment=True,
            download_name=filename,
            mimetype='application/pdf'
        )
    @app.route('/users_and_vehicles')
    def users_and_vehicles():
        users = User.query.all()

        # Prepare data
        user_data = []
        for user in users:
            vehicles = Vehicle.query.filter_by(owner_name=user.username).all()
            user_data.append({
                'user': user,
                'vehicles': vehicles
            })

        return render_template('users_and_vehicles.html', user_data=user_data)
    @app.route('/admin/charts_data')
    def charts_data():
        # Total vehicles per parking lot
        lots = ParkingLot.query.all()
        lot_names = []
        lot_vehicle_counts = []

        for lot in lots:
            count = Vehicle.query.join(ParkingSpot).filter(ParkingSpot.lot_id == lot.id).count()
            lot_names.append(lot.name)
            lot_vehicle_counts.append(count)

        # Spots: occupied vs free
        total_spots = ParkingSpot.query.count()
        occupied_spots = ParkingSpot.query.filter_by(is_occupied=True).count()
        free_spots = total_spots - occupied_spots

        # Monthly revenue (last 30 days)
        today = datetime.utcnow()
        last_month = today - timedelta(days=30)

        monthly_reservations = Reservation.query.filter(
            Reservation.parking_timestamp >= last_month
        ).all()

        total_revenue = sum(r.parking_cost for r in monthly_reservations)

        return jsonify({
            "lots": lot_names,
            "lot_vehicle_counts": lot_vehicle_counts,
            "occupied_spots": occupied_spots,
            "free_spots": free_spots,
            "monthly_revenue": total_revenue
        })
    @app.route('/admin/charts')
    def admin_charts():
        return render_template('admin_charts.html')
    @app.route('/user/summary')
    def user_summary():

        # 1. User must be logged in
        username = session.get("user_username")
        if not username:
            return redirect("/login")

        # 2. Fetch the user
        user = User.query.filter_by(username=username).first_or_404()

        # 3. Fetch all vehicles owned by this user
        vehicles = Vehicle.query.filter_by(owner_name=username).all()

        # 4. Get reservations grouped by vehicle
        reservations_by_vehicle = {}
        all_reservations = []   # for charts

        for v in vehicles:
            reservations = Reservation.query.filter_by(vehicle_id=v.id).all()
            reservations_by_vehicle[v] = reservations
            all_reservations.extend(reservations)

        # ------------------------------------------------------------
        # 📊 ANALYTICS CALCULATION FOR CHARTS
        # ------------------------------------------------------------

        # ----- MONTH LIST -----
        month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

        visits_per_month = [0] * 12
        cost_per_month = [0] * 12

        for r in all_reservations:
            if r.parking_timestamp:
                m = r.parking_timestamp.month - 1
                visits_per_month[m] += 1

            if r.parking_timestamp and r.leaving_timestamp and r.parking_cost:
                m = r.parking_timestamp.month - 1
                cost_per_month[m] += r.parking_cost

        # ----- VEHICLE USAGE -----
        vehicle_labels = []
        vehicle_usage = []

        for v, reservations in reservations_by_vehicle.items():
            vehicle_labels.append(v.vehicle_number)
            vehicle_usage.append(len(reservations))

        # ------------------------------------------------------------
        # RENDER TEMPLATE
        # ------------------------------------------------------------

        return render_template(
            "user_summary.html",
            user=user,
            vehicles=vehicles,
            reservations_by_vehicle=reservations_by_vehicle,
            months=month_names,
            visits_data=visits_per_month,
            cost_data=cost_per_month,
            vehicle_labels=vehicle_labels,
            vehicle_usage=vehicle_usage
        )
    from flask import session, redirect, url_for

    @app.route('/logout')
    def logout():
        # Clear all stored session values
        session.clear()

        # Optional: Prevent going back to protected pages after logout
        response = redirect(url_for('login'))
        response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, post-check=0, pre-check=0, max-age=0'
        response.headers['Pragma'] = 'no-cache'
        response.headers['Expires'] = '-1'

        return render_template("base.html")








    return app    # ✅ VERY IMPORTANT — you forgot this!


# RUN SERVER
if __name__ == "__main__":
    app = create_app()
    with app.app_context():
        db.create_all()   # Optional: ensures tables exist
    app.run(debug=True)
