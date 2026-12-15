import hashlib

from modem.password_utils import derive_inner_hash, hash_password


def test_inner_hash_matches_sha256_upper_hex():
    assert derive_inner_hash("abc") == "BA7816BF8F01CFEA414140DE5DAE2223B00361A396177A9CB410FF61F20015AD"


def test_login_hash_binds_inner_hash_to_nonce():
    inner = derive_inner_hash("abc")
    expected = hashlib.sha256((inner + "LD123").encode()).hexdigest().upper()

    assert hash_password(inner, "LD123") == expected


def test_different_passwords_produce_different_inner_hashes():
    assert derive_inner_hash("abc") != derive_inner_hash("abd")
