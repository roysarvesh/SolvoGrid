"""Knowledge-base ingestion and FAISS retrieval."""
import logging
from pathlib import Path

from langchain_community.document_loaders import Docx2txtLoader, PyPDFLoader, TextLoader
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

logger = logging.getLogger(__name__)


class KnowledgeBaseService:
    """Builds and queries a local FAISS index using Gemini embeddings."""

    def __init__(self, embeddings: object, index_path: Path) -> None:
        self._embeddings = embeddings
        self._index_path = index_path
        self._store: FAISS | None = None

    @property
    def ready(self) -> bool:
        """Whether a usable vector store is loaded in memory."""
        return self._store is not None

    def build_from_directory(self, directory: Path) -> int:
        """Load supported files, chunk their content, and persist a FAISS index."""
        documents: list[Document] = []
        for path in directory.rglob("*"):
            if not path.is_file():
                continue
            loader = self._loader_for(path)
            if loader is None:
                continue
            documents.extend(loader.load())
        if not documents:
            raise ValueError("No supported knowledge-base documents were found.")
        chunks = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=100).split_documents(documents)
        self._store = FAISS.from_documents(chunks, self._embeddings)
        self._index_path.mkdir(parents=True, exist_ok=True)
        self._store.save_local(str(self._index_path))
        logger.info("built_faiss_index chunks=%s", len(chunks))
        return len(chunks)

    def load(self) -> bool:
        """Load a persisted index, returning False if none has been built yet."""
        index_file = self._index_path / "index.faiss"
        if not index_file.exists():
            return False
        self._store = FAISS.load_local(str(self._index_path), self._embeddings, allow_dangerous_deserialization=True)
        return True

    def search(self, query: str, k: int = 5) -> list[tuple[Document, float]]:
        """Retrieve at most five authoritative documents with distance scores."""
        if self._store is None:
            raise RuntimeError("Knowledge base index is not ready. Upload or build documentation first.")
        results = self._store.similarity_search_with_score(query, k=k)
        logger.info("retrieved_documents count=%s sources=%s", len(results), [item[0].metadata.get("source") for item in results])
        return results

    @staticmethod
    def _loader_for(path: Path) -> object | None:
        """Select a document loader based on extension."""
        if path.suffix.lower() in {".md", ".txt"}:
            return TextLoader(str(path), encoding="utf-8")
        if path.suffix.lower() == ".pdf":
            return PyPDFLoader(str(path))
        if path.suffix.lower() == ".docx":
            return Docx2txtLoader(str(path))
        return None
