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
            if len(token_sequence) > 1:  # Accepts single word tokens (add if sequence is not empty)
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
    Each index is dumped one-by-one using pickling.
    The dictionary is cleared and garbage collection is emptied to free up memory space after all
    indexes are dumped.
    '''
    with open(path, 'wb') as file:
        for i in sorted(indexes.items()):
            print(f'dumping {i[0]}')
            pickle.dump({'token': i[0], 'postings': i[1]}, file)
    indexes.clear()
    gc.collect()
    
def merge_index() -> None:
    '''
    Collect all the partial index pickle files in the "index" directory to merge together.
    Merges 2 index files to create a merge file.
    Each following merge will combine the created merge file with the next index file.
    '''
    files_list = get_file_list('index/', 'p')
    file_num = 0
    file_path_prev = None
    
    for file_path in files_list:
        print(file_path_prev, file_path, f'index/merge{file_num}.p')
        if file_path_prev == None:
            file_path_prev = file_path
            continue
        merge_files(file_path_prev, file_path, f'index/merge{file_num}.p')
        file_path_prev = f'index/merge{file_num}.p'
        file_num += 1
    
def merge_files(input_file1 : str, input_file2 : str, output_file : str) -> None:
    '''
    Binary merging of two pickle? files to combine partial indexes.
    Tokens (expected to be in sorted order) of both files are unpickled/loaded one-by-one.
    One token from both files are compared to each other to decide which gets dumped first in the merge
    to maintain sorted order.
    '''
    with open(input_file1, 'rb') as f1, open(input_file2, 'rb') as f2, open(output_file, 'wb') as f3:
        try:
            # Unpickle/load both input files holding PARTIAL INDEXES
            # pickle.load() loads index one-by-one (was pickled one-by-one)
            p_indexes1 = pickle.load(f1)
            p_indexes2 = pickle.load(f2)
            
            while p_indexes1 and p_indexes2:
            # keeps going until one index file is empty
            # they are sorted beforehand; can dump the rest of the other file is a file is empty

                # Extract the tokens to compare and their associated postings
                token1 = p_indexes1['token']
                post1 = p_indexes1['postings']

                token2 = p_indexes2['token']
                post2 = p_indexes2['postings']
                
                if token1 == token2:
                    p_indexes1 = pickle.load(f1)
                    p_indexes2 = pickle.load(f2)
                    joined_post = sorted(post1 + post2)
                    pickle.dump({'token': token1, 'postings': joined_post}, f3)
                    joined_post.clear()
                    print(f'merged {token1}')
                elif token1 < token2:
                    p_indexes1 = pickle.load(f1)
                    pickle.dump({'token': token1, 'postings': post1}, f3)
                    print(f'dumped {token1}')
                else:
                    p_indexes2 = pickle.load(f2)
                    pickle.dump({'token': token2, 'postings': post2}, f3)
                    print(f'dumped {token2}')
        except EOFError:
            print('merging file complete')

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
    file_num = 0
    
    # Get tokens, their positions, and what URL they came from 
    # to create a "Posting" for the inverted index of that term
    # Postings are a tuple of the unique DocID, positions
    for file_path in files_list:
        tokens_freq, positions, url = get_html_data(file_path)
        id_num += 1
        for tkn, freq in tokens_freq.items():
            index_table[tkn].append((id_num, freq, positions[tkn]))
        print(id_num)
        
        # tokens.clear()
        # positions.clear()
        # gc.collect()

        # Dump indexes into a file periodically (previously determined beforehand)
        if id_num % divider == 0:
            dump_index(index_table, f'index/index{file_num}.p')
            file_num += 1
    
    # Clear the list from memory?
    files_list.clear()
    # Dump the rest of the indexes
    dump_index(index_table, f'index/index{file_num}.p')

if __name__ == '__main__':
    file_dir = sys.argv[1]
    build_index(file_dir + '/')
    merge_index()