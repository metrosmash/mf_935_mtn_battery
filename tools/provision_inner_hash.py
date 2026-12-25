import sys
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parent.parent / "packages" / "mifi-core" / "src"),
)

from modem.provision import provision


def main(env_path: str = ".env") -> None:
    provision(env_path)


if __name__ == "__main__":
    main(*sys.argv[1:2])
