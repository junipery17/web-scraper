import os

def tokenize(str_to_tokenize):
    """
    Reads in a string and returns a list of tokens from string.

    :param str_to_tokenize: String to be read.
    :return: List of the tokens in that string.
    """
    # Set of English stop words to ignore while tokenizing
    STOP_WORDS = {"a", "about", "above", "after", "again", "against", "all", "am", "an", "and", 
                "any", "are", "aren't", "as", "at", "be", "because", "been", "before", "being", 
                "below", "between", "both", "but", "by", "can't", "cannot", "could", "couldn't", "did", 
                "didn't", "do", "does", "doesn't", "doing", "don't", "down", "during", "each", "few", 
                "for", "from", "further", "had", "hadn't", "has", "hasn't", "have", "haven't", "having", 
                "he", "he'd", "he'll", "he's", "her", "here", "here's", "hers", "herself", "him", 
                "himself", "his", "how", "how's", "i", "i'd", "i'll", "i'm", "i've", "if", 
                "in", "into", "is", "isn't", "it", "it's", "its", "itself", "let's", "me", 
                "more", "most", "mustn't", "my", "myself", "no", "nor", "not", "of", "off", 
                "on", "once", "only", "or", "other", "ought", "our", "ours", "ourselves", "out", 
                "over", "own", "same", "shan't", "she", "she'd", "she'll", "she's", "should", "shouldn't", 
                "so", "some", "such", "than", "that", "that's", "the", "their", "theirs", "them", 
                "themselves", "then", "there", "there's", "these", "they", "they'd", "they'll", "they're", "they've", 
                "this", "those", "through", "to", "too", "under", "until", "up", "very", "was", 
                "wasn't", "we", "we'd", "we'll", "we're", "we've", "were", "weren't", "what", "what's", 
                "when", "when's", "where", "where's", "which", "while", "who", "who's", "whom", "why", 
                "why's", "with", "won't", "would", "wouldn't", "you", "you'd", "you'll", "you're", "you've", 
                "your", "yours", "yourself", "yourselves"}
    tokens_list = []
    token_sequence = ''
    word_count = 0

    for char in str_to_tokenize: 
        if char.isascii() and (char.isalnum() or char == "'"):  # Checks if current character is alphanumeric or part of contraction words
            token_sequence += char.lower() 
        else:
            word_count += 1
            if len(token_sequence) > 1 and token_sequence not in STOP_WORDS:  # Ignores single character and/or stop word tokens
                tokens_list.append(token_sequence)
            token_sequence = ''

    if len(token_sequence) > 1 and token_sequence not in STOP_WORDS: 
        tokens_list.append(token_sequence)

    return (tokens_list, word_count)

def launch():
    for root, dirs, files in os.walk('DEV/'):
        for file_name in files:
            file_path = os.path.join(root, file_name)
            if file_path.endswith('.json'):
                with open(file_path, 'r') as file:
                    content = file.read()
                    tokens = tokenize(content)
    print('finished reading files')


if __name__ == '__main__':
    launch()