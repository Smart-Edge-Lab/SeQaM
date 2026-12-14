				
				
# WP0: Research prior to implementation  				

Market available solutions to replace K8s scheduler and Load Balancer -->3 	3			

## WP0-1: Install and try a Service Mesh (e.g., Istio) 🕸️

Set-up of individual work+test environment (VMs + K8s cluster + SeQaM) -->2(1Amin, 1 team) 	2			

Selection of technologies and trying out (1 service) --> 3 	3			

(hidden ultra secret) time for k8s warm-up + SeQaM 				


# WP1: Multi micro-services application  				

Select the application: decide -->1 	1			

Set up the application in a k8s cluster --> 1 	1			

Instrument the application -->  	3			
				

# WP2: Development of the algorithm 

Development of the SBA –SBP 	2	

Development of the cost-function 	3	(improvemnt - integration)		
				
# WP3: Customized K8s Load Balancer + Scheduler  				

## Analize means to interact/modify behavior of default k8s load balancer and scheduler (API calls) 	2			3

Yes, you can set weights to specify what fraction of requests are handled by each worker node, but it's an indirect, multi-step process.

Kubernetes load balancers (like a Service or Ingress) route traffic to **pods**, not directly to **nodes**. Therefore, to control the traffic fraction to a node, you must first control which pods run on that node and then apply weighted routing to those specific pods.

Here’s the two-step process:

-----

## \#\# Step 1: Segregate Pods onto Specific Nodes 🏷️

First, you need to ensure that specific groups of pods for your application run exclusively on the nodes you want to target. You can do this using **node labels** and a **`nodeSelector`** in your Deployment.

1.  **Label your nodes:** Assign a unique label to each worker node or group of nodes. For example, let's say you want 70% of traffic to go to `k8s-worker-1` and 30% to `k8s-worker-2`.
    ```bash
    # Label for the node that will handle more traffic
    kubectl label nodes k8s-worker-1 traffic-group=high-weight

    # Label for the node that will handle less traffic
    kubectl label nodes k8s-worker-2 traffic-group=low-weight
    ```
2.  **Create separate Deployments:** You'll need two different Deployments for the same application. Each one will use a `nodeSelector` to target the nodes you just labeled.
      * **Deployment for the "high-weight" node:** This Deployment forces its pods to run only on nodes with the `traffic-group=high-weight` label.

        ```yaml
        apiVersion: apps/v1
        kind: Deployment
        metadata:
          name: my-app-high-weight
        spec:
          replicas: 3
          template:
            spec:
              nodeSelector:
                traffic-group: high-weight # <-- Selects the first node
              # ... rest of your pod template
        ```

      * **Deployment for the "low-weight" node:** This one targets the `traffic-group=low-weight` label.

        ```yaml
        apiVersion: apps/v1
        kind: Deployment
        metadata:
          name: my-app-low-weight
        spec:
          replicas: 2
          template:
            spec:
              nodeSelector:
                traffic-group: low-weight # <-- Selects the second node
              # ... rest of your pod template
        ```

Now you have two distinct sets of pods running on specific, isolated nodes.

-----

## \#\# Step 2: Apply Weighted Routing Using an Ingress 🚦

With your pods segregated, you can now use an advanced load balancer, like an **NGINX Ingress Controller**, to apply weights. You'll create two Services, one for each Deployment, and then use Ingress "canary" annotations to split the traffic.

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: weighted-traffic-ingress
  annotations:
    nginx.ingress.kubernetes.io/canary: "true"
    # This sends 30% of traffic to the canary service (low-weight pods)
    nginx.ingress.kubernetes.io/canary-weight: "30"
spec:
  rules:
  - host: myapp.example.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          # This is the primary service, targeting pods on the 'high-weight' node.
          # It receives the remaining 70% of traffic.
          service:
            name: service-for-high-weight-pods
            port:
              number: 80
---
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: weighted-traffic-ingress-canary
  annotations:
    nginx.ingress.kubernetes.io/canary: "true"
spec:
  rules:
  - host: myapp.example.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          # This is the canary service, targeting pods on the 'low-weight' node.
          # It receives 30% of traffic as defined by the main Ingress annotation.
          service:
            name: service-for-low-weight-pods
            port:
              number: 80
```

By combining these two steps, you've effectively set weights that determine the fraction of requests handled by each worker node.

## Interact with the K8s scheduler 	3			4.5

## Modify the Load Balancer policy 	5			7.5
				0
				0


# WP4: SeQaM 				0

Integrate POD metrics (CPU, memory, energy estimation) 	2			3

Integrate energy meter device metrics 	2	requires to buy additional		3

Integrate worker node metrics (energy estimation) 	2			3

Develop filters for granularity of data collection 	3			4.5

Integrate CO2 rank 	2	keep it static for the demo		3

Integrate K8s management APIs (modules required) 	2			3
				0

## WP4 Tickets

* WP4-1 Output an error while running an ExperimentConfiguration seqam command 
  reffering to a device that is absent in the ScenarioConfig.

# WP5: Estimate energy consumption and CO2 				0

Find a model to relate HW metrics to energy from state-of-art	2			3

Estimate energy consumption of the WN 	2			3

Estimate energy consumption of the PODs 	2			3

Experiment of validation	4			6
				0


# WP6: Demo preparation 				0

Test and validate system functionality 	3			4.5

Algorithm and methodology fine-tunning  	5			7.5

Create a working demo 	5			7.5
				0


# WP7: Documentation  				0

System specification 	2			3

APIs documentation  	2			3

Demo user guide 	2			3
				
				
				
				consider 5h per day