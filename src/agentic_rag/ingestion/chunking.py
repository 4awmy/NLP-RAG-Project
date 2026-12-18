"""Text splitter configuration."""
from langchain_text_splitters import RecursiveCharacterTextSplitter

def split_documents(documents, chunk_size: int = 1000, chunk_overlap: int = 150):
    return RecursiveCharacterTextSplitter(chunk_size=chunk_size, chunk_overlap=chunk_overlap).split_documents(documents)


def chunk_documents(documents, chunk_size: int = 1000, chunk_overlap: int = 150):
    return split_documents(documents, chunk_size, chunk_overlap)
