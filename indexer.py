import os
from bs4 import BeautifulSoup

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
            word_count += 1
            if token_sequence:  # Accepts single word tokens (add if sequence is not empty)
                tokens_list.append(token_sequence)
            token_sequence = ''

    if token_sequence:
        tokens_list.append(token_sequence)

    return tokens_list

def build_index():
    for root, dirs, files in os.walk('DEV/'):
        file_list = [os.path.join(root, file_name) for file_name in files if file_name.endswith('.json')]
        for file_path in file_list:
            with open(file_path, 'r') as file:
                soup = BeautifulSoup(file.read(), 'html.parser')
                tokenize(soup.get_text())

if __name__ == '__main__':
    build_index()