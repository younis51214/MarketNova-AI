import math


def validate_fields(data, schema):

    if not isinstance(data, dict):
        raise ValueError("Invalid input data.")

    if set(data) != set(schema):
        raise ValueError("Missing or unexpected input fields.")

    result = {}

    for key, limits in schema.items():

        minimum, maximum = limits

        value = data[key]

        if type(value) not in (int, float):
            raise ValueError(f"Invalid {key}.")

        if not minimum <= value <= maximum:
            raise ValueError(f"{key} is outside allowed limits.")

        if not math.isfinite(value):
            raise ValueError(f"Invalid {key}.")

        result[key] = float(value)

    return result


def ratio(numerator, denominator, multiplier=1):

    if denominator <= 0:
        return None

    return round(
        numerator / denominator * multiplier,
        4
    )