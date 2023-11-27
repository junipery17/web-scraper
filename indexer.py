import os
import sys
import json
import pickle
import gc
from bs4 import BeautifulSoup
from collections import defaultdict

def tokenize(soup) -> tuple[dict, dict]:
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
    
    text = soup.get_text(separator=' ', strip=True).split()
    tokens = [s.lower() for s in text]
    for i, t in enumerate(tokens):
        if t.isascii():
            token = t
            if t.count('.') > 1 and t.count('.') <= 6:
                if '..' in token:
                    continue  # Skip since we don't want it as token
                token = t.replace('.', '')
            if token.isalnum() and len(token) <= 28:
                token_frequency[token] += 1
                token_position[token].append(i)

    return token_frequency, token_position

def get_position_data(soup):
    title_position = []
    bold_position = []
    header_position = []
    
    position = 0
    html = soup.prettify().split('\n')
    for index, line in enumerate(html):
        line = line.strip()
        if not (line.startswith('<') and line.endswith('>')) and line:
            pre = ''.join(i for i in html[index - 1] if i.isalnum())
            post = ''.join(i for i in html[index + 1] if i.isalnum())
            terms = line.split()
            if pre == 'title':
                position = 0
                for i in terms:
                    title_position.append(position)
                    position += 1
            elif pre == 'strong' or post == 'strong':
                for i in terms:
                    bold_position.append(position)
                    position += 1
            elif pre in ['h1', 'h2', 'h3', 'h4', 'h5', 'h6'] or post in ['h1', 'h2', 'h3', 'h4', 'h5', 'h6']:
                for i in terms:
                    header_position.append((position, i))
                    position += 1
            else:
                for i in terms:
                    position += 1
    return title_position, bold_position, header_position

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
        return soup, url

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
    
def dump_bookkeeping_data(urls, titles, bolds, headers):
    with open('url.p', 'wb') as file:
        pickle.dump(urls, file)
    with open('title.p', 'wb') as file:
        pickle.dump(titles, file)
    with open('bold.p', 'wb') as file:
        pickle.dump(bolds, file)
    with open('header.p', 'wb') as file:
        pickle.dump(headers, file)
    urls.clear()
    titles.clear()
    bolds.clear()
    headers.clear()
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
    position_table = {}
    position = 0
    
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
            position = dump_merged_index(index_table, position_table, position)
    dump_merged_index(index_table, position_table, position)
    dump_index_data(position_table)
                
def dump_merged_index(index_table, position_table, position):
    with open('index.txt', 'a') as file:
        for i, p in index_table.items():
            print(f'dumped {i}')
            line = repr({'token' : i, 'posting': p}) + '\n'
            file.write(line)
            position_table[i] = position  # Stores position with its token
            position += len(line.encode('utf-8'))  # Update position
    index_table.clear()
    gc.collect()
    return position
    
def dump_index_data(position_table):
    with open('position.p', 'wb') as file:
        pickle.dump(position_table, file)
    position_table.clear()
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
    divider = round(len(files_list) / 20)
    
    # Uniquely ID the files to map in the index table
    id_num = 0
    
    # (token : list of Postings)
    # Postings = (unique DocID that it occurs in, frequency of token, list of positions in document)
    index_table = defaultdict(list)
    
    # Bookkeeping tables
    url_table = []  # Uses index as docID (starting from 0)
    title_table = [] 
    header_table = []
    bold_table = []    
    file_num = 0
    
    # Get tokens, their positions, and what URL they came from 
    # to create a "Posting" for the inverted index of that term
    # Postings are a tuple of the unique DocID, positions
    # @ current doc id
    for file_path in files_list:
        soup, url = get_html_data(file_path)
        
        token_frequency, token_position = tokenize(soup)
        title_position, bold_position, header_position = get_position_data(soup)
        
        url_table.append(url)
        title_table.append(title_position)
        bold_table.append(bold_position)
        header_table.append(header_position)
        
        for tkn, freq in token_frequency.items():
            index_table[tkn].append((id_num, freq, token_position[tkn]))
        id_num += 1
        print(id_num)

        # Dump indexes into a file periodically (previously determined beforehand)
        if id_num % divider == 0:
            dump_index(index_table, f'index/partial{file_num}.p')
            file_num += 1
    
    # Clear the list from memory
    files_list.clear()
    # Dump the rest of the indexes
    dump_index(index_table, f'index/partial{file_num}.p')
    dump_bookkeeping_data(url_table, title_table, bold_table, header_table)

if __name__ == '__main__':
    # file_dir = sys.argv[1].rstrip('/')  # Specify directory that contains json files
    # build_index(file_dir + '/')
    merge_index()