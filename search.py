import pickle
import time
from collections import defaultdict
from porter2stemmer import Porter2Stemmer

common_words = {'a', 'i', 'o', 'u', 'of', 'to', 'in', 'it', 'is', 'be', 'as', 'at', 'so', 'we',
                    'he', 'by', 'or', 'on', 'do', 'if', 'me', 'my', 'up', 'an',' go', 'no', 'us', 'am'}

def tokenize(query_text: str) -> tuple[list, list]:
    '''
    Tokenize and stem the given query string. Tokens will be used to search for relevant documents that
    include the tokens. Keeps track of each individual token and also bi-gram tokens for more effective
    searching for documents.

    Returns a list of tokens and bi-gram tokens to use for searching in the inverse indexed documents.
    '''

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
    '''
    Opens all auxillary bookkeeping files to be used for searching documents relating 
    to user queries. Will then continuously ask the user to input a query to search with.

    url.p : List of URLs; indexes correspond to the URLs unique docIDs
    position.p : Dictionary {unique tokens (1-gram & 2-gram) : position in the index table file (index.p)}
    bold.p : List of sets holding positions of bolded text; indexes correspond to URLs unique docIDs
    header.p : List of sets holding positions of header text; indexes correspond to URLs unique docIDs
    title.p : List of sets holding positions of title text; indexes correspond to URLs unique docIDs
    '''
    with open('index/url.p', 'rb') as file:
        url_table = pickle.load(file)

    with open('index/position.p', 'rb') as file:
        position_table = pickle.load(file)
        
    with open('index/bold.p', 'rb') as file:
        bold_table = pickle.load(file)
        
    with open('index/header.p', 'rb') as file:
        header_table = pickle.load(file)
        
    with open('index/title.p', 'rb') as file:
        title_table = pickle.load(file)
        
    query = input('Enter search query: ')
    while query:
        start_time = time.time()
        search(query, url_table, position_table, bold_table, header_table, title_table)
        print(f'Response Time: {time.time() - start_time:.10f}')
        query = input('Enter search query: ')

def search(raw_queries, url_table, position_table, bold, header, title) -> None:
    '''
    Using the user query and bookkeeping data structures, tokenize the query and
    search for relevant documents and display the top relevant-scoring documents. 
    Relevance scores are summation of tf-idf of documents based on all tokens in 
    the query and also modified by if any of the query words appear in 
    the title, headers, or bolded text.

    url_table : List of URLs; indexes correspond to the URLs unique docIDs
    position_table : Dictionary {unique tokens (1-gram & 2-gram) : position in the index table file (index.p)}
    bold : List of sets holding positions of bolded text; indexes correspond to URLs unique docIDs
    header : List of sets holding positions of header text; indexes correspond to URLs unique docIDs
    title : List of sets holding positions of title text; indexes correspond to URLs unique docIDs
    '''
    start_time = time.time()
    # Get the single and bi-gram tokenization of the query
    uni_gram_tokens, bi_gram_tokens = tokenize(raw_queries)
    print(f'Tokenizing Time: {time.time() - start_time:.10f}')

    # Dictionary categorizing 1-gram ("uni") and 2-gram ("bi") to another dictionary
    # The inner dictionary associates the tokens from the query to a list of Postings for each token
    # Postings data is (docID, tf-idf, list of positions)
    found = {'bi': {}, 'uni': {}}

    # Lists holding positions of where tokens are stored in the index file (index.p) to seek to
    uni_gram_position = []
    bi_gram_position = []

    start_time = time.time()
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
    print(f'Positioning Time: {time.time() - start_time:.10f}')
    
    start_time = time.time()
    # For each query token, seek to the its position in the indexed file to get its Postings data
    # Updates/extends the list of Postings if the token is already in the "found" dictionary
    with open('index/index.p', 'rb') as file:
        for i in bi_gram_position:
            file.seek(i)
            data = pickle.load(file)
            found['bi'].update({data['token']: data['posting']})
        for i in uni_gram_position:
            file.seek(i)
            data = pickle.load(file)
            found['uni'].update({data['token']: data['posting']})
    print(f'Loading Data Time: {time.time() - start_time:.10f}')
    
    start_time = time.time()
    # Calculate the scores for each document and how relevant it is to the query.
    # First modifies the current tf-idf of a document depending on if any of the query words appear in
    # important HTML tags (title, header, bold) for the document.
    # Title : modified by x1.5
    # Header : modified by x1.25
    # Bold : modified by x1.1

    # Dictionary which accumulates a score for the docID based on tf-idf of query tokens found in the document
    scores = defaultdict(dict)

    # Starts with bi-grams because more effective and usually smaller size
    for q in bi_gram_tokens:
        for p in found['bi'][q]:  # For each posting list in query
            d = p[0]  # docID
            tfidf = p[1]  # tfidf
            pos = p[2]  # pos
            
            # Find intersection of position sets to find if any query tokens were in important tags
            pos_set = set(pos)
            is_title = pos_set.intersection(set(title[d]))
            is_header = pos_set.intersection(set(header[d]))
            is_bold = pos_set.intersection(set(bold[d]))

            # Modify the tf-idf to be more "important"/higher score
            if is_title:
                tfidf *= 1.5
            elif is_header:
                tfidf *= 1.25
            elif is_bold:
                tfidf *= 1.1
            
            # Accumulate the score of the documents based on the tf-idf of the query term    
            if d in scores:
                scores[d]['score'] += tfidf
                scores[d]['pos'].append(pos)
            else:
                scores[d] = {'score': tfidf, 'pos': [pos], 'proximity': 2}
    print('Checking strong content', time.time() - start_time)
    start_time = time.time()
    
    for d in scores:
        sequence_len = find_bi_sequences(scores[d]['pos'], scores[d]['proximity'])
        scores[d]['proximity'] = sequence_len   
    print('Check sequence', time.time() - start_time)  
    
    # If not enough documents found from just checking bi-grams, check 1-gram for some documents now
    # using the same process
    if len(scores) <= 10:
        for q in uni_gram_tokens:
            for p in found['uni'][q]:  # For each posting list in query
                d = p[0]  # docID
                tfidf = p[1]  # tfidf
                pos = p[2]  # pos
                
                pos_set = set(pos)
                is_title = pos_set.intersection(set(title[d]))
                is_header = pos_set.intersection(set(header[d]))
                is_bold = pos_set.intersection(set(bold[d]))
    
                if is_title:
                    tfidf *= 1.5
                elif is_header:
                    tfidf *= 1.25
                elif is_bold:
                    tfidf *= 1.1
                
                if d in scores:
                    scores[d]['score'] += tfidf
                    scores[d]['pos'].append(pos)
                else:
                    scores[d] = {'score': tfidf, 'pos': [pos], 'proximity': 0}
    
    # Sort the scores in descending order by proximity and score
    scores = sorted(scores.items(), key=lambda i : (-i[1]['proximity'], -i[1]['score']))
    print(get_url_result(url_table, scores))

def find_bi_sequences(positions, prev):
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
    return len(max(sequences, key=lambda i : len(i))) if sequences else prev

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
        