import pickle

def search(query):
    queries = query.lower().split()
    found = []
    print(queries)
    
    with open('url.p', 'rb') as file:
        url_table = pickle.load(file)
    
    with open('index.p', 'rb') as file:
        for q in queries:
            try:
                entry = pickle.load(file)  # Each line is in tuple (token, postings)
                while entry[0] != q:
                    entry = pickle.load(file)
            except EOFError:
                pass  # Reached end without finding token
            if entry[0] == q:
                found.append(entry)
    
    search_result = []
    if len(found) >= 2:
        search_result = intersect(found[0][1], found[1][1])
    else:
        search_result = [i[0] for i in found[0][1]]
    print(get_url_result(url_table, search_result))
    
def intersect(p1, p2):
    answer = []
    while p1 and p2:
        doc_id1 = p1[0][0]  
        doc_id2 = p2[0][0]
        
        if doc_id1 == doc_id2:
            answer.append(doc_id1)
            p1.pop(0)
            p2.pop(0)
        elif doc_id1 < doc_id2:
            p1.pop(0)
        else:
            p2.pop(0)
    return answer

def get_url_result(url_table, doc_id_list):
    return "".join(f'{i + 1}. {url_table[doc_id_list[i]]}\n' for i in range(5)).rstrip('\n')
        
if __name__ == '__main__':
    query = input('Enter search query: ')
    while query:
        search(query)
        query = input('Enter search query: ')