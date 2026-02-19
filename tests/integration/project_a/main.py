def used():
    return 1

def unused_func(): # This is dead code
    return 2

if __name__ == "__main__":
    print(used())
