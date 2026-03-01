from flask import Blueprint, request, jsonify
from datetime import datetime
from .models import db, User, Vehicle, ParkingLot, ParkingSpot, Reservation

from flask import Blueprint, render_template





# ---------- FRONTEND ROUTES ----------



bp = Blueprint('api', __name__)


# ------------------- USER ROUTES -------------------

@bp.route('/register', methods=['POST'])
def register():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    role = data.get('role', 'user')

    if User.query.filter_by(username=username).first():
        return jsonify({'message': 'Username already exists'}), 400

    user = User(username=username, role=role)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    return jsonify({'message': f'{role.capitalize()} registered successfully!'}), 201


@bp.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')

    user = User.query.filter_by(username=username).first()
    if not user or not user.check_password(password):
        return jsonify({'message': 'Invalid username or password'}), 401

    return jsonify({
        'message': f'{user.role.capitalize()} logged in successfully!',
        'username': user.username,
        'role': user.role
    })



# ------------------- PARKING LOT / SPOT ROUTES -------------------
@bp.route('/add_lot', methods=['POST'])
def add_lot():
    data = request.get_json()
    name = data.get('name')
    address = data.get('address')
    price = data.get('price_per_hour')

    lot = ParkingLot(name=name, address=address, price_per_hour=price)
    db.session.add(lot)
    db.session.commit()
    return jsonify({'message': f'Parking lot {name} added!'}), 201


@bp.route('/add_spot', methods=['POST'])
def add_spot():
    data = request.get_json()
    lot_id = data.get('lot_id')
    spot_number = data.get('spot_number')

    lot = ParkingLot.query.get(lot_id)
    if not lot:
        return jsonify({'message': 'Parking lot not found!'}), 404

    spot = ParkingSpot(lot_id=lot_id, spot_number=spot_number)
    db.session.add(spot)
    db.session.commit()
    return jsonify({'message': f'Spot {spot_number} added to lot {lot.name}'}), 201


# ------------------- VEHICLE ROUTES -------------------
@bp.route('/register_vehicle', methods=['POST'])
def register_vehicle():
    data = request.get_json()
    vehicle_number = data.get('vehicle_number')
    owner_name = data.get('owner_name')

    if Vehicle.query.filter_by(vehicle_number=vehicle_number).first():
        return jsonify({'message': 'Vehicle already registered!'}), 400

    vehicle = Vehicle(vehicle_number=vehicle_number, owner_name=owner_name)
    db.session.add(vehicle)
    db.session.commit()
    return jsonify({'message': 'Vehicle registered successfully!'}), 201


@bp.route('/allocate_clicked_slot', methods=['POST'])
def allocate_clicked_slot():
    data = request.get_json()
    vehicle_number = data.get('vehicle_number')
    lot_id = data.get('lot_id')
    spot_id = data.get('spot_id')

    if not vehicle_number or not lot_id or not spot_id:
        return jsonify({'message': 'Missing required fields!'}), 400

    # Check vehicle
    vehicle = Vehicle.query.filter_by(vehicle_number=vehicle_number, is_parked=False).first()
    if not vehicle:
        return jsonify({'message': 'Vehicle not found or already parked!'}), 404

    # Check if spot exists & is free
    slot = ParkingSpot.query.filter_by(id=spot_id, lot_id=lot_id).first()
    if not slot:
        return jsonify({'message': 'Invalid slot for this lot!'}), 404

    if slot.is_occupied:
        return jsonify({'message': 'Slot is already occupied!'}), 400

    # Allocate slot
    slot.is_occupied = True
    vehicle.spot_id = slot.id
    vehicle.entry_time = datetime.utcnow()
    vehicle.is_parked = True

    reservation = Reservation(
        vehicle_id=vehicle.id,
        spot_id=slot.id,
        parking_timestamp=vehicle.entry_time
    )

    db.session.add(reservation)
    db.session.commit()

    return jsonify({
        'message': f"Vehicle {vehicle_number} parked at Spot {slot.spot_number} in Lot {slot.lot.name}"
    }), 200



@bp.route('/release_slot', methods=['POST'])
def release_slot():
    data = request.get_json()
    vehicle_number = data.get('vehicle_number')

    vehicle = Vehicle.query.filter_by(vehicle_number=vehicle_number, is_parked=True).first()
    reservation = Reservation.query.filter_by(vehicle_id=vehicle.id,parking_timestamp=vehicle.entry_time).first()
    spot = ParkingSpot.query.filter_by(id= vehicle.spot_id).first()
    lot=ParkingLot.query.filter_by(id=spot.lot_id).first()


    if not vehicle:
        return jsonify({'message': 'Vehicle not found or already exited!'}), 404

    slot = ParkingSpot.query.get(vehicle.spot_id)
    if slot:
        slot.is_occupied = False

    vehicle.exit_time = datetime.utcnow()
    vehicle.is_parked = False
    reservation.leaving_timestamp=datetime.utcnow()
    time_diff = reservation.leaving_timestamp - reservation.parking_timestamp
    hours = time_diff.total_seconds() / 3600
    cost = hours*lot.price_per_hour
    reservation.parking_cost= cost
    db.session.commit()
    return jsonify({'message': f'Vehicle {vehicle_number} exited. Slot {slot.spot_number} is now free.'}), 200


# ------------------- VIEW ROUTES -------------------
@bp.route('/view_parked', methods=['GET'])
def view_parked():

    vehicles = Vehicle.query.filter_by(is_parked=True).all()
    data = []

    for v in vehicles:
            lot_name = None
            spot_number = None

            # Get spot & lot using the spot_id foreign key
            if v.spot_id:
                spot = ParkingSpot.query.get(v.spot_id)
                if spot:
                    spot_number = spot.spot_number
                    if spot.lot_id:
                        lot = ParkingLot.query.get(spot.lot_id)
                        lot_name = lot.name if lot else None

            data.append({
                'vehicle_number': v.vehicle_number,
                'owner_name': v.owner_name,
                'spot_number': spot_number,
                'lot_name': lot_name,
                'entry_time': v.entry_time.isoformat() if v.entry_time else None
            })

    return jsonify(data)


@bp.route('/reservations', methods=['GET'])
def get_reservations():
    reservations = Reservation.query.all()
    return jsonify([
        {
            'vehicle_id': r.vehicle_id,
            'spot_id': r.spot_id,
            'parking_timestamp': r.parking_timestamp.isoformat() if r.parking_timestamp else None,
            'leaving_timestamp': r.leaving_timestamp.isoformat() if r.leaving_timestamp else None,
            'parking_cost': r.parking_cost
        }
        for r in reservations
    ])
