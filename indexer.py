import os
import sys
import json
import pickle
import gc
from bs4 import BeautifulSoup
from collections import defaultdict

def tokenize(str_to_tokenize : str):
    """
    Reads in a string and returns a list of tokens from string.

    :param str_to_tokenize: String to be read.
    :return: List of the tokens in that string.
    """
    token_frequency = defaultdict(int)
    token_position = defaultdict(list)
    token_sequence = ''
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

def get_file_list(file_dir, extension):
    if extension == 'p':
        return [file_dir + f for f in os.listdir(file_dir) if f.endswith(extension)]
    
    dir_list = [file_dir + f + '/' for f in os.listdir(file_dir) if os.path.isdir(file_dir + f)]
    
    files_list = []
    for dir in dir_list:
        files_list += [dir + f for f in os.listdir(dir) if f.endswith(extension)]
    dir_list.clear()
    return files_list
  
def get_html_data(file_path):
    with open(file_path, 'r') as file:
        data = json.loads(file.read())
        url = data['url']
        soup = BeautifulSoup(data['content'], 'html.parser')
        tokens, positions = tokenize(soup.get_text())
        return tokens, positions, url

def dump_index(indexes, path):
    with open(path, 'wb') as file:
        for i in sorted(indexes.items()):
            print(f'dumping {i[0]}')
            pickle.dump({'token': i[0], 'postings': i[1]}, file)
    indexes.clear()
    gc.collect()
    
def merge_index():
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
    
def merge_files(file1, file2, file3):
    with open(file1, 'rb') as f1, open(file2, 'rb') as f2, open(file3, 'wb') as f3:
        try:
            posting1 = pickle.load(f1)
            posting2 = pickle.load(f2)
            
            while posting1 and posting2:  # keeps going until one is empty
                key1 = posting1['token']
                key2 = posting2['token']
                post1 = posting1['postings']
                post2 = posting2['postings']
                
                if key1 == key2:
                    posting1 = pickle.load(f1)
                    posting2 = pickle.load(f2)
                    joined_post = sorted(post1 + post2)
                    pickle.dump({'token': key1, 'postings': joined_post}, f3)
                    joined_post.clear()
                    print(f'merged {key1}')
                elif key1 < key2:
                    posting1 = pickle.load(f1)
                    pickle.dump({'token': key1, 'postings': post1}, f3)
                    print(f'dumped {key1}')
                else:
                    posting2 = pickle.load(f2)
                    pickle.dump({'token': key2, 'postings': post2}, f3)
                    print(f'dumped {key2}')
        except EOFError:
            print('merging file complete')

def build_index(file_dir):
    try:
        os.mkdir("index")
    except (FileExistsError):
        pass
    
    files_list = get_file_list(file_dir, 'json')
    divider = round(len(files_list) / 10)
    
    id_num = 0
    index_table = defaultdict(list)
    file_num = 0
    
    for file_path in files_list:
        tokens, positions, url = get_html_data(file_path)
        id_num += 1
        for t, c in tokens.items():
            index_table[t].append((id_num, c, positions[t]))
        print(id_num)
        
        # tokens.clear()
        # positions.clear()
        # gc.collect()

        if id_num % divider == 0:
            dump_index(index_table, f'index/index{file_num}.p')
            file_num += 1
            
    files_list.clear()
    dump_index(index_table, f'index/index{file_num}.p')

if __name__ == '__main__':
    file_dir = sys.argv[1]
    build_index(file_dir + '/')
    merge_index()