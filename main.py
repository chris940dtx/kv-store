from database import Database

db = Database()

while True: 
    try:
        user_input = input()
    except EOFError:
        break
    
    parts = user_input.split()

    if not parts:
        print("invalid command")
        continue

    command = parts[0].upper()

    #extract commands from parts. by checking the first keyword what it euqals to SET, GET, EXIT
    if command == "SET" and len(parts) == 3: 
        key = parts[1]
        value = parts[2]
        db.set(key,value)
    
    elif command == "GET" and len(parts) == 2: 
        key = parts[1]
        print(db.get(key))
    
    elif command == "EXIT" and len(parts) == 1: 
        break   
    
    else:
        print("Invalid command")