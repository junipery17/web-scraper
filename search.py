import pickle
import time

def search(query):
    queries = query.lower().split()
    found = []
    url_table = []
    position_table = {}
    query_position = []
    
    with open('url.p', 'rb') as file:
        url_table = pickle.load(file)

    with open('position.p', 'rb') as file:
        position_table = pickle.load(file)
    
    for i in queries:
        query_position.append(position_table[i])
    
    with open('index.txt', 'r') as file:
        for i in query_position:
            file.seek(i)
            found.append(eval(file.readline()))
    search_result = []
    if len(found) >= len(queries):
        prev = None
        current = None
        while found:  # For each query entry
            current = found.pop(0)['posting']
            if prev == None:
                prev = current
                continue
            prev = intersect(prev, current)  # Find intersection of postings  
        search_result = prev
    else:
        search_result = found[0]['posting']  # Gets first element (only one) and get its posting
    # Sort by frequency then docID
    print(get_url_result(url_table, [i for i in sorted(search_result, key=lambda i : (-i[1], i[0]))]))
    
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
    answer = set()
    freq = 0
    pos1 = p1[2]
    pos2 = p2[2]
    for p in pos1:
        for i in pos2:
            if abs(p - i) == 1:
                freq += 1
                answer.add(p)
                answer.add(i)
    if answer:
        return (p1[0], freq, sorted(answer))
    return None

def get_url_result(url_table, doc_id_list):
    text = ''
    i = 10
    if len(doc_id_list) < 10:
        i = len(doc_id_list)
    for d in range(i):
        text += f'{d + 1}. {url_table[doc_id_list[d][0]]}\n'
    return text.rstrip('\n')
        
if __name__ == '__main__':
    query = input('Enter search query: ')
    while query:
        start_time = time.time()
        search(query)
        print(time.time() - start_time)
        query = input('Enter search query: ')
        