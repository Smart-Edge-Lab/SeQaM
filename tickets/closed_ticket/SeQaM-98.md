# SeQaM-98 Raise exception if Unknown device in the event

**Problem Statement:** When an unknown device is specified in the event command, there is no indication about it. The API responds
with ***No Response*** message.

**For example:** If ***src_device_name='server1'*** and if ***'server1'*** is not configured, then any event using it will return ***"no response"***. 
There is no indication of error to the user.

----
**Requirement:** Output an error while running an ExperimentConfiguration seqam command reffering to a device that is 
absent in the ScenarioConfig.

----
**Solution:** Introduced try, except block to catch the exception of unknown source device and print it on the SeQaM Chat.