import re


def get_time_in_seconds(time: str) -> int:
    time_parts = re.findall(r'\d+|\D+', time)
    time_value = int(time_parts[0])
    time_unit = time_parts[1]
    time_in_seconds = {
        's': time_value,
        'm': time_value * 60,
        'h': time_value * 3600
    }.get(time_unit, 0)
    return time_in_seconds
