NaN = float("NaN")


def to_float(value: str) -> float:
    return float(value.replace("None", "NaN"))


def split_value_and_unit(value_with_unit: str) -> tuple[float, str]:
    value, unit = value_with_unit.split(None, 1)
    return to_float(value), unit
