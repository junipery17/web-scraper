import pickle
import time
import math
from collections import defaultdict

with open('url.p', 'rb') as file:
    url_table = pickle.load(file)

with open('position.p', 'rb') as file:
    position_table = pickle.load(file)

def search(query):
    queries = query.lower().split()
    found = {}
    query_position = []

    for i in queries:
        query_position.append(position_table[i])
    
    with open('index.p', 'rb') as file:
        for i in query_position:
            file.seek(i)
            data = pickle.load(file)
            found.update({data['token']: data['posting']})
    
    scores = defaultdict(dict)
    for q in queries:
        for p in found[q]:  # For each posting list in query
            d = p[0]  # docID
            p = p[1]  # tfidf
            if d in scores:
                scores[d]['score'] += p
                scores[d]['rank'] += 1
            else:
                scores[d].update({'score': p})
                scores[d].update({'rank': 1})
    
    scores = sorted(scores.items(), key=lambda i : (-i[1]['rank'], -i[1]['score']))
    print(''.join(f'{i[0], i[1]}\n' for i in scores))
    print(get_url_result(url_table, scores))

def get_url_result(url_table, scores):
    # doc_id_list contains 
    text = ''
    for a, i in enumerate(scores):
        if a > 9:
            break
        text += f'{a + 1}. {url_table[i[0]]} --> {i[0]}\n'  # Gets the doc id
    return text
        
if __name__ == '__main__':
    query = input('Enter search query: ')
    while query:
        start_time = time.time()
        search(query)
        print(f'Response Time: {time.time() - start_time:.10f}')
        query = input('Enter search query: ')
        