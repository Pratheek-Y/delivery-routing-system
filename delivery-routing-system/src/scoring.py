
def calculate_score(driver, truck, order):
    """
    Calculate suitability score for a valid driver-truck pair.
    Higher score means a better match.
    """

    score = 0

    # 1. Prefer smaller trucks that can carry the order
    if truck["capacity_kg"] >= order["weight_kg"]:
        score += 20

    if truck["capacity_m3"] >= order["volume_m3"]:
        score += 20

    # 2. Prefer trucks with less unused capacity
    weight_usage = order["weight_kg"] / truck["capacity_kg"]
    volume_usage = order["volume_m3"] / truck["capacity_m3"]

    score += int(weight_usage * 15)
    score += int(volume_usage * 15)

    # 3. Prefer highly rated drivers
    score += int(driver["rating"] * 5)

    # 4. Avoid using hazmat resources unnecessarily
    if not order["hazmat"]:
        if driver["hazmat_certified"]:
            score -= 10

        if truck["hazmat_approved"]:
            score -= 10

    # 5. Prefer drivers with fewer hours already driven
    score += int((9 - driver["hours_driven_today"]) * 2)

    # 6. Prefer matching refrigerated trucks for temperature orders
    if order["temp_controlled"] and truck["refrigerated"]:
        score += 10

    return score

if __name__ == "__main__":

    driver = {
        "rating": 4.5,
        "hazmat_certified": False,
        "hours_driven_today": 2
    }

    truck = {
        "capacity_kg": 1000,
        "capacity_m3": 10,
        "hazmat_approved": False,
        "refrigerated": False
    }

    order = {
        "weight_kg": 500,
        "volume_m3": 5,
        "hazmat": False,
        "temp_controlled": False
    }

    result = calculate_score(driver, truck, order)

    print("DRIVER AND TRUCK SCORING")
    print("=======================")
    print("Suitability Score:", result)