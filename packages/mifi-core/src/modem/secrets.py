import os
from abc import ABC, abstractmethod

from dotenv import dotenv_values


class SecretProvider(ABC):
    @abstractmethod
    def get_inner_hash(self) -> str:
        pass


class EnvSecretProvider(SecretProvider):
    def __init__(self, env: dict | None = None):
        self.env = env if env is not None else os.environ

    def get_inner_hash(self) -> str:
        return str(self.env.get("INNER_HASH", ""))

    @classmethod
    def from_dotenv(cls, env_path: str) -> "EnvSecretProvider":
        file_values = dotenv_values(env_path)
        merged = {key: value for key, value in file_values.items() if value is not None}
        merged.update(os.environ)
        return cls(merged)
