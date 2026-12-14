# SeQaM-95-Bug

Following endpoints:
* GET /experiments/{exp_name}/apps/{app_name}
* GET /experiment-plots/{exp_name}/apps/{app_name}
* GET /observations/apps/{app_name}

Throws error *"TypeError: Failed to execute 'fetch' on 'Window': Request with GET/HEAD method cannot have body."*

**Root cause:** The parameter `include: list[str]` is passed as parameter to fastAPI which is not compatible. 
---
**Solution:** Parameter `include: list[str]` must be changed to string. Input should be provided as comma seperated string.
---
**file to change:** *api/src/edpapi_fh_dortmund_project_emulate/app.py*
---

Previous input:
["abc","def","efg"]

Changed input:
"abc,def,efg"

---
Resolved in Following commits
* 15c785054226a62907366cdbec7aac246b6c10d5
* a935915b0dd5edcc4257cd7e4ba8494362e78d0c