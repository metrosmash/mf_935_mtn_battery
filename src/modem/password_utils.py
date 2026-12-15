import hashlib


def derive_inner_hash(raw_password: str) -> str:
    return hashlib.sha256(raw_password.encode()).hexdigest().upper()


def calculate_ad(cr_version, wa_inner_version, rd):
    inner_hash = hashlib.sha256((wa_inner_version + cr_version).encode('utf-8')).hexdigest().upper()

    return hashlib.sha256((inner_hash + rd).encode('utf-8')).hexdigest().upper()


def hash_password(inner_hash: str, ld: str) -> str:
    combined_hash = (inner_hash + ld).encode()

    hashed_password = hashlib.sha256(combined_hash)

    return hashed_password.hexdigest().upper()
    