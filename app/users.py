def get_names(users):
    return {u.id: u.name for u in users}

def print_banner(users):
    for name in get_names(users):
        print(name.upper())