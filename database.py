from storage import append_record

class Database: 
    def __init__(self):
        self.entries = []

    def set(self, key, value):

        record = f'SET {key} {value}\n'

        append_record(record)

        for entry in self.entries:
            #to access Only the key: you would do the zero index of that entry. 
            if entry[0] == key:
                entry[1] = value
                return 
        self.entries.append([key, value])

                 


    def get(self, key):
        for entry in self.entries:
            if entry[0] == key:
                return entry[1]
        return None
