import os


def append_record(record, path="data.db"):
    with open(path, "a", encoding="utf-8", newline="\n") as file:
        file.write(record.rstrip("\n") + "\n")
        file.flush()
        os.fsync(file.fileno())


def read_records(path="data.db"):
    records = []
    try:
        with open(path, "r+b") as file:
            while True:
                position = file.tell()
                line = file.readline()
                if not line:
                    break
                if not line.endswith(b"\n"):
                    file.truncate(position)
                    file.flush()
                    os.fsync(file.fileno())
                    break
                records.append(line.decode("utf-8"))
    except FileNotFoundError:
        pass
    return records
