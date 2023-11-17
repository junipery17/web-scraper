import pickle

def search(query):
    queries = query.lower().split()
    found = []
    print(queries)
    
    with open('url.p', 'rb') as file:
        url_table = pickle.load(file)
    
    
        for q in queries:
            with open('index.p', 'rb') as file:
                try:
                    entry = pickle.load(file)  # Each line is in tuple (token, postings)
                    while entry[0] != q:
                        entry = pickle.load(file)
                except EOFError:
                    pass  # Reached end without finding token
                if entry[0] == q:
                    found.append(entry)
                
    search_result = []
    if len(found) >= len(queries):
        prev = None
        current = None
        next = None
        final_result = []
        while found:  # For each query entry
            current = found.pop(0)[1]
            if prev == None:
                prev = current
                continue
            prev = intersect(prev, current)  # Find intersection of postings  
        search_result = prev
    else:
        search_result = found[0][1]  # Gets first element (only one) and get its posting
    # Sort by frequency then docID
    print(get_url_result(url_table, [i[0] for i in sorted(search_result, key=lambda i : (i[1], i[0]))]))
    
def intersect(p1, p2):
    answer = []
    while p1 and p2:
        doc_id1 = p1[0][0]  
        doc_id2 = p2[0][0]
        
        if doc_id1 == doc_id2:
            posting = proximity(p1[0], p2[0])
            if posting is not None:
                answer.append(posting)
            p1.pop(0)
            p2.pop(0)
        elif doc_id1 < doc_id2:
            p1.pop(0)
        else:
            p2.pop(0)
    return answer

def proximity(p1, p2):
    answer = []
    freq = 0
    pos1 = p1[2]
    pos2 = p2[2]
    for p in pos1:
        for i in pos2:
            if abs(p - i) == 1:
                freq += 1
                answer.append(p)
                answer.append(i)
    if answer:
        return (p1[0], freq, sorted(answer))
    return None

def get_url_result(url_table, doc_id_list):
    return "".join(f'{i + 1}. {url_table[doc_id_list[i]]}\n' for i in range(5)).rstrip('\n')
        
if __name__ == '__main__':
    query = input('Enter search query: ')
    while query:
        search(query)
        query = input('Enter search query: ')