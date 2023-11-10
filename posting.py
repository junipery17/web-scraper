class Posting:
    def __init__(self, docID : int, tfidf : int, fields : list = list(), positions : list = list()) -> None:
        '''
        Posting Class will hold information about the term/word in a unique document
        docID: a unique integer representing a document where the term appears in
        tfidf: frequency of term used in the document
        fields: list of fields where the the term appears on the document (title, paragraph, etc.)
        positions: list of indexes of where the term appears in the document (used to check proximity)
        '''
        self.docID = docID
        self.tfidf = tfidf # use freq counts for now
        self.fields = fields # title, paragraph, etc (extra stuff)
        self.positions = positions # proximity (where appear in text) LIST of where tokens located
    
    def get_docID(self):
        return self.docID

    def get_tfidf(self):
        return self.tfidf

    def get_fields(self):
        return self.fields

    def get_positions(self):
        return self.positions

    def __repr__(self):
        return f'Posting({self.docID}, {self.tfidf}, {self.fields}, {self.positions})'
    
    def __gt__(self, other):
        if isinstance(other, Posting):
            return self.docID > other.get_docID()
        raise ValueError()