# How to deploy a Side Cluster (hodling only proxy, DEM and SBPs)

put

```
PRIVATE_DOCKER_REGISTRY="<your registry, e.g. docker.io/<your-account>>"
SEQAM_K8S_CLUSTER_ID="<YOUR-CLUSTER-ID> like WFW, T-SYSTEMS or IONOS"
SEQAM_CENTRAL_HOST="<EXTERNAL PUBLIC IP of the Central cluster>"
CLUSTER_HOST="<EXTERNAL PUBLIC IP of the current Side cluster>"
OTLP_URL="$SEQAM_CENTRAL_HOST:4317"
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

kubectl apply -n seqam -f bare-composes/seqam-central/k8s-only-daemon-sets.yaml
```
