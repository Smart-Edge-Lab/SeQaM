from edpapi_fh_dortmund_project_emulate.benchmark.models import OverallSystemMetricsBenchmark, SystemMetricsBenchmark, \
    NodeScore, ClusterScore
from seqam_data_fh_dortmund_project_emulate.system_state import SystemState


def get_scores(system_states: list[SystemState]) -> OverallSystemMetricsBenchmark:
    raw = [
        SystemMetricsBenchmark(
            node_name=system_state.host or '',
            cluster_id=system_state.cluster_id or '',
            util=system_state.cpu_state.core_times_diff200ms.user +
                system_state.cpu_state.core_times_diff200ms.system
                if system_state.cpu_state and system_state.cpu_state.core_times_diff200ms
                and system_state.cpu_state.core_times_diff200ms.user
                and system_state.cpu_state.core_times_diff200ms.system else 0,
            pressure=system_state.cpu_state.pressure_some.diff200ms
                if system_state.cpu_state and system_state.cpu_state.pressure_some else 0,
            steal=system_state.cpu_state.core_times_diff200ms.steal
                if system_state.cpu_state and system_state.cpu_state.core_times_diff200ms
                and system_state.cpu_state.core_times_diff200ms.steal else 0,
            cores=len(system_state.cpu_state.cpu.cpu_load)
                if system_state.cpu_state and system_state.cpu_state.cpu else 0,
            pods=system_state.pods.running if system_state.pods else 0,
        ) for system_state in system_states
    ]

    max_util = max([r.util for r in raw])
    max_pressure = max([r.pressure for r in raw])
    max_steal = max([r.steal for r in raw])
    max_cores = max([r.cores for r in raw])
    max_pods = max([r.pods for r in raw])

    normalized = [
        SystemMetricsBenchmark(
            node_name=r.node_name,
            cluster_id=r.cluster_id,
            util= 1 - r.util / max_util if max_util > 0 else 1,
            pressure= 1 - r.pressure / max_pressure if max_pressure > 0 else 1,
            steal= 1 - r.steal / max_steal if max_steal > 0 else 1,
            cores=  r.cores / max_cores if max_cores > 0 else 0,
            pods= 1 -r.pods / max_pods  if max_pods > 0 else 1,

        ) for r in raw
    ]

    node_scores = [NodeScore(cluster_id=n.cluster_id, node_name=n.node_name,
                             score=(n.util + n.steal + n.pressure + n.cores + n.pods) / 5) for n in normalized]

    node_score_by_cluster: dict[str, list[NodeScore]] = {}

    # Group node_scores by cluster_id
    for n in node_scores:
        node_score_by_cluster.setdefault(n.cluster_id, []).append(n)

    cluster_scores_raw = [
        ClusterScore(
            cluster_id=cluster_id,
            score=sum([n.score for n in node_scores])
        ) for cluster_id, node_scores in node_score_by_cluster.items()
    ]
    total_cluster_score = sum(c.score for c in cluster_scores_raw)
    return OverallSystemMetricsBenchmark(
        raw=raw,
        normalized=normalized,
        node_scores=node_scores,
        cluster_scores=[
            ClusterScore(
                cluster_id= c.cluster_id,
                score= c.score / total_cluster_score if total_cluster_score > 0 else 0
            ) for c in cluster_scores_raw
        ]
    )

    #
    # # --- CPU USER + SYSTEM
    # user = sum([c.user for c in cpu_state.core_times]) if cpu_state else None
    # system = sum([c.system for c in cpu_state.core_times]) if cpu_state else None
    #
    # # --- PRSR TOTAL DIFF
    # prsr_total_diff = sum(c.diff200ms for c in cpu_state.pressure_some) if cpu_state.pressure_some else None
    #
    # # --- CPU STEAL
    # steal = sum([c.steal for c in cpu_state.core_times]) if cpu_state and cpu_state.core_times else None
    #
    # # --- CPU CORES
    # cpu_cores = len(cpu_state.core_times) if cpu_state and cpu_state.core_times else None
    #
    # # --- PODS
    # num_pods = cpu_state.pods.running if cpu_state and cpu_state.pods else None


def to_dict_by_cluster_and_node(system_states: list[SystemState]) -> dict[str, dict[str, SystemState]]:
    system_state_by_cluster_by_node: dict[str, dict[str, SystemState]] = {}
    for system_state in system_states:
        system_state_by_cluster_by_node.setdefault(
            system_state.cluster_id or '', {}
        ).setdefault(system_state.host or '', system_state)
    return system_state_by_cluster_by_node
