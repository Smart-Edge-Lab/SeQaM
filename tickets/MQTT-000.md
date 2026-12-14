1. Deploy an MQTT broker on @bare-composes/templates/seqam-central.k8s.template.yaml
and expose it to the outside world.

2. Add a new `DeviceType` called `mqtt_broker` in @common/src/ModuleManagement/DataModels/event.py

3. Add a database table `mqtt_messages` to store MQTT messages in @api/src/edpapi_fh_dortmund_project_emulate/migration/data

4. Allow watching particular MQTT topic of the `DeviceType.mqtt_broker` like it was done for `DeviceType.five_g_ue` in
@api/src/edpapi_fh_dortmund_project_emulate/watch/watch_service.py

5. The messages should be stored in the database table `mqtt_messages`.

6. Add new field `mqtt_messages` to the `ExperimentStatistics` model @common/src/seqam_data_fh_dortmund_project_emulate/experiment.py

7. Populate the field from the database table `mqtt_messages` in @api/src/edpapi_fh_dortmund_project_emulate/experiment/experiment_service_signoz.py
8. Create in @src/main/Test an MQTT publisher app that publishes payload with some random values for the following measures:
Latency, Handovers,
Retransmissions, number of connected users,
RSRP, SINR, RSRQ
