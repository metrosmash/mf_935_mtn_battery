import hashlib 
import time 


#FUNCTION MAKING 
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++
def raw_pass_hash(raw_password: str)-> str:
    """
    This function hashes the raw password and then stores the hash then discards the raw_password
    this is so we dont have to be hashing the raw_password every time.
    """
    raw_password_encoded = raw_password.encode() #converts the string to bytes 

    password_hash = hashlib.sha256(raw_password_encoded)

    return password_hash.hexdigest().upper()

def form_inner_hash(password_hash: str, LD: str) -> str:
    """
    combines the stored password_hash with the given LD then encodes it 
    """
    return (password_hash + LD).encode()

def form_outer_hash(inner_hash: str)-> str:
    """
    uses sha256 to hash the combined inner_hash
    """

    pre_outer_hash_object = hashlib.sha256(inner_hash)

    return pre_outer_hash_object.hexdigest().upper()



#LOCAL TESTING 
# raw_password = 

# raw_pass_encoded = raw_password.encode() #converts the string to bytes 

# pre_inner_hash_object = hashlib.sha256(raw_pass_encoded)

# inner = pre_inner_hash_object.hexdigest().upper()


the_inner_hash = form_inner_hash(inner_hash,LD)

print(form_outer_hash(the_inner_hash))

# would probably turn this file into a password utils file that just contains those functions or something