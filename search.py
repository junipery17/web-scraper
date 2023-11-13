import pickle

def search(query):
    queries = query.lower().split()
    found = []
    print(queries)
    
    with open('index/merge9.p', 'rb') as file:
        for q in queries:
            try:
                entry = pickle.load(file)
                while entry['token'] != q:
                    entry = pickle.load(file)
            except EOFError:
                pass  # Reached end without finding token
            if entry['token'] == q:
                found.append(entry)
    
    print([i[0] for i in found[0]['postings']])
        
if __name__ == '__main__':
    query = input('Enter search query: ')
    while query:
        search(query)
        query = input('Enter search query: ')