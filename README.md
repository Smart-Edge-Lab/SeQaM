

![Emulate](https://github.com/user-attachments/assets/bd3ef672-1c4e-42e8-b1ec-85cc0a9c7b4d)


The [EMULATE](https://www.fh-dortmund.de/microsite/smartedgelab/projekte/emulate.php?loc=en) project is part of the [8ra](https://www.8ra.com/) ("ORA" = continuum) Initiative. With more than 120 partners from 12 EU Member States, the 8ra Initiative aims to build Europe’s Next Generation Cloud Infrastructure and Services towards digital sovereignty, establishing a unified “cloud-edge continuum” that operates independently of any single provider.

Edge computing has become a widely accepted concept over the last decade, encompassing both public commercial solutions and private customized solutions for specific requirements. However, potential users of applications with real-time service quality requirements often lack appropriate tools to either assess the suitability of public edge service offerings or to plan, design, and build their customized edge computing solution. 

In EMULATE, we focus on building concepts and tools for measuring, analyzing, and optimizing the performance of edge services. Therefore, we have designed a service quality manager (SeQaM) that analyzes existing physical and emulated infrastructures and provides meaningful performance metrics to assess their suitability for time-critical edge applications. 


# SeQaM
The Service Quality Manager (SeQaM) is a tool developed to facilitate end-to-end service quality management for edge computing. The platform leverages telemetry for data collection from user equipment devices (UE), edge servers, and network components. This allows the correlation of multi-source information to identify and address the root causes of service quality degradation in edge computing. Furthermore, it allows the implementation of feedback mechanisms that enhance overall service quality in edge computing.

For all the information about SeQaM, please refer to our [WIKI](https://github.com/Smart-Edge-Lab/SeQaM/wiki).

## Installation

One script installs the whole platform on Ubuntu: SigNoz, the SeQaM central services and the agents on your devices.

```bash
git clone https://github.com/Smart-Edge-Lab/SeQaM.git
cd SeQaM
./install.sh --scenario my-scenario.json
```

See [INSTALL.md](INSTALL.md) for the requirements, the scenario file and a test setup on KVM virtual machines. The
container images are published on Docker Hub under [smartedgefhdo](https://hub.docker.com/u/smartedgefhdo). The
specification of the platform is [seqam-specification.md](seqam-specification.md).


## Acknowledgment

The EMULATE project is part of the IPCEI-CIS program (**I**mportant **P**roject of **C**ommon **E**uropean **I**nterest - Next Generation **C**loud **I**nfrastructure and **S**ervices), funded by the European Union and the Federal Ministry for Economic Affairs and Energy under research grant 13IPC012.



## Citation

In case you have found SeQaM useful, please cite our work as:

J. S. Burbano, Y. Pigovskyi, E.r Zhantileuov, I. Dokuchaev, M. Liyanage, A. K. Idrees and R. Schuster, "SeQaM: A Service Quality Manager for Edge Computing," 2025 International Wireless Communications and Mobile Computing (IWCMC), Abu Dhabi, United Arab Emirates, 2025, pp. 305-311, doi: 10.1109/IWCMC65282.2025.11059713.

J. S. Burbano, E. Zhantileuov, M. A. Salimi and R. Schuster, "Demo: End-to-End Service Quality Manager for Edge Computing," 2024 IEEE/ACM Symposium on Edge Computing (SEC), Rome, Italy, 2024, pp. 505-507, doi: 10.1109/SEC62691.2024.00059.

## Contributing
See the [Contributing](https://github.com/Smart-Edge-Lab/SeQaM/blob/main/Contributing.md) file for detailed guidelines on how to contribute to this project.

## Important Websites
* [SMART EDGE LAB](https://www.fh-dortmund.de/microsite/smartedgelab/index.php)
* [EMULATE PROJECT](https://www.fh-dortmund.de/microsite/smartedgelab/projekte/emulate.php?loc=en)
* [8RA INITIATIVE](https://www.8ra.com/)
* [BMWK Press Article](https://www.bmwk.de/Redaktion/EN/Artikel/Industry/ipcei-cis.html)



<p align="center"><img width="356" height="201" alt="logo_ministry_small" src="https://github.com/user-attachments/assets/8d576a93-7d32-48c9-806b-ebc47a9ecaee" />


