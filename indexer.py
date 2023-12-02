import os
import sys
import json
import pickle
import gc
import math
import time
from bs4 import BeautifulSoup
from collections import defaultdict
from porter2stemmer import Porter2Stemmer

def tokenize(soup):
    """
    Reads in a BeautifulSoup object that stores HTML content.
    Process and tokenize the content. 
    Two dictionaries to keep track of token frequency and token position in the document
    3 extra sets to hold positions of terms that appear in the title, in the headers h1-h1, and are bolded
    string and returns a tuple of two dictionaries.
    
    Returns a dictionary associating keys to the two dictionaries and 3 sets.
    """
    # Keeps track of HOW MANY times a token appears in the string
    # (token : frequency)
    token_frequency = defaultdict(int)

    # Keeps track of WHERE the token appears in the string (indexes/position)
    # (token : {1st appearance, ...})
    token_position = defaultdict(list)
    
    # Keeps track of important tag positions
    title_position = set() 
    bold_position = set()  # Holds the <strong> element representing the bold font
    header_position = set()
    
    bi_gram = [] # Creates and keeps track of the bi-grams of terms to index
    token = ''
    position = 0 # Position index counter
    prev = 0
    # Set of common 1-2 letter words that may get skipped over (Checked to make sure they don't get skipped)
    common_words = {'a', 'i', 'o', 'u', 'of', 'to', 'in', 'it', 'is', 'be', 'as', 'at', 'so', 'we',
                    'he', 'by', 'or', 'on', 'do', 'if', 'me', 'my', 'up', 'an',' go', 'no', 'us', 'am'}
    stemmer = Porter2Stemmer() # Stemming to have similar words match with each other by reducing suffixes

    # Remove style and script tags because they clutter text
    for tags in soup(['style', 'script']):
        tags.decompose()
    
    html = soup.prettify().split('\n')
    
    for index, line in enumerate(html):
        line = line.strip()
        
        # If current line is not a tag, retrieve token data
        if line and not (line.startswith('<') and line.endswith('>')):
            
            line += ' '  # Add extra trailing whitespace so final token gets added
            # Gets opening tag by checking the index before the current line
            pre = ''.join(i for i in html[index - 1] if i.isalnum())
            # Gets closing tag by checking the index after the current line
            post = ''.join(i for i in html[index + 1] if i.isalnum())
            
            # Obtaining the token by checking if the characters are ascii and alphanumeric
            for char in line:
                if char.isascii() and (char.isalnum() or char in {'.', ',', "'"}):
                    if char not in {'.', ',', "'"}:
                        token += char.lower()
                elif token:  # Tokens separated by non-ascii and non alphanumeric chars
                    # Don't include token if longer than 16 characters or 
                    # less than 2 characters (except common words and digits)
                    if ((token in common_words) or len(token) > 2 or token.isdigit()) and len(token) < 17:
                        # PART 1: This part updates the token text, token frequency, token position
                        stemmed = stemmer.stem(token) # Stemming to reduce suffixes and match words with similar stems
                        # Track the stemmed token
                        token_frequency[stemmed] += 1 
                        token_position[stemmed].append(position)
                        
                        # PART 2: This part updates title, header, bold positions
                        if pre == 'title': # title can't have other tags in it (appears in pre, also in post)
                            title_position.add(position)
                        elif 'strong' in pre or 'strong' in post:
                            bold_position.add(position)
                        elif any(t in pre or t in post for t in {'h1', 'h2', 'h3'}):
                            header_position.add(position)
                        
                        # PART 3: Update bi-gram-token
                        bi_gram.append(stemmed)
                    # Processing the bi-gram list    
                    if len(bi_gram) == 2:
                        if abs(prev - position) == 1:  # Add bi-gram token only if position is next to each other
                            bi_gram_token = f'{bi_gram[0]} {bi_gram[1]}'
                            token_frequency[bi_gram_token] += 1
                            token_position[bi_gram_token].extend([prev, position])
                            bi_gram.pop(0) # Pop the first gram so another token can be added in to consider for bi-gram later
                            
                    prev = position  # Keep track of current token position (used to check bi-gram positions)
                    position += 1 # Increment position
                    token = '' # Reset token builder
    return {'tk_freq': token_frequency, 'tk_pos': token_position, 'ti_pos': title_position, 'bo_pos': bold_position, 'he_pos': header_position}

def get_file_list(file_dir : str, extension : str) -> list[str]:
    """
    Reads in a file or directory path and its specified extension then returns a list of all valid file path.

    :param file_dir: String containing root folder path.
    :param extension: String containing file extension.
    :return: List containing all valid file path in the root directory.
    """
    
    # THIS PART IS HARD CODED, .p EXTENSION INDICATE PICKLE FILES
    if extension == 'p':
        return [f for f in os.listdir(file_dir) if f.endswith(extension)]
    
    # Reads in all files within double directories such as DEV/
    dir_list = [file_dir + f + '/' for f in os.listdir(file_dir) if os.path.isdir(file_dir + f)]
    
    files_list = []
    for dir in dir_list:
        files_list += [dir + f for f in os.listdir(dir) if f.endswith(extension)]
    dir_list.clear()
    return files_list
  
def get_html_data(file_path: str) -> tuple[dict, dict, str]:
    """
    Given a path to a json file, parse its HTML content and return a BeautifulSoup object and its url.

    :param file_path: String that represents a single file path that leads to one json file.
    :return: Tuple containing BeautifulSoup parsed object and url String.
    """
    with open(file_path, 'r') as file:
        data = json.loads(file.read())
        url = data['url'].split('#')[0]  # Retrieve url key (defragmented)
        soup = BeautifulSoup(data['content'], 'html.parser')
        return soup, url

def dump_index(indexes, path) -> None:
    """
    Reads in a file path and dumps the partial indexes using pickle.

    :param indexes: Dictionary containing partial indexes.
    :param path: String containing file path to write to.
    """
    with open(path, 'wb') as file:
        pickle.dump(dict(sorted(indexes.items())), file)  # Dumps the sorted (alphabetically) partial index in the format {token : postings}
    # Free up memory once partial indexes is dumped to disk
    indexes.clear()
    gc.collect()
    
def dump_bookkeeping_data(urls, titles, bolds, headers):
    """
    Reads in many bookkeeping data structures and dump them to disk. They are lists and each index
    corresponds to a unique docID and holds data regarding that document.

    :param urls: List containing url corresponding to docIDs.
    :param titles: List containing title position corresponding to docIDs.
    :param bolds: List containing bold position corresponding to docIDs.
    :param headers: List containing header position corresponding to docIDs.
    """
    with open('index/url.p', 'wb') as file:
        pickle.dump(urls, file)
    with open('index/title.p', 'wb') as file:
        pickle.dump(titles, file)
    with open('index/bold.p', 'wb') as file:
        pickle.dump(bolds, file)
    with open('index/header.p', 'wb') as file:
        pickle.dump(headers, file)
    # Free up memory once all additional data structures are dumped to disk
    urls.clear()
    titles.clear()
    bolds.clear()
    headers.clear()
    gc.collect()
    
def merge_index(total_document_count) -> None:
    """
    Creates a single file containing all indexes from all partial indexes in the index folder.
    """
    files_list = get_file_list('.', 'p')  # Retrieve all partial index pickle files
    index_table = {}  # We use this table to build the partial, sorted index table
    divider = 400000  # This is the token count limit: once it reaches this number, dump the currently retrieved indexes stored in memory
    
    # Load partial index as an iterator
    partial_index_list = [load_partial_index(f) for f in files_list]
    tokens_list = [next(g) for g in partial_index_list]  # This contains the read buffer for every token
    postings_list = [next(g) for g in partial_index_list]  # This contains the read buffer for every corresponding postings
    position_table = {}  # We use this table to keep track of position of every token location in the pickle file
    
    while partial_index_list:  # Keep running until every partial index file is depleted (no more elements)
        matching = []
        min_token = min(tokens_list)  # Get the minimum token (as the base token to compare others to)
        
        # Check if any other partial indexes contain the same token
        for i, t in enumerate(tokens_list):
            if t == min_token:
                matching.append(i)  # Add to matching if true
        
        # Dump combined postings list to disk for min_token (current token)
        if matching:
            postings_merged = []
            for i in matching:
                postings_merged.extend(postings_list[i])  # Extend postings list of all matching tokens
            postings_merged.sort()  # Sort postings by docIDs
            index_table.update({min_token : postings_merged})  # Update the index table since all postings is combined for min_token
            for i in sorted(matching, reverse=True):  # Check descending so higher index is deleted first
                iter_data = is_iter_done(partial_index_list[i])  # Check each read buffer and if partial index file is done reading
                # Remove partial index from list if read buffer is empty
                if iter_data == None:  
                    del partial_index_list[i]
                    del tokens_list[i]
                    del postings_list[i]
                    os.remove(files_list[i])
                    print(f'deleted {files_list[i]}')
                    del files_list[i]
                else:
                    tokens_list[i] = iter_data[0]
                    postings_list[i] = iter_data[1]
        # Dump partial index table if token limit reaches 200000
        if len(index_table) % divider == 0:
            dump_merged_index(index_table, position_table, total_document_count)
    dump_merged_index(index_table, position_table, total_document_count)  # Dump partial index table again since index table isn't empty
    dump_index_data(position_table)  # Dump position data to a pickle file
                
def dump_merged_index(index_table, position_table, total_document_count):
    """
    Reads and dumps the partial indexes and updates the position table.

    :param index_table: Dictionary containing partial indexes.
    :param position_table: Dictionary containing positional data.
    """
    with open('index/index.p', 'ab') as file:
        for i, p in index_table.items():
            print(f'dumped {i}')
            for index, post in enumerate(p):
                tf_weight = post[1]  # Gets the tf-weight
                idf_weight = math.log10(total_document_count / len(p))  # len of p gets total number of documents associated with token
                tfidf = tf_weight * idf_weight
                p[index] = (post[0], tfidf, post[2])  # Update tuple with tf-idf
            position_table[i] = file.tell()  # Stores position of the token that is dumped
            pickle.dump({'token' : i, 'posting': p}, file)
    # Free up memory once partial indexes is dumped to disk
    index_table.clear()
    gc.collect()
    
def dump_index_data(position_table):
    """
    Reads and dumps the positional data of every token.

    :param position_table: Dictionary containing positional data.
    """
    with open('index/position.p', 'wb') as file:
        pickle.dump(position_table, file)
    # Free up memory once positional data is dumped to disk
    position_table.clear()
    gc.collect()

def is_iter_done(partial_index):
    """
    Gets the read buffer and returns its next element if it exists.

    :param partial_index: Generator object of partial index.
    """
    try:
        token_iter = next(partial_index)
        postings_iter = next(partial_index)
        return (token_iter, postings_iter)
    except StopIteration:
        return None  # HARD CODED TO GET CHECKED IN OUTER FUNCTION

def load_partial_index(file_path):
    """
    Reads in a partial index file path and returns a generator object.

    :param file_path: String that contains partial index.
    """
    print(f'loaded {file_path}')
    with open(file_path, 'rb') as file:
        index_table = pickle.load(file)
        for t, p in index_table.items():
            # This way, we can get a read buffer instead of reading the whole partial index (saves a lot of memory)
            yield t  # Returns token generator
            yield p  # Returns postings generator

def build_index(file_dir : str) -> int:
    """
    Reads in a root directory that contains html files to build our indexes.

    :param file_dir: String that contains root directory.
    
    :return: int number of documents in Corpus
    """
    # Create the index directory to hold all the files the indexes will be dumped and merged into
    try:
        os.mkdir("index")
    except (FileExistsError):
        pass
      
    # Determine when to periodically dump index
    files_list = get_file_list(file_dir, 'json')
    divider = round(len(files_list) / 10)  # Divider is currently hard coded, change accordingly
    
    # Uniquely ID the files to map in the index table
    id_num = 0
    
    # (token : list of Postings)
    # Postings = (unique DocID that it occurs in, frequency of token, list of positions in document)
    index_table = defaultdict(list)
    
    # Bookkeeping tables for additional useful data
    url_table = []  # Uses index as docID (starting from 0)
    title_table = [] 
    header_table = []
    bold_table = []    
    file_num = 0
    url_exists = set()  # Used for keeping track of repeated URLs
    
    # Get tokens, their positions, and what URL they came from 
    # to create a "Posting" for the inverted index of that term
    # Postings are a tuple of the unique DocID, positions
    # @ current doc id
    for file_path in files_list:    
        soup, url = get_html_data(file_path)
        
        if url in url_exists:
            continue  # Skip this document because it exists
        url_exists.add(url)
        
        token_data = tokenize(soup)
        token_frequency = token_data['tk_freq']
        token_position = token_data['tk_pos']
        title_position = token_data['ti_pos']
        bold_position = token_data['bo_pos']
        header_position = token_data['he_pos']
        
        url_table.append(url)
        title_table.append(title_position)
        bold_table.append(bold_position)
        header_table.append(header_position)
        
        for tkn, tf in token_frequency.items():
            # Format of posting is --> (doc_id, tf-weight, token_position)
            tf_wt = 1 + math.log10(tf)
            index_table[tkn].append((id_num, tf_wt, token_position[tkn]))
        id_num += 1
        print(id_num)
        
        # Dump indexes into a file periodically (previously determined beforehand)
        if id_num % divider == 0:
            dump_index(index_table, f'partial{file_num}.p')
            file_num += 1
    
    # Clear the list from memory
    files_list.clear()
    # Dump the rest of the indexes
    url_exists.clear()
    dump_index(index_table, f'partial{file_num}.p')
    dump_bookkeeping_data(url_table, title_table, bold_table, header_table)
    return id_num

if __name__ == '__main__':
    start_time = time.time()
    # Build index and merge index can be done individually as long as there are partial indexes ready for merging
    file_dir = sys.argv[1].rstrip('/')  # Specify directory that contains json files
    total_document_count = build_index(file_dir + '/')
    merge_index(total_document_count)
    print(f'{time.time() - start_time:.10f}')