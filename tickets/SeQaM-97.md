# SeQaM-97 - Hardcode `include` parameter for plotting experiment statistics to metrics

**Requirement:** It is required to hardcode `include` parameter in `plot_experiment_statistics_for_app` function, which is the 
implementation of endpoint `/experiment-plots/{exp_name}/apps/{app_name}` to *metrics*

**Reason for change:** This endpoint plots the only metrics graph thus *include* parameter in the function can be hardcoded 
to *metrics* to avoid the need to specify this parameter while executing the endpointby user.