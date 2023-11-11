import os
import json
from collections import defaultdict
from posting import Posting
from bs4 import BeautifulSoup
import gc
from nltk.stem import PorterStemmer

def tokenize(str_to_tokenize : str):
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
            if len(token_sequence) > 1:  # Accepts single word tokens (add if sequence is not empty)
                tokens_list.append(PorterStemmer().stem(token_sequence))
            token_sequence = ''

    if len(token_sequence) > 1:
        tokens_list.append(PorterStemmer().stem(token_sequence))

    return tokens_list

def dump_index_to_disk(index_table: dict[str, list[Posting]], file_name):
    '''
    Dump information in the index table holding terms associated to a list of Postings for that term
    by writing into a file.
    '''
    sorted_table = sorted(index_table.items())
    with open(file_name, 'w', newline='') as file:
        for entry in sorted_table:
            file.write(f'{repr({entry[0]: entry[1]})}\n')
    # read_indexes()

def dump_url_to_disk(url_table: dict[int, str]):
    '''
    Dump information in the url table holding unique documentID integers associated to URLs/documents.
    '''
    with open('urls.txt', 'w', newline='') as file:
        for key, value in url_table.items():
            file.write(f'{repr({key: value})}\n')
    # read_indexes()

def read_indexes():
    with open('indexes.txt', 'r') as file:        
        for line in file.readlines():
            for token, postings in eval(line).items():  # eval(line) returns a dictionary of current token and its postings
                post_list = eval(repr(postings))  # Gets actual postings list
                print(token, [eval(repr(post)) for post in post_list])  # Prints actual Posting object

def merge_files(file1, file2, file3):
    with open(file1, 'r') as f1, open(file2, 'r') as f2, open(file3, 'w') as file:
        posting1 = f1.readline()
        posting2 = f2.readline()
        
        while posting1 and posting2:  # keeps going until one is empty
            key1 = list(eval(posting1).keys())[0]
            key2 = list(eval(posting2).keys())[0]
            value1 = list(eval(posting1).values())[0]
            value2 = list(eval(posting2).values())[0]

            if key1 == key2:
                posting1 = f1.readline()
                posting2 = f2.readline()
                joined_post = sorted(value1 + value2)
                file.write(f'{repr({key1: joined_post})}\n')
            elif key1 < key2:
                posting1 = f1.readline()
                file.write(f'{repr({key1: value1})}\n')
            else:
                posting2 = f2.readline()
                file.write(f'{repr({key2: value2})}\n')

def build_index() -> tuple[dict[str, list[Posting]], dict[int, str]]:
    '''
    Creates an index table of all terms found in crawled documents/files.
    Each term is associated with a list of Postings that tracks holds information of the term in a document.

    :return: A tuple holding the dictionary of terms associated with Postings tracking information of 
    the term in documents and another dictionary with unique documentID integers linked to document names.
    '''
    index_table = defaultdict(list)
    url_table = defaultdict(str)  # Bookkeeping docID with corresponding URL
    id_num = 0  # docID to track
    file_num = 0
    
    for root, _, files in os.walk('DEV/'):
        for file_name in files:
            file_path = os.path.join(root, file_name)
            if file_name.endswith('.json'):
                # try:
                with open(file_path, 'r') as file:
                    data = json.loads(file.read())
                    soup = BeautifulSoup(data['content'], 'html.parser')
                    id_num += 1 # Increments the id_num for unique docIDs
                    url = data['url']
                    
                    url_table[id_num] = url  # Keep record of docID and its URL

                    tokens_list = tokenize(soup.get_text()) # Obtain the tokens/terms from the current doc
                    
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
                    if id_num % 18000 == 0:
                        dump_index_to_disk(index_table, f'index/index{file_num}.txt')
                        index_table = None
                        gc.collect()
                        index_table = defaultdict(list)
                        file_num += 1
    
    return (index_table, url_table)

if __name__ == '__main__':
    index_table, url_table = build_index()
    dump_index_to_disk(index_table, 'index/indexf.txt')
    dump_url_to_disk(url_table)
    
    file_path1 = None
    file_path2 = None
    file_num = 0
    
    for root, _, files in os.walk('index/'):
        for file_name in files:
            file_path2 = os.path.join(root, file_name)
            if not file_path2.endswith('txt'):
                continue
            if file_path2 == f'index/merge{file_num - 1}.txt':
                continue
            if file_path1 == None:
                file_path1 = file_path2
                continue
            print(file_path1, file_path2, f'index/merge{file_num}.txt')
            merge_files(file_path1, file_path2, f'index/merge{file_num}.txt')
            file_path1 = f'index/merge{file_num}.txt'
            file_num += 1