class Posting:
    def __init__(self, docid, tfidf, fields, position):
        self.docid = docid
        self.tfidf = tfidf # use freq counts for now
        self.fields = fields #title, paragraph, etc (extra stuff)
        self.position = position #proximity (where appear in text)