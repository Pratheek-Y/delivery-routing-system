from fastapi import FastAPI
from typing import List

from src.routing import (
    drivers,
    trucks,
    route_order,
    get_assignments,
    cancel_assignment,
    complete_assignment
)

app = FastAPI(
    title="Delivery Routing System",
    description="API for assigning delivery drivers and trucks",
    version="1.0"
)

@app.get("/health")
def health():
    return {
        "status": "running",
        "message": "Delivery Routing System is working"
    }

@app.get("/drivers")
def get_drivers(available_only: bool = False):
    result = drivers.copy()

    if available_only:
        active_ids = {
            a["driver_id"] for a in get_assignments()
            if a["status"] == "assigned"
        }

        result = result[
            ~result["driver_id"].astype(str).isin(active_ids)
            & result["on_duty"].astype(str).str.lower().isin(
                ["true", "1"]
            )
        ]

    return result.to_dict(orient="records")

@app.get("/trucks")
def get_trucks(available_only: bool = False):
    result = trucks.copy()

    if available_only:
        active_ids = {
            a["truck_id"] for a in get_assignments()
            if a["status"] == "assigned"
        }

        result = result[
            (result["status"].astype(str).str.lower() == "available")
            & ~result["truck_id"].astype(str).isin(active_ids)
        ]

    return result.to_dict(orient="records")

@app.post("/orders/route")
def route_single_order(order: dict):
    return route_order(order)

@app.post("/orders/route-batch")
def route_batch(orders: List[dict]):
    # Express orders are handled first.
    # This gives urgent deliveries access to the best resources.
    sorted_orders = sorted(
        orders,
        key=lambda x: 0 if x.get("priority") == "express" else 1
    )

    results = []

    for order in sorted_orders:
        results.append(route_order(order))

    return {
        "total_orders": len(orders),
        "results": results
    }

@app.get("/assignments")
def list_assignments():
    return get_assignments()

@app.get("/assignments/{order_id}")
def get_assignment(order_id: str):
    for assignment in get_assignments():
        if assignment["order_id"] == order_id:
            return assignment

    return {
        "found": False,
        "reason": "Assignment not found"
    }

@app.delete("/assignments/{order_id}")
def delete_assignment(order_id: str):
    return cancel_assignment(order_id)

@app.post("/assignments/{order_id}/complete")
def mark_complete(order_id: str):
    return complete_assignment(order_id)