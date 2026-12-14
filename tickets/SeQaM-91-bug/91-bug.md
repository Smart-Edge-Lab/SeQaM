# SeQaM-91

Current implementation in https://git.inf.fh-dortmund.de/01/smart-edge-lab/emulate-edge-diagnostics-platform/-/blob/feat/SeQaM-91/common/src/seqam_data_fh_dortmund_project_emulate/energy.py?ref_type=heads#L206

```
Active Power: sensor_values[0].values[0][9].v



Value: 0.006 (Kilowatts)

This is the real power being used by the device to do work. For energy consumption analysis, this is one of the most critical values. To get it in Watts, multiply by 1000 (so, 6 Watts).
```

seems to be wrong. 

Please compare Active power in

![idle cpu power consumption](gui-on-idle-cpu.png)

and [idle cpu power consumption response](response-on-idle-cpu.json)

And

![busy cpu power consumption](gui-on-busy-cpu.png)

and [busy cpu power consumption response](response-on-busy-cpu.json)

Please base your fix on `feat/SeQaM-91`.


-------------------------

Fixed in following two commits 
070a4a43a123bd8db4fda7b0f072ec529feb3df4
c849345575f0e0b670bb1ad5603562b5a53afcd6

Fix merged to feat/SeQaM-91 branch
