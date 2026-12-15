import os
from abc import ABC, abstractmethod


class SecretProvider(ABC):
    @abstractmethod
    def get_inner_hash(self) -> str:
        pass


class EnvSecretProvider(SecretProvider):
    def __init__(self, env: dict | None = None):
        self.env = env if env is not None else os.environ

    def get_inner_hash(self) -> str:
        return str(self.env.get("INNER_HASH", ""))
