import hashlib

def login(username, password):
    # BAD: no input validation, plain string comparison
    if username == "admin" and password == "password123":
        return True
    return False

def hash_password(password):
    # BAD: MD5 is insecure
    return hashlib.md5(password.encode()).hexdigest()
