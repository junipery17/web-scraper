import pickle
import time
from collections import defaultdict
from porter2stemmer import Porter2Stemmer

common_words = {'a', 'i', 'o', 'u', 'of', 'to', 'in', 'it', 'is', 'be', 'as', 'at', 'so', 'we',
                    'he', 'by', 'or', 'on', 'do', 'if', 'me', 'my', 'up', 'an',' go', 'no', 'us', 'am'}

def tokenize(query_text):
    bi_gram = []
    token = ''
    uni_gram_tokens = []
    bi_gram_tokens = []
    stemmer = Porter2Stemmer()
    for char in query_text + ' ':  # Add extra whitespace to get last token
        if char.isascii() and (char.isalnum() or char in {'.', ',', "'"}):
            if char not in {'.', ',', "'"}:
                token += char.lower()
        elif token:  # Tokens separated by non-ascii and non alphanumeric chars
            stemmed = stemmer.stem(token)
            if len(token) > 2 or token in common_words:
                uni_gram_tokens.append(stemmed)
            bi_gram.append(stemmed)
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
    
    # print(uni_gram_tokens)
    # print(bi_gram_tokens)
    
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
    with open('index/bold.p', 'rb') as bolded:
        with open('index/header.p', 'rb') as headers:
            with open('index/title.p', 'rb') as titles:
                bolded_data = pickle.load(bolded)
                header_data = pickle.load(headers)
                title_data = pickle.load(titles)
                for q in bi_gram_tokens:
                    for p in found['bi'][q]:  # For each posting list in query
                        d = p[0]  # docID
                        tfidf = p[1]  # tfidf
                        pos = p[2]  # pos
                        pos_set = set(pos)
                        overlapped = pos_set.intersection(bolded_data[d - 1]).update(pos_set.intersection(header_data[d - 1])) #NEED TO TEST IF WORKS
                        overlapped2 = pos_set.intersection(title_data[d - 1])
                        if overlapped:
                           tfidf *= 1.25
                        elif overlapped2:
                           tfidf *= 1.5
                        if d in scores:
                            scores[d]['score'] += tfidf
                            scores[d]['pos'].append(pos)
                        else:
                            scores[d] = {'score': tfidf, 'pos': [pos], 'proximity': 1}
    
    if len(scores) < 11:
        for q in uni_gram_tokens:
            for p in found['uni'][q]:  # For each posting list in query
                d = p[0]  # docID
                tfidf = p[1]  # tfidf
                pos = p[2]  # pos
                pos_set = set(pos)
                overlapped = pos_set.intersection(bolded_data[d - 1]).update(pos_set.intersection(header_data[d - 1])) #NEED TO TEST IF WORKS
                overlapped2 = pos_set.intersection(title_data[d - 1])
                if overlapped:
                    tfidf *= 1.25
                elif overlapped2:
                    tfidf *= 1.5
                if d in scores:
                    scores[d]['score'] += tfidf
                    scores[d]['pos'].append(pos)
                else:
                    scores[d] = {'score': tfidf, 'pos': [pos], 'proximity': 1}
    
    for d in scores:
        scores[d]['proximity'] = find_bi_sequences(scores[d]['pos'])
        
    
    scores = sorted(scores.items(), key=lambda i : (-i[1]['proximity'], -i[1]['score']))
    # print(''.join(f'{i[0], i[1]}\n' for i in scores))
    print(get_url_result(url_table, scores))

def find_bi_sequences(positions):
    sequences = []
    
    if len(positions) > 1:
        while len(positions) > 1:
            pos = positions.pop(0)
            for a in range(0, len(pos), 2):
                value = pos[a + 1]  # value position 2
                if value in positions[0] and value + 1 in positions[0]:
                    seq = [value - 1, value, value + 1]
                    for i in range(len(sequences)):
                        if sequences[i][-1] == value:
                            sequences[i].append(value + 1)
                            break
                    else:
                        sequences.append(seq)
                else:
                    sequences.append([value - 1, value])
        return len(max(sequences, key=lambda i : len(i)))
    return 1
    
def find_uni_sequences(positions):
    sequences = []
    
    if len(positions) > 1:
        while len(positions) > 1:
            pos = positions.pop(0)
            for a in range(0, len(pos)):
                i = pos[a]  # get first pos
                if a + 1 < len(pos) - 1 and i + 1 == pos[a + 1]:
                    i = pos[a + 1]
                if type(i) is int:
                    i = [i]
                if i[-1] + 1 in positions[0]:
                    if i in sequences:
                        sequences.remove(i)
                    else:
                        seq = i + [i[-1] + 1]
                        sequences.append(seq)
                else:
                    sequences.append(i)
        # print(sequences)
        return sequences
    return 1

def get_url_result(url_table, scores):
    # doc_id_list contains 
    text = ''
    for a, i in enumerate(scores):
        if a > 9:
            break
        text += f'{a + 1}. {url_table[i[0]]} --> {i[0]} with proximity: {i[1]["proximity"]}\n'  # Gets the doc id
    return text if text else 'No Result Found!'
        
if __name__ == '__main__':
    start()
        