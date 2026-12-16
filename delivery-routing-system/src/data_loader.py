
import pandas as pd
from pathlib import Path

# Find the main project folder
BASE_DIR = Path(__file__).resolve().parent.parent

# CSV file locations
DATA_DIR = BASE_DIR / "data"

DRIVERS_FILE = DATA_DIR / "drivers.csv"
TRUCKS_FILE = DATA_DIR / "trucks.csv"
ORDERS_FILE = DATA_DIR / "orders.csv"

def load_csv_files():

    print("\nDELIVERY ROUTING SYSTEM")
    print("=======================")

    # Check whether all files exist
    files = [DRIVERS_FILE, TRUCKS_FILE, ORDERS_FILE]

    for file in files:
        if not file.exists():
            raise FileNotFoundError(f"File not found: {file}")

    # Read CSV files
    drivers = pd.read_csv(DRIVERS_FILE)
    trucks = pd.read_csv(TRUCKS_FILE)
    orders = pd.read_csv(ORDERS_FILE)

    print("\nCSV FILES LOADED SUCCESSFULLY")

    return drivers, trucks, orders

def validate_fleet(drivers, trucks):

    # Fleet master data must have unique IDs and no missing fields
    for name, df, id_column in [
        ("Drivers", drivers, "driver_id"),
        ("Trucks", trucks, "truck_id")
    ]:

        if df.isnull().any().any():
            raise ValueError(f"{name} contains missing values.")

        if df[id_column].duplicated().any():
            raise ValueError(f"{name} contains duplicate IDs.")

    valid_depots = {"DEL", "BOM", "BLR", "HYD"}

    if not set(drivers["depot"]).issubset(valid_depots):
        raise ValueError("Drivers contain unknown depots.")

    if not set(trucks["depot"]).issubset(valid_depots):
        raise ValueError("Trucks contain unknown depots.")

    if not set(drivers["licence_class"]).issubset({"LMV", "HMV"}):
        raise ValueError("Invalid driver licence class.")

    if not set(trucks["status"]).issubset({"available", "maintenance"}):
        raise ValueError("Invalid truck status.")

    if not drivers["hours_driven_today"].between(0, 24).all():
        raise ValueError("Invalid driver working hours.")

    if not drivers["rating"].between(1, 5).all():
        raise ValueError("Invalid driver rating.")

    for column in ["capacity_kg", "capacity_m3", "gvw_kg"]:
        if (trucks[column] <= 0).any():
            raise ValueError(f"Invalid truck value: {column}")

def validate_orders(orders):

    orders = orders.copy()

    rejected = []

    # Identify all duplicate order IDs
    duplicate_ids = set(
        orders.loc[
            orders["order_id"].duplicated(keep=False),
            "order_id"
        ]
    )

    # Check each order
    for index, order in orders.iterrows():

        reasons = []

        if pd.isna(order["order_id"]) or not str(order["order_id"]).strip():
            reasons.append("Missing order ID")

        if order["order_id"] in duplicate_ids:
            reasons.append("Duplicate order ID")

        if pd.isna(order["customer"]) or not str(order["customer"]).strip():
            reasons.append("Missing customer")

        if order["weight_kg"] <= 0:
            reasons.append("Weight must be greater than zero")

        if order["volume_m3"] <= 0:
            reasons.append("Volume must be greater than zero")

        if order["priority"] not in ["express", "standard"]:
            reasons.append("Unknown priority")

        # Validate geographical coordinates
        for column, minimum, maximum in [
            ("pickup_lat", -90, 90),
            ("drop_lat", -90, 90),
            ("pickup_lon", -180, 180),
            ("drop_lon", -180, 180)
        ]:

            value = order[column]

            if pd.isna(value) or not minimum <= value <= maximum:
                reasons.append(f"Invalid {column}")

        if reasons:

            rejected.append({
                "order_id": order["order_id"],
                "reason": "; ".join(reasons)
            })

    # Separate valid and rejected orders
    rejected_ids = {
        item["order_id"] for item in rejected
    }

    valid_orders = orders[
        ~orders["order_id"].isin(rejected_ids)
    ].copy()

    rejected_orders = pd.DataFrame(
        rejected,
        columns=["order_id", "reason"]
    )

    return valid_orders, rejected_orders

def generate_report(drivers, trucks, orders, valid_orders, rejected_orders):

    print("\nDATA INSPECTION REPORT")
    print("======================")

    print("\nDRIVERS")
    print("Total records:", len(drivers))
    print("Available for duty:", drivers["on_duty"].sum())

    print("\nTRUCKS")
    print("Total records:", len(trucks))
    print("Available trucks:", (trucks["status"] == "available").sum())
    print("Maintenance trucks:", (trucks["status"] == "maintenance").sum())

    print("\nORDERS")
    print("Original orders:", len(orders))
    print("Valid orders:", len(valid_orders))
    print("Rejected orders:", len(rejected_orders))

    print("\nREJECTION DETAILS")

    if len(rejected_orders) > 0:
        print(rejected_orders.to_string(index=False))
    else:
        print("No rejected orders.")

    # Save validation results
    valid_orders.to_csv(
        DATA_DIR / "valid_orders.csv",
        index=False
    )

    rejected_orders.to_csv(
        DATA_DIR / "rejected_orders.csv",
        index=False
    )

    print("\nValidation files saved successfully.")

if __name__ == "__main__":

    drivers, trucks, orders = load_csv_files()

    validate_fleet(drivers, trucks)

    valid_orders, rejected_orders = validate_orders(orders)

    generate_report(
        drivers,
        trucks,
        orders,
        valid_orders,
        rejected_orders
    )

    print("\nDATA LOADING COMPLETED!")