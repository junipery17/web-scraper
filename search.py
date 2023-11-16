import pickle

def search(query: str) -> None:
    '''
    Given a query string, search for documents that have all the words in the query string.
    The search uses a boolean search of the words in the query string.
    '''
    queries = set(query.lower().split())
    found = []
    print(queries)
    
    with open('index/merge8.p', 'rb') as file:
        try:
            while len(queries) > 0:
                entry = pickle.load(file)
                if entry["token"] in queries:
                    found.append(entry)
                    queries.remove(entry["token"])
        except EOFError:
            pass  # Reached end without finding token

    
    print([i[0] for i in found[0]['postings']])
        
if __name__ == '__main__':
    query = input('Enter search query: ')
    while query:
        search(query)
        query = input('Enter search query: ')