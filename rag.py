from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

documents = []

# ----------------------------
# ADD DOCUMENT TO RAG
# ----------------------------
def add_to_rag(text):
    documents.append(text)

# ----------------------------
# SEARCH RELEVANT CONTEXT
# ----------------------------
def search_rag(query):
    if not documents:
        return ""

    vectorizer = TfidfVectorizer()
    vectors = vectorizer.fit_transform(documents + [query])

    similarity = cosine_similarity(vectors[-1], vectors[:-1])

    index = similarity.argmax()

    return documents[index]