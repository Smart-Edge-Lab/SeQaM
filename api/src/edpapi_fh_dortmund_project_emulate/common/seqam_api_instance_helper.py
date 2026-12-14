import uuid


class SeqamApiInstanceHelper:

    _instance_id: str | None = None

    @classmethod
    def get_instance_id(cls) -> str:
        if cls._instance_id is None:
            cls._instance_id = str(uuid.uuid4())
        return cls._instance_id
