import os
import sys
from typing import Any

ROOT_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))

sys.path.insert(0, ROOT_PATH)

from ModuleManagement.configuration_aware import ConfigurationAware
from Utilities.JsonReader import JsonReader


class ModuleEndpointGenerator(ConfigurationAware):
    """
    A class to generate module endpoints based on a configuration file.
    """

    def __init__(self) -> None:
        super().__init__()
        self._file_name_ = "ModuleConfig.json"
        self._file_path_ = os.path.join(self._home_path_, self._file_name_)
        self._reader_ = JsonReader(self._file_path_)
        self._module_data_ = self._reader_.readFile()


    def get_module_info(self, module_name:str) -> Any:
        """
        Retrieves module information from the configuration file.
        
        Parameters:
            module_name (str): The name of the module.
        
        Returns:
            The module information.
        
        Raises:
            Exception: If the module is not found in the configuration file.
        """
        module_name = module_name.lower()
        if not any(module_name in module for module in self._module_data_['modules']):
            raise Exception(f"Module {module_name} not found in configuration file")
        module_info = [value for module in self._module_data_['modules'] for value in module.values() if module_name in module]
        return module_info[0]
                

    def generate_endpoint(self, module_name:str, module_action:str) -> str:
        """
        Generates a module endpoint based on the module name and action.
        
        Parameters:
            module_name (str): The name of the module.
            module_action (str): The action of the module.
        
        Returns:
            The generated endpoint URL.
        
        Raises:
            Exception: If the module or action is not found in the configuration file.
        """ 
        module_action = module_action.lower()
        module_info = self.get_module_info(module_name)
        #validate if the action exists in the module
        if not any(module_action in actions for actions in module_info["paths"]):
            raise Exception(f"Action {module_action} not found in configuration file")
        url = "http://" + self._get_endpoint_host(module_info) + ":" + str(self._get_endpoint_port(module_info)) + self._get_endpoint_path(module_info["paths"], module_action)
        return url


    def _get_endpoint_host(self, module_info: dict[str, str]) -> str:
        """
        Retrieves the host from the module information.
        
        Parameters:
            module_info (str): The module information.
        
        Returns:
            The host IP.
        """
        return module_info["host"]


    def _get_endpoint_port(self, module_info: dict[str, str]) -> int:
        """
        Retrieves the port from the module information.
        
        Parameters:
            module_info (str): The module information.
        
        Returns:
            The port of the module.
        """
        return int(module_info["port"])
    

    def _get_endpoint_path(self, paths: list[dict[str,dict[str,str]]], module_action: str) -> str:
        """
        Retrieves the endpoint from the module paths based on the action.
        
        Parameters:
            paths (str): The module paths.
            module_action (str): The action to be performed with the module.
        
        Returns:
            The endpoint path.
        """
        for path in paths:
            if module_action in path:
                return path[module_action]["endpoint"]
            else:
                return "/"
        return ''
