import hashlib


def md5(text: str) -> str:
    return hashlib.md5(text.encode('utf-8')).hexdigest()


def calculate_login_hash(username: str, password: str, salt: str, nonce: str) -> str:
    """
    Calculates the final login hash based on the server's 3-step algorithm.
    """
    password_param = username + password
    hash1 = md5(password_param)
    print(f'hash1 = {hash1}')
    hash2 = md5(hash1 + salt)
    print(f'hash2 = {hash2}')
    final_hash = md5(hash2 + nonce)
    print(f'final_hash = {final_hash}')
    return final_hash
