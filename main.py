import shlex

from database import Database


def output(value):
    print("" if value is None else value, flush=True)


def run_command(db, parts):
    command = parts[0].upper()
    args = parts[1:]
    count = len(args)

    if command == "SET" and count == 2:
        db.set(*args)
        output("OK")
    elif command == "GET" and count == 1:
        output(db.get(args[0]))
    elif command == "DEL" and count == 1:
        output(db.delete(args[0]))
    elif command == "EXISTS" and count == 1:
        output(db.exists(args[0]))
    elif command == "MSET" and count >= 2 and count % 2 == 0:
        db.mset(zip(args[::2], args[1::2]))
        output("OK")
    elif command == "MGET" and count >= 1:
        for value in db.mget(args):
            output("nil" if value is None else value)
    elif command == "EXPIRE" and count == 2:
        output(db.expire(args[0], int(args[1])))
    elif command == "TTL" and count == 1:
        output(db.ttl(args[0]))
    elif command == "RANGE" and count == 2:
        for key in db.range_keys(*args):
            output(key)
        output("END")
    elif command == "BEGIN" and count == 0:
        db.begin()
        output("OK")
    elif command == "COMMIT" and count == 0:
        db.commit()
        output("OK")
    elif command == "ABORT" and count == 0:
        db.abort()
        output("OK")
    elif command == "HSET" and count == 3:
        output(db.hset(*args))
    elif command == "HGET" and count == 2:
        output(db.hget(*args))
    elif command == "HGETALL" and count == 1:
        fields = db.hgetall(args[0])
        if not fields:
            output(None)
        for field, value in fields:
            output(f"{field} {value}")
    elif command == "LPUSH" and count == 2:
        output(db.lpush(*args))
    elif command == "RPUSH" and count == 2:
        output(db.rpush(*args))
    elif command == "LRANGE" and count == 3:
        items = db.lrange(args[0], int(args[1]), int(args[2]))
        if not items:
            output(None)
        for item in items:
            output(item)
    elif command == "LPOP" and count == 1:
        output(db.lpop(args[0]))
    elif command == "INCR" and count == 1:
        output(db.incr(args[0]))
    elif command == "DECR" and count == 1:
        output(db.decr(args[0]))
    elif command == "FLUSHDB" and count == 0:
        db.flushdb()
        output("OK")
    elif command == "EXIT" and count == 0:
        return False
    else:
        output("Invalid command")
    return True


def main():
    db = Database()
    while True:
        try:
            user_input = input()
        except (EOFError, KeyboardInterrupt):
            break
        try:
            parts = shlex.split(user_input)
            if not parts:
                output("Invalid command")
                continue
            if not run_command(db, parts):
                break
        except ValueError as error:
            output(f"ERR {error}")


if __name__ == "__main__":
    main()
