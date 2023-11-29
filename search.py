import pickle
import time
from collections import defaultdict

def tokenize(query_text):
    bi_gram = []
    token = ''
    uni_gram_tokens = []
    bi_gram_tokens = []
    for char in query_text + ' ':  # Add extra whitespace to get last token
        if char.isascii() and (char.isalnum() or char in {'.', ',', "'"}):
            if char not in {'.', ',', "'"}:
                token += char.lower()
        elif token:  # Tokens separated by non-ascii and non alphanumeric chars
            if len(token) > 2:
                uni_gram_tokens.append(token)
            bi_gram.append(token)
            token = ''
        if len(bi_gram) == 2:
            bi_gram_tokens.append(f'{bi_gram[0]} {bi_gram[1]}')
            bi_gram.pop(0)
    return uni_gram_tokens, bi_gram_tokens

def start():
    with open('index/url.p', 'rb') as file:
        url_table = pickle.load(file)

    with open('index/position.p', 'rb') as file:
        position_table = pickle.load(file)
        
    query = input('Enter search query: ')
    while query:
        start_time = time.time()
        search(query, url_table, position_table)
        print(f'Response Time: {time.time() - start_time:.10f}')
        query = input('Enter search query: ')

def search(raw_queries, url_table, position_table):
    # start_time = time.time()
    uni_gram_tokens, bi_gram_tokens = tokenize(raw_queries)
    # print(f'Tokenizing Time: {time.time() - start_time:.10f}')

    found = {'bi': {}, 'uni': {}}
    uni_gram_position = []
    bi_gram_position = []
    
    print(uni_gram_tokens)
    print(bi_gram_tokens)
    
    for t in uni_gram_tokens[:]:
        if t in position_table:
            uni_gram_position.append(position_table[t])
        else:
            uni_gram_tokens.remove(t)
            
    for t in bi_gram_tokens[:]:
        if t in position_table:
            bi_gram_position.append(position_table[t])
        else:
            bi_gram_tokens.remove(t) 
    
    with open('index/index.p', 'rb') as file:
        for i in uni_gram_position:
            file.seek(i)
            data = pickle.load(file)
            found['uni'].update({data['token']: data['posting']})
        for i in bi_gram_position:
            file.seek(i)
            data = pickle.load(file)
            found['bi'].update({data['token']: data['posting']})
    
    scores = defaultdict(dict)
    for q in bi_gram_tokens:
        for p in found['bi'][q]:  # For each posting list in query
            d = p[0]  # docID
            p = p[1]  # tfidf
            if d in scores:
                scores[d]['score'] += p
                # scores[d]['count'] += 1
            else:
                scores[d] = {'score': p}
                # scores[d].update({'length': 2})
                # scores[d].update({'count': 1})
    
    if len(scores) < 10:
        for q in uni_gram_tokens:
            for p in found['uni'][q]:
                d = p[0]
                p = p[1]
                if d in scores:
                    scores[d]['score'] += p
                    # scores[d]['count'] += 1
                else:
                    scores[d] = {'score': p}
                    # scores[d].update({'length': 1})
                    # scores[d].update({'count': 1})
    
    scores = sorted(scores.items(), key=lambda i : -i[1]['score'])
    # print(''.join(f'{i[0], i[1]}\n' for i in scores))
    print(get_url_result(url_table, scores))

def get_url_result(url_table, scores):
    # doc_id_list contains 
    text = ''
    for a, i in enumerate(scores):
        if a > 9:
            break
        text += f'{a + 1}. {url_table[i[0]]} --> {i[0]} with score: {i[1]["score"]}\n'  # Gets the doc id
    return text if text else 'No Result Found!'
        
if __name__ == '__main__':
    start()
        