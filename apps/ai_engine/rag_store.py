import os
import logging
from django.conf import settings

os.environ.setdefault('ANONYMIZED_TELEMETRY', 'False')

import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer

logger = logging.getLogger(__name__)

class RAGStore:
    def __init__(self):
        if not getattr(settings, 'AI_ENABLE_RAG', False):
            self.client = None
            self.collection = None
            self.embedding_model = None
            return

        # We store the chroma db locally in the project root
        self.db_dir = os.path.join(settings.BASE_DIR, 'chroma_db')
        self.collection_name = 'food_prices'
        
        try:
            self.client = chromadb.PersistentClient(
                path=self.db_dir,
                settings=Settings(anonymized_telemetry=False),
            )
            # Create or get collection
            self.collection = self.client.get_or_create_collection(
                name=self.collection_name,
                metadata={"hnsw:space": "cosine"}
            )
            # We use a lightweight local model to generate embeddings
            # This runs entirely on the CPU locally, zero cost
            self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        except Exception as e:
            logger.error(f"Failed to initialize RAG Store: {e}")
            self.client = None
            self.collection = None
            self.embedding_model = None

    def get_embeddings(self, texts):
        if not self.embedding_model:
            return []
        return self.embedding_model.encode(texts).tolist()

    def add_foods(self, foods: list):
        """
        foods is a list of dicts: [{'id': '1', 'name': 'Chicken Breast', 'price_info': '1200 PKR/kg'}]
        """
        if not self.collection:
            return

        ids = [f["id"] for f in foods]
        documents = [f"{f['name']} - {f['price_info']}" for f in foods]
        metadatas = [{"name": f["name"], "price": f["price_info"]} for f in foods]
        
        embeddings = self.get_embeddings(documents)

        self.collection.upsert(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas
        )

    def query_prices(self, query: str, n_results=5) -> str:
        """
        Queries the vector DB for the most relevant food items based on the user's message.
        Returns a formatted string of pricing context.
        """
        if not self.collection:
            return "No local pricing data available."

        try:
            query_embedding = self.get_embeddings([query])[0]
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=n_results
            )

            if not results['documents'] or not results['documents'][0]:
                return "No matching food prices found."

            context_lines = []
            for doc in results['documents'][0]:
                context_lines.append(f"- {doc}")

            return "\n".join(context_lines)
        except Exception as e:
            logger.error(f"Error querying RAG store: {e}")
            return "Error retrieving pricing data."
