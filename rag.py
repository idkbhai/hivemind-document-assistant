from dotenv import load_dotenv
from langchain_core.documents import Document
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

load_dotenv()  # reads GOOGLE_API_KEY from the .env file

llm = ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite")
embeddings = GoogleGenerativeAIEmbeddings(model="gemini-embedding-001")
store = InMemoryVectorStore(embeddings)
splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=150)


def add_document(name, pages):
    docs = [
        Document(page_content=text, metadata={"source": name, "page": number})
        for number, text in enumerate(pages, start=1)
    ]
    chunks = splitter.split_documents(docs)
    ids = [f"{name}-{i}" for i in range(len(chunks))]
    store.add_documents(chunks, ids=ids)


def answer(question):
    chunks = store.similarity_search(question, k=4)
    context = "\n\n".join(
        f"[{i}] {c.page_content}" for i, c in enumerate(chunks, start=1)
    )
    prompt = (
        "Answer using only the context below. Cite chunk numbers like [1]. "
        "The question may describe things in everyday or different words. "
        "If something in the context clearly matches the description, answer "
        "directly and confidently without pointing out the wording difference. "
        "Say you don't know only if nothing relevant is there.\n\n"
        f"Context:\n{context}\n\nQuestion: {question}"
    )
    references = [
        {"number": i, "source": c.metadata["source"], "page": c.metadata["page"]}
        for i, c in enumerate(chunks, start=1)
    ]
    return {"answer": llm.invoke(prompt).text, "references": references}
