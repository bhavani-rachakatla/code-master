def divide(a, b):
    # BAD: no zero division check
    return a / b

def get_user(users, id):
    # BAD: no check if id exists
    return users[id]
