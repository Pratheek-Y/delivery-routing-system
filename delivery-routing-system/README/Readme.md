# Delivery Routing System

## Project Overview

The Delivery Routing System automatically assigns suitable
drivers and trucks to customer delivery orders.

It uses Python, Pandas, FastAPI, SQLite and the Haversine formula.

## Technologies

- Python
- Pandas
- FastAPI
- SQLite
- Uvicorn
- Pytest

## Project Structure

- data: Input CSV files
- src: Application source code
- tests: Automated tests
- assignments.db: Saved assignment records

## Routing Rules

1. Driver must be on duty.
2. Truck must be available.
3. Truck must have sufficient weight and volume capacity.
4. Temperature-controlled orders require refrigerated trucks.
5. Hazmat orders require an approved truck and certified driver.
6. Trucks above 7500 kg GVW require an HMV driver.
7. Driver and truck must belong to the same depot.
8. Driver must not exceed 9 hours of driving per day.
9. Pickup must be within 100 km of the depot.

## Distance Calculation

The Haversine formula calculates straight-line distance.

Estimated trip time:

(distance from depot to pickup + distance from pickup to drop)
 / 40 + 0.5 hours handling

## Suitability Scoring

Valid combinations are ranked using:

- Driver rating
- Express-order priority
- Truck capacity efficiency
- Estimated trip duration

Hard rules are checked before scoring.

## Run the Project

Install dependencies:

pip install -r requirements.txt

Start the API:

uvicorn src.api:app --reload

Open API documentation:

http://127.0.0.1:8000/docs

## API Endpoints

GET /health

GET /drivers

GET /trucks

POST /orders/route

POST /orders/route-batch

GET /assignments

GET /assignments/{order_id}

DELETE /assignments/{order_id}

POST /assignments/{order_id}/complete

## Database

SQLite stores assignment records so they remain available
after the API restarts.

## Future Improvements

- Persist driver working hours in the database.
- Add authentication.
- Add more detailed automated tests.
- Use a production database for concurrent requests.
- Integrate real road distance and traffic information.