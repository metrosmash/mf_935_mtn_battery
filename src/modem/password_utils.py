import hashlib 


def calculate_ad(cr_version, wa_inner_version, rd):
    inner_hash = hashlib.sha256((wa_inner_version + cr_version).encode('utf-8')).hexdigest().upper()

    return hashlib.sha256((inner_hash + rd).encode('utf-8')).hexdigest().upper()


# calculate raw password hash
# def hash_raw_password(raw_password: str)-> str:
#     """
#     This function hashes the raw password
#     """
#     raw_password_encoded = raw_password.encode() # converts the string to bytes 

#     inner_hash = hashlib.sha256(raw_password_encoded)

#     return inner_hash.hexdigest().upper()



# calculate password + LD hash
def hash_password(inner_hash: str, ld: str) -> str:
    """
    uses sha256 to encrypt the stored hash of the raw password and the given ld
    """

    combined_hash = (inner_hash + ld).encode()

    hashed_password = hashlib.sha256(combined_hash)

    return hashed_password.hexdigest().upper()


class RawPasswordManagement:
    # Work on this later 
    """
    the main goal is to collect the raw password hash it and then store it 
    then we would be retrieving it anytime its needed thats this class role 
    """
    def __init__(self, raw_password):
        self.raw_password = raw_password
    
    def hash_raw_password(self, raw_password: str)-> str:
        """
        This function hashes the raw password
        """
        raw_password_encoded = raw_password.encode() # converts the string to bytes 

        inner_hash = hashlib.sha256(raw_password_encoded)

        return inner_hash.hexdigest().upper()
    
    def store_raw_password_hash(self):
        pass
    
    def retrieve_raw_password_hash(self):
        pass
    