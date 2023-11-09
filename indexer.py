import os
import json
from collections import defaultdict
from posting import Posting

def tokenize(str_to_tokenize):
    """
    Reads in a string and returns a list of tokens from string.

    :param str_to_tokenize: String to be read.
    :return: List of the tokens in that string.
    """
    tokens_list = []
    token_sequence = ''

    for char in str_to_tokenize: 
        if char.isascii() and char.isalnum():  # Currently only gets alphanumeric words (no contractions)
            token_sequence += char.lower() 
        else:
            if token_sequence:  # Accepts single word tokens (add if sequence is not empty)
                tokens_list.append(token_sequence)
            token_sequence = ''

    if token_sequence:
        tokens_list.append(token_sequence)

    return tokens_list

def build_index():
    index_table = defaultdict(list)
    url_table = defaultdict(str)  # Bookkeeping docID with corresponding URL
    id_num = 0  # docID to track
    
    for root, dirs, files in os.walk('ANALYST/'):
        for file_name in files:
            file_path = os.path.join(root, file_name)
            if file_name.endswith('.json'):
                with open(file_path, 'r') as file:
                    id_num += 1 # Increments the id_num for unique docIDs
                    
                    data = json.loads(file.read())
                    url = data['url']
                    
                    url_table[id_num] = url  # Keep record of docID and its URL

                    tokens_list = tokenize(data['content']) # Obtain the tokens/terms from the current doc
                    
                    # Add each token to dictionary plus the positions
                    # Iterate over a set of tokens because we don't append the same Posting if it appears
                    #   more than once in the same document
                    for token in set(tokens_list):
                        positions = [i for i in range(len(tokens_list)) if tokens_list[i] == token]
                        post = Posting(id_num, tokens_list.count(token), [], positions)
                                # Posting(docID, frequency, fields, positions)
                        index_table[token].append(post) # Append the Posting class specific to this term and document
                        #print(f'Added {token} <-- {post}')
                    print(f'finished indexing document {id_num}')
    disk_dump = json.dumps({key: [obj.__dict__ for obj in value] for key, value in index_table.items()})
    with open('indexes.json', 'w') as file:
        file.write(disk_dump)

if __name__ == '__main__':
    build_index()