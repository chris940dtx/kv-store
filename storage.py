def append_record(record):
    with open("data.db", "a") as file:
        file.write(record)
