from enum import Enum


class StatisticsMeasure(str, Enum):
    mean = "mean"
    std = "std"
    min = "min"
    per_25 = "25%"
    per_50 = "50%"
    per_75 = "75%"
    max = "max"
