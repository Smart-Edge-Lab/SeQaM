#
ScenarioConfig should have server/ue with port.
This port is single number (Not an array)
When one runs network componenent (Network event manager) -> following is the error

```
c1@LC1:~/Network$ ./run.sh 
['iperf3', '-s', '-D']
I am registered {"code":422,"msg":"argument of type 'int' is not iterable","detail":["Traceback (most recent call last):","  
File \"starlette/middleware/errors.py\", line 164, in __call__","  
File \"starlette/middleware/exceptions.py\", line 65, in __call__","  File \"starlette/_exception_handler.py\", line 64, in wrapped_app","  
File \"starlette/_exception_handler.py\", line 53, in wrapped_app","  File \"starlette/routing.py\", line 756, in __call__","  
File \"starlette/routing.py\", line 776, in app","  File \"starlette/routing.py\", line 297, in handle","  
File \"starlette/routing.py\", line 77, in app","  File \"starlette/_exception_handler.py\", line 64, in wrapped_app","  
File \"starlette/_exception_handler.py\", line 53, in wrapped_app","  File \"starlette/routing.py\", line 72, in app","  
File \"fastapi/routing.py\", line 278, in app","  File \"fastapi/routing.py\", line 193, in run_endpoint_function","  
File \"starlette/concurrency.py\", line 42, in run_in_threadpool","  File \"anyio/to_thread.py\", line 56, in run_sync","  
File \"anyio/_backends/_asyncio.py\", line 2476, in run_sync_in_worker_thread","  
File \"anyio/_backends/_asyncio.py\", line 967, in run","  
File \"edpapi_fh_dortmund_project_emulate/app.py\", line 515, in register_component","  
File \"edpapi_fh_dortmund_project_emulate/communication/component_registrator.py\", 
line 78, in register_component","TypeError: argument of type 'int' is not iterable"]}
* Serving Flask app 'ModuleManagement.RestFactory'
* Debug mode: off
WARNING: This is a development server. Do not use it in a production deployment. Use a production WSGI server instead.
* Running on all addresses (0.0.0.0)
* Running on http://127.0.0.1:8887
* Running on http://10.20.232.19:8887
Press CTRL+C to quit
```

-------------------

Solved in the commit 029510c7dcc8f6afa0688001285e65f9b9797d9e