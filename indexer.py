import os
import sys
import json
import pickle
import gc
from bs4 import BeautifulSoup
from collections import defaultdict

def tokenize(str_to_tokenize : str) -> tuple[dict, dict]:
    """
    Reads in a string and returns a tuple of two dictionaries.
    1st dictionary holds tokens and its appearance frequency. (token : frequency)
    2nd dictionary holds tokens and a list of indexes/positions in the string where it is found.

    :param str_to_tokenize: String to be read.
    :return: Tuple of two dictionaries holding the frequency and the positions of tokens in the string.
    """
    # Keeps track of HOW MANY times a token appears in the string
    # (token : frequency)
    token_frequency = defaultdict(int)

    # Keeps track of WHERE the token appears in the string (indexes/position)
    # (token : [1st appearance, ...])
    token_position = defaultdict(list)
    token_sequence = ''

    # Position count increments by 1 after each token is found; associates indexes/positions to tokens
    position_count = 0

    for char in str_to_tokenize: 
        if char.isascii() and char.isalnum():  # Currently only gets alphanumeric words (no contractions)
            token_sequence += char.lower() 
        else:
            if len(token_sequence) > 1:  # Add token only if sequence longer than one letter
                token_frequency[token_sequence] += 1
                token_position[token_sequence].append(position_count)
            position_count += 1
            token_sequence = ''

    if len(token_sequence) > 1:
        token_frequency[token_sequence] += 1
        token_position[token_sequence].append(position_count)

    return token_frequency, token_position

def get_file_list(file_dir : str, extension : str) -> list[str]:
    '''
    Returns a list of files matching with the inputted extension from the provided directory.
    Extension of .p are pickle files (primarily used for partial indexing and merging)
    '''
    if extension == 'p':
        return [file_dir + f for f in os.listdir(file_dir) if f.endswith(extension)]
    
    dir_list = [file_dir + f + '/' for f in os.listdir(file_dir) if os.path.isdir(file_dir + f)]
    
    files_list = []
    for dir in dir_list:
        files_list += [dir + f for f in os.listdir(dir) if f.endswith(extension)]
    dir_list.clear()
    return files_list
  
def get_html_data(file_path: str) -> tuple[dict, dict, str]:
    '''
    Given a file path (expected to be in json format), parse the HTML content using BeautifulSoup
    and tokenize the content, keeping track of the appearance frequency and positions of each token.

    Returns:
    1. Dictionary holding tokens and its appearance frequency. (token : frequency)
    2. Dictionary holding tokens and list of indexes/positions where it is found. (token : [1st appearance, ...])
    3. URL that the content came from
    '''
    with open(file_path, 'r') as file:
        data = json.loads(file.read())
        url = data['url']
        soup = BeautifulSoup(data['content'], 'html.parser')
        tokens, positions = tokenize(soup.get_text())
        return tokens, positions, url

def dump_index(indexes, path) -> None:
    '''
    Dumps the indexes stored in a dictionary in memory onto a file with the inputted path.
    Indexes are sorted before dumped for quicker merging later.
    The dictionary is cleared and garbage collection is emptied to free up memory space after all
    indexes are dumped.
    '''
    with open(path, 'wb') as file:
        pickle.dump(dict(sorted(indexes.items())), file)  # Dumps partial index with dictionary {token : postings}
    indexes.clear()
    gc.collect()
    
def dump_url(urls):
    with open('url.p', 'wb') as file:
        pickle.dump(urls, file)
    urls.clear()
    gc.collect()
    
def merge_index() -> None:
    '''
    Collect all the partial index pickle files in the "index" directory to merge together.
    Merges 2 index files to create a merge file.
    Each following merge will combine the created merge file with the next index file.
    '''
    files_list = get_file_list('index/', 'p')
    index_table = {}
    divider = 200000
    # Load partial index as an iterator
    partial_index_list = [load_partial_index(f) for f in files_list]
    tokens_list = [next(t) for t in partial_index_list]
    postings_list = [next(p) for p in partial_index_list]
    
    while partial_index_list:
        matching = []
        min_token = min(tokens_list)  # Get the smallest token
        for i, t in enumerate(tokens_list):
            if t == min_token:
                matching.append(i)
        
        if matching:
            postings_merged = []
            for i in matching:
                postings_merged.extend(postings_list[i])
            postings_merged.sort()
            index_table.update({min_token : postings_merged})
            for i in sorted(matching, reverse=True):  # Check descending so higher index is deleted first
                iter_data = is_iter_done(partial_index_list[i])
                if iter_data == None:
                    del partial_index_list[i]
                    del tokens_list[i]
                    del postings_list[i]
                    print(f'partial index {i} done')
                else:
                    tokens_list[i] = iter_data[0]
                    postings_list[i] = iter_data[1]
        if len(index_table) % divider == 0:
            dump_merged_index(index_table)
    dump_merged_index(index_table)
                
def dump_merged_index(index_table):
    with open('index.p', 'ab') as file:
        for i, p in index_table.items():
            print(f'dumped {i}')
            pickle.dump((i, p), file)
    index_table.clear()
    gc.collect()

def is_iter_done(partial_index):
    try:
        token_iter = next(partial_index)
        postings_iter = next(partial_index)
        return (token_iter, postings_iter)
    except StopIteration:
        return None

def load_partial_index(file_path):
    print(f'loaded {file_path}')
    with open(file_path, 'rb') as file:
        index_table = pickle.load(file)
        for t, p in index_table.items():
            yield t
            yield p

def build_index(file_dir : str) -> None:
    '''
    Creates an index table of all terms found in crawled documents/files.
    Each term is associated with a list of Postings that tracks holds information of the term in a document.
    Indexes are occasionally dumped onto the disk to make space in memory to continue indexing. (Partial indexes)
    Merges all partial indexes in the end.
    '''
    # Create an "index" directory to hold all the files the indexes will be dumped and merged into
    try:
        os.mkdir("index")
    except (FileExistsError):
        pass
      
    # Determine when to periodically dump index
    files_list = get_file_list(file_dir, 'json')
    divider = round(len(files_list) / 10)
    
    # Uniquely ID the files to map in the index table
    id_num = 0
    
    # (token : list of Postings)
    # Postings = (unique DocID that it occurs in, frequency of token, list of positions in document)
    index_table = defaultdict(list)
    url_table = []  # Uses index as docID (starting from 0)
    file_num = 0
    
    # Get tokens, their positions, and what URL they came from 
    # to create a "Posting" for the inverted index of that term
    # Postings are a tuple of the unique DocID, positions
    for file_path in files_list:
        tokens_freq, positions, url = get_html_data(file_path)
        url_table.append(url)
        for tkn, freq in tokens_freq.items():
            index_table[tkn].append((id_num, freq, positions[tkn]))
        id_num += 1
        print(id_num)
        
        # tokens.clear()
        # positions.clear()
        # gc.collect()

        # Dump indexes into a file periodically (previously determined beforehand)
        if id_num % divider == 0:
            dump_index(index_table, f'index/partial{file_num}.p')
            file_num += 1
    
    # Clear the list from memory
    files_list.clear()
    # Dump the rest of the indexes
    dump_index(index_table, f'index/partial{file_num}.p')
    dump_url(url_table)

if __name__ == '__main__':
    file_dir = sys.argv[1].rstrip('/')  # Specify directory that contains json files
    build_index(file_dir + '/')
    merge_index()