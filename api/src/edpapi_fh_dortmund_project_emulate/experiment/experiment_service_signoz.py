import os

import requests

from edpapi_fh_dortmund_project_emulate.common.DbService import DbService
from edpapi_fh_dortmund_project_emulate.common.signoz_table_names import distributed_signoz_index
from edpapi_fh_dortmund_project_emulate.energy.energy_spy import EnergySpy
from seqam_data_fh_dortmund_project_emulate.energy import KeyEnergyConsumptionValues
from seqam_data_fh_dortmund_project_emulate.experiment import ExperimentStatistics
from edpapi_fh_dortmund_project_emulate.experiment.experiment_service import ExperimentService
from edpapi_fh_dortmund_project_emulate.experiment.merge_utils import merge_experiment_steps
from edpapi_fh_dortmund_project_emulate.metric.MetricService import MetricService
from edpapi_fh_dortmund_project_emulate.metric.net_spy_service import NetSpyService
from seqam_data_fh_dortmund_project_emulate.metric.router import RouterLoad
from edpapi_fh_dortmund_project_emulate.metric.router_service import RouterService
from seqam_data_fh_dortmund_project_emulate.span import Span
from edpapi_fh_dortmund_project_emulate.span.SpanService import SpanService
from seqam_5g_spy_fh_dortmund_project_emulate.ue_rtt_service import UeRttService
from seqam_5g_spy_fh_dortmund_project_emulate.ue_status_service import UeStatusService
from seqam_mqtt_spy_fh_dortmund_project_emulate.mqtt_service import MqttService
from seqam_wifi_spy_fh_dortmund_project_emulate.wifi_service import WiFiService
from seqam_data_fh_dortmund_project_emulate.system_state import SystemState, ClockDrift
from seqam_data_fh_dortmund_project_emulate.net_spy import NetSpyMetrics

EXPERIMENT_DISPATCHER_SERVICE = 'experiment_dispatcher_fh_dortmund_project_emulate'


class ExperimentServiceSignoz(ExperimentService):
    def get_experiment_statistics_for_app(
        self,
        exp_name: str,
        app_name: str,
        extra_statistics: bool = False,
        raw_data: bool = False,
        nanos: bool = False,
        experiment_segments: list[ExperimentStatistics] | None = None,
        include: list[str] | None = None,
        minimal_segment_duration: float = 1000.0,
    ) -> list[ExperimentStatistics]:
        if experiment_segments is None:
            experiment_segments = merge_experiment_steps([
                ExperimentStatistics(
                    commands=[str(es.name)],
                    indexes=[i],
                    start_time=es.timestamp,
                    end_time=es.timestamp + es.duration,
                ) for i, es in enumerate(self.get_experiment_by_name(exp_name))
            ])

        def metrics(es: ExperimentStatistics) -> list[SystemState]:
            if include and ('metrics' not in include):
                return []
            return self.metric_service.get_host_metrics_in_time_range(
                host=None,
                start_time=es.start_time,
                end_time=es.end_time,
            )

        def router_metrics(es: ExperimentStatistics) -> list[RouterLoad]:
            if include and ('router_metrics' not in include):
                return []
            return self.router_service.get_router_load(
                router_name=None,
                nic=None,
                limit=None,
                start_time=es.start_time,
                end_time=es.end_time,
            )

        def net_spy_metrics(es: ExperimentStatistics) -> list[NetSpyMetrics]:
            if include and ('net_spy_metrics' not in include):
                return []
            return self.net_spy_service.get(
                name=None,
                start_time=es.start_time,
                end_time=es.end_time,
                limit=None,
            )

        def energy_consumption(es: ExperimentStatistics) -> list[KeyEnergyConsumptionValues]:
            if include and ('energy_consumption' not in include):
                return []
            return self.energy_spy.get(
                device_name=None,
                start_time=es.start_time,
                end_time=es.end_time,
                limit=None,
            )

        def clock_drifts(es: ExperimentStatistics) -> list[ClockDrift]:
            if include and ('clock_drifts' not in include):
                return []

            prometheus_url = os.getenv("PROMETHEUS_URL", "http://prometheus:9090")
            query = "node_timex_offset_seconds"
            start = es.start_time / 1000
            end = es.end_time / 1000
            step = "15s"

            try:
                response = requests.get(
                    f"{prometheus_url}/api/v1/query_range",
                    params={
                        "query": query,
                        "start": str(start),
                        "end": str(end),
                        "step": step,
                    },
                    timeout=5
                )
                response.raise_for_status()
                data = response.json()

                results = []
                if data["status"] == "success":
                    for result in data["data"]["result"]:
                        prometheus_metric = result["metric"]
                        host = prometheus_metric.get("host", prometheus_metric.get("instance", "unknown"))
                        # result["values"] is a list of [timestamp, value]
                        for ts, val in result["values"]:
                            results.append(ClockDrift(
                                time=float(ts),
                                host=host,
                                offset_seconds=float(val)
                            ))
                return results
            except Exception as e:
                print(f"Error fetching clock drifts from Prometheus: {e}")
                return []

        return [
            ExperimentStatistics(
                commands=es.commands,
                indexes=es.indexes,
                start_time=es.start_time,
                end_time=es.end_time,
                span_statistics=self.span_service.get_span_statistics(
                    app_name=app_name,
                    start_time=es.start_time,
                    duration=es.duration,
                    extra_statistics=extra_statistics,
                    raw_data=raw_data,
                    nanos=nanos,
                ),
                metrics=metrics(es),
                clock_drifts=clock_drifts(es),
                router_metrics=router_metrics(es),
                net_spy_metrics=net_spy_metrics(es),
                five_g_ue_status=[] if include and ('five_g_ue_status' not in include) else
                self.ue_status_service.get_ue_status(
                    ue_name=None,
                    start_time=es.start_time,
                    end_time=es.end_time,
                    limit=None,
                ),
                five_g_ue_rtt=[] if include and ('five_g_ue_rtt' not in include) else
                self.ue_rtt_service.get_ue_rtt(
                    ue_name=None,
                    start_time=es.start_time,
                    end_time=es.end_time,
                    limit=None,
                ),
                wifi_metrics=[] if include and ('wifi_metrics' not in include) else
                self.wifi_service.get_wifi_metrics(
                    device_name=None,
                    start_time=es.start_time,
                    end_time=es.end_time,
                    limit=None,
                ),
                energy_consumption=energy_consumption(es),
                mqtt_messages=[] if include and ('mqtt_messages' not in include) else
                self.mqtt_service.get_mqtt_messages(
                    broker_host=None,
                    topic=None,
                    start_time=es.start_time,
                    end_time=es.end_time,
                    limit=None,
                ),
            ) for es in experiment_segments
            if es.duration > minimal_segment_duration
        ]

    def __init__(
        self,
        span_service: SpanService,
        db_service: DbService,
        metric_service: MetricService,
        router_service: RouterService,
        net_spy_service: NetSpyService,
        ue_status_service: UeStatusService,
        ue_rtt_service: UeRttService,
        wifi_service: WiFiService,
        mqtt_service: MqttService,
    ) -> None:
        super(ExperimentServiceSignoz, self).__init__()
        self.span_service = span_service
        self.db_service = db_service
        self.metric_service = metric_service
        self.router_service = router_service
        self.net_spy_service = net_spy_service
        self.ue_status_service = ue_status_service
        self.ue_rtt_service = ue_rtt_service
        self.wifi_service = wifi_service
        self.mqtt_service = mqtt_service
        self.energy_spy = EnergySpy()

    def get_experiment_by_name(self, name: str) -> list[Span]:
        parent_span = self.span_service.get_spans(
            app_name=EXPERIMENT_DISPATCHER_SERVICE,
            span_name=name,
            limit=1
        )
        return (
            self.span_service.get_child_spans(
                app_name=EXPERIMENT_DISPATCHER_SERVICE,
                trace_id=parent_span[0].trace_id,
                span_id=parent_span[0].span_id
            ) if parent_span else []
        ) or parent_span

    def get_experiments(self) -> list[str]:
        sql = f'''
        SELECT DISTINCT name
        FROM {distributed_signoz_index}
        WHERE (serviceName = '{EXPERIMENT_DISPATCHER_SERVICE}') AND (parentSpanID = '')
        ORDER BY timestamp DESC
        LIMIT 100
        '''
        return self.db_service.get_str_list(sql)
