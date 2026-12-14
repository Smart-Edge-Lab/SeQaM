# How to deploy the Central Cluster (hodling the SeQaM api, Signoz, proxy, DEM, SBPs, SBC)

put

```
PRIVATE_DOCKER_REGISTRY="<your registry, e.g. docker.io/<your-account>>"
SEQAM_K8S_CLUSTER_ID="<YOUR-CLUSTER-ID> like WFW, T-SYSTEMS or IONOS"
SEQAM_CENTRAL_HOST="<EXTERNAL PUBLIC IP of your cluster>"
CLUSTER_HOST="$SEQAM_CENTRAL_HOST"
DATABASE_ENDPOINT="signoz-clickhouse" or "$SEQAM_CENTRAL_HOST" depending on how you deployed Signoz
OTLP_URL="signoz-otel-collector:4317" or "$SEQAM_CENTRAL_HOST:4317" depending on how you deployed Signoz
```

into `~/.seqam_fh_dortmund_project_emulate/env`
 
then log in to that registry with `docker login <registry>`.

```
./bare-composes/generate-docker-composes.sh

./api/bin/push-docker-images.sh
```

you can specify the `env` file name for the `generate-docker-composes.sh` using `--env-file` 
command line argument.


ensure that current value of `KUBECONFIG` environment variable points to the kubeconfig of your cluster, save the
Docker login of the registry as `k8s/.docker-config.json` (for example, a copy of `~/.docker/config.json`; it is ignored by
git) and do

```
./k8s/import-registry-secrets.sh

kubectl apply -n seqam -f bare-composes/seqam-central/k8s-deployment.yaml
```
