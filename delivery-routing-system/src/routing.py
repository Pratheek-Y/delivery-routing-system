import pandas as pd
import sqlite3
import threading
from pathlib import Path

from src.distance import haversine, depot_distance

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = BASE_DIR / "assignments.db"

lock = threading.RLock()

def load_data():
    drivers = pd.read_csv(DATA_DIR / "drivers.csv")
    trucks = pd.read_csv(DATA_DIR / "trucks.csv")
    orders = pd.read_csv(DATA_DIR / "orders.csv")

    return drivers, trucks, orders

drivers, trucks, orders = load_data()

def initialize_database():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS assignments (
                order_id TEXT PRIMARY KEY,
                driver_id TEXT,
                truck_id TEXT,
                distance_km REAL,
                estimated_hours REAL,
                reason TEXT,
                status TEXT
            )
        """)

initialize_database()

def get_assignments():
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT * FROM assignments"
        ).fetchall()

    return [dict(row) for row in rows]

def save_assignment(data):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            INSERT INTO assignments
            (order_id, driver_id, truck_id,
             distance_km, estimated_hours, reason, status)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            str(data["order_id"]),
            str(data["driver_id"]),
            str(data["truck_id"]),
            data["distance_km"],
            data["estimated_hours"],
            data["reason"],
            "assigned"
        ))

def update_status(order_id, status):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            UPDATE assignments
            SET status = ?
            WHERE order_id = ?
        """, (status, str(order_id)))

def validate_order(order):
    required = [
        "order_id", "pickup_lat", "pickup_lon",
        "drop_lat", "drop_lon", "weight_kg",
        "volume_m3", "temp_controlled",
        "hazmat", "priority"
    ]

    missing = [field for field in required if field not in order]

    if missing:
        return f"Missing fields: {missing}"

    try:
        for field in [
            "pickup_lat", "pickup_lon",
            "drop_lat", "drop_lon",
            "weight_kg", "volume_m3"
        ]:
            value = float(order[field])

            if not (-90 <= value <= 90) and field in [
                "pickup_lat", "drop_lat"
            ]:
                return f"Invalid latitude: {field}"

            if not (-180 <= value <= 180) and field in [
                "pickup_lon", "drop_lon"
            ]:
                return f"Invalid longitude: {field}"

        if float(order["weight_kg"]) <= 0:
            return "Weight must be greater than zero"

        if float(order["volume_m3"]) <= 0:
            return "Volume must be greater than zero"

    except (TypeError, ValueError):
        return "Coordinates, weight and volume must be numeric"

    if not isinstance(order["temp_controlled"], bool):
        return "temp_controlled must be true or false"

    if not isinstance(order["hazmat"], bool):
        return "hazmat must be true or false"

    if order["priority"] not in ["express", "standard"]:
        return "Priority must be express or standard"

    return None

def get_active_assignments():
    return [
        a for a in get_assignments()
        if a["status"] == "assigned"
    ]

def route_order(order):
    with lock:

        error = validate_order(order)

        if error:
            return {
                "routed": False,
                "reason": error
            }

        order_id = str(order["order_id"])

        existing = next(
            (
                a for a in get_assignments()
                if a["order_id"] == order_id
            ),
            None
        )

        if existing:
            if existing["status"] == "assigned":
                return {
                    "routed": True,
                    "already_assigned": True,
                    **existing
                }

            return {
                "routed": False,
                "reason": "This order was already completed or cancelled."
            }

        active = get_active_assignments()

        used_drivers = {
            a["driver_id"] for a in active
        }

        used_trucks = {
            a["truck_id"] for a in active
        }

        valid_pairs = []
        rejection_reasons = set()

        for _, driver in drivers.iterrows():

            driver_id = str(driver["driver_id"])

            if driver_id in used_drivers:
                rejection_reasons.add("Driver already assigned")
                continue

            if str(driver["on_duty"]).lower() not in ["true", "1"]:
                rejection_reasons.add("Driver is not on duty")
                continue

            for _, truck in trucks.iterrows():

                truck_id = str(truck["truck_id"])

                if truck_id in used_trucks:
                    rejection_reasons.add("Truck already assigned")
                    continue

                if str(truck["status"]).lower() != "available":
                    rejection_reasons.add("Truck is not available")
                    continue

                if str(driver["depot"]) != str(truck["depot"]):
                    rejection_reasons.add("Driver and truck depots differ")
                    continue

                if float(truck["capacity_kg"]) < float(order["weight_kg"]):
                    rejection_reasons.add("Insufficient weight capacity")
                    continue

                if float(truck["capacity_m3"]) < float(order["volume_m3"]):
                    rejection_reasons.add("Insufficient volume capacity")
                    continue

                if order["temp_controlled"] and str(
                    truck["refrigerated"]
                ).lower() not in ["true", "1"]:
                    rejection_reasons.add("Refrigerated truck required")
                    continue

                if order["hazmat"]:

                    if str(truck["hazmat_approved"]).lower() not in [
                        "true", "1"
                    ]:
                        rejection_reasons.add("Hazmat-approved truck required")
                        continue

                    if str(driver["hazmat_certified"]).lower() not in [
                        "true", "1"
                    ]:
                        rejection_reasons.add("Hazmat-certified driver required")
                        continue

                if (
                    float(truck["gvw_kg"]) > 7500
                    and str(driver["licence_class"]).upper() != "HMV"
                ):
                    rejection_reasons.add("HMV licence required")
                    continue

                depot = str(driver["depot"])

                pickup_distance = depot_distance(
                    depot,
                    order["pickup_lat"],
                    order["pickup_lon"]
                )

                if pickup_distance > 100:
                    rejection_reasons.add("Pickup is more than 100 km from depot")
                    continue

                delivery_distance = haversine(
                    order["pickup_lat"],
                    order["pickup_lon"],
                    order["drop_lat"],
                    order["drop_lon"]
                )

                total_distance = pickup_distance + delivery_distance

                trip_hours = total_distance / 40 + 0.5

                total_hours = (
                    float(driver["hours_driven_today"]) + trip_hours
                )

                if total_hours > 9:
                    rejection_reasons.add("Driver exceeds 9-hour daily limit")
                    continue

                # Suitability scoring
                score = 0

                score += float(driver["rating"]) * 10

                score += 20 if order["priority"] == "express" else 0

                score -= (
                    float(truck["capacity_kg"])
                    - float(order["weight_kg"])
                ) * 0.01

                score -= trip_hours

                valid_pairs.append({
                    "driver_id": driver_id,
                    "truck_id": truck_id,
                    "distance_km": round(total_distance, 2),
                    "estimated_hours": round(trip_hours, 2),
                    "score": score,
                    "reason": (
                        "Selected because the driver and truck satisfy "
                        "all hard rules and have the highest suitability "
                        "score among valid pairs."
                    )
                })

        if not valid_pairs:
            return {
                "routed": False,
                "order_id": order_id,
                "reason": "No valid driver and truck combination",
                "rejections": sorted(rejection_reasons)
            }

        best = max(valid_pairs, key=lambda x: x["score"])

        result = {
            "order_id": order_id,
            **best
        }

        save_assignment(result)

        return {
            "routed": True,
            **result
        }

def cancel_assignment(order_id):
    with lock:
        assignments = get_assignments()

        assignment = next(
            (
                a for a in assignments
                if a["order_id"] == str(order_id)
            ),
            None
        )

        if not assignment:
            return {"success": False, "reason": "Assignment not found"}

        if assignment["status"] != "assigned":
            return {"success": False, "reason": "Assignment is not active"}

        update_status(order_id, "cancelled")

        return {
            "success": True,
            "message": "Assignment cancelled. Driver and truck are free."
        }

def complete_assignment(order_id):
    global drivers

    with lock:
        assignments = get_assignments()

        assignment = next(
            (
                a for a in assignments
                if a["order_id"] == str(order_id)
            ),
            None
        )

        if not assignment:
            return {"success": False, "reason": "Assignment not found"}

        if assignment["status"] != "assigned":
            return {"success": False, "reason": "Assignment is not active"}

        driver_index = drivers.index[
            drivers["driver_id"].astype(str)
            == assignment["driver_id"]
        ].tolist()

        if driver_index:
            idx = driver_index[0]

            drivers.at[idx, "hours_driven_today"] = (
                float(drivers.at[idx, "hours_driven_today"])
                + float(assignment["estimated_hours"])
            )

        update_status(order_id, "completed")

        return {
            "success": True,
            "message": "Delivery completed. Truck is free.",
            "driver_id": assignment["driver_id"],
            "hours_added": assignment["estimated_hours"]
        }