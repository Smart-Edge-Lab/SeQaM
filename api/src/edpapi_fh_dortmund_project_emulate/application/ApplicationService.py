import abc


class ApplicationService:

    @abc.abstractmethod
    def get_apps(self) -> list[str]:
        """
        Gets list of monitored application(service) names

        :return: application names
        """
