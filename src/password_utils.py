import hashlib 



# calculate raw password hash
def hash_raw_password(raw_password: str)-> str:
    """
    This function hashes the raw password
    """
    raw_password_encoded = raw_password.encode() # converts the string to bytes 

    prefix_hash = hashlib.sha256(raw_password_encoded)

    return prefix_hash.hexdigest().upper()



# calculate password + LD hash
def hash_password(prefix_hash: str , LD: str) -> str:
    """
    uses sha256 to encrypt the stored hash of the raw password and the given LD
    """

    combined_hash = (prefix_hash + LD).encode()

    hashed_password = hashlib.sha256(combined_hash)

    return hashed_password.hexdigest().upper()

    