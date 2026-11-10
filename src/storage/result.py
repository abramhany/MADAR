import random
storage = {}

def save_result (result:list[dict]):
    id=str(random.randint(1,10000))
    while True:
        if not id in storage:
            storage[id] = result
            return id
        else :
            continue

def read_result (id:str):
    if not id in storage:
        return "id not found"
    return storage[id] 
    
    