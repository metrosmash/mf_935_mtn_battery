"""Write the derived inner password hash to the config file.

Prompts securely with no echo. The raw password is never stored, logged,
or retained beyond this run.
"""

import getpass

from .password_utils import derive_inner_hash


def provision(env_path: str = ".env") -> str:
    raw_password = getpass.getpass("MiFi password: ")
    try:
        inner_hash = derive_inner_hash(raw_password)
        with open(env_path, "w", encoding="utf-8") as handle:
            handle.write(f'INNER_HASH="{inner_hash}"\n')
        print(f"wrote INNER_HASH to {env_path}")
        return env_path
    finally:
        raw_password = ""
