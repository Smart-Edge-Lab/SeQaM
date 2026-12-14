# Constants.py

# Constants for the stress module
class StressEventConstants:
    REQUIRED_FIELDS = {"load", "time"}
    TIME_UNITS = {"s", "m", "h", "d", "y"}
    MEMORY_UNITS = {"b", "k", "m", "g"}


class CommonEventConstants:
    EXPERIMENT_ROUTE = "/experiment"
    HEALTH_ROUTE = "/health"


# Constants for the stress module
class DistrInfrastructureEventConstants(CommonEventConstants):
    CPU_LOAD_ROUTE = "/event/stress/cpu_load"
    STOP_CPU_LOAD_ROUTE = "/event/stop_cpu_load"
    MEMORY_LOAD_ROUTE = "/event/stress/memory_load"
    WATCH_ROUTE = "/event/watch"
    STOP_WATCH_ROUTE = "/event/stop_watch"


class DistrNetworkEventConstants(CommonEventConstants):
    BANDWIDTH_ROUTE = "/event/network/bandwidth"
    NETWORK_LOAD_ROUTE = "/event/network/load"
    STOP_NETWORK_LOAD_ROUTE = "/event/stop_network_load"
