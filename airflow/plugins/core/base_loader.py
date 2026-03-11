from abc import ABC, abstractmethod
from typing import List, Any


class BaseLoader(ABC):

    def __init__(self, project_id: str):
        self.project_id = project_id

    @abstractmethod
    def upload(self, data: List[Any], destination: str) -> bool:
        pass
