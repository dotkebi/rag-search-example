"""
Elasticsearch service for keyword search with Korean language support
"""

import os
from typing import List, Dict, Any
from elasticsearch import Elasticsearch
from elasticsearch.helpers import bulk


class ElasticsearchService:
    def __init__(self):
        es_host = os.getenv("ELASTICSEARCH_HOST", "localhost")
        es_port = os.getenv("ELASTICSEARCH_PORT", "9200")

        self.es = Elasticsearch(
            [f"http://{es_host}:{es_port}"],
            request_timeout=30,
            max_retries=3,
            retry_on_timeout=True
        )

        self.index_name = "rag_documents"
        self.analyzer_name = "cjk"  # Default analyzer

        # Wait for Elasticsearch to be ready
        self._wait_for_connection()

        # Create index with Korean analyzer if it doesn't exist
        self._create_index_if_not_exists()

        print(f"[ELASTICSEARCH] Connected to Elasticsearch at {es_host}:{es_port}")

    def _wait_for_connection(self, max_retries: int = 30):
        """Wait for Elasticsearch to be ready"""
        import time
        for i in range(max_retries):
            try:
                if self.es.ping():
                    print("[ELASTICSEARCH] ✅ Elasticsearch is ready")
                    return
            except Exception as e:
                if i < max_retries - 1:
                    print(f"[ELASTICSEARCH] Waiting for Elasticsearch... ({i+1}/{max_retries})")
                    time.sleep(2)
                else:
                    raise Exception(f"Elasticsearch not available after {max_retries} retries: {e}")

    def _create_index_if_not_exists(self):
        """Create index with Korean language support"""
        if self.es.indices.exists(index=self.index_name):
            print(f"[ELASTICSEARCH] Index '{self.index_name}' already exists")
            return

        # Try to use nori plugin (installed via elasticsearch-plugin install analysis-nori)
        # If it fails, fallback to CJK analyzer
        try:
            print("[ELASTICSEARCH] Attempting to create index with Nori Korean analyzer...")
            index_settings = {
                "settings": {
                    "analysis": {
                        "analyzer": {
                            "korean": {
                                "type": "custom",
                                "tokenizer": "nori_tokenizer",
                                "filter": ["lowercase", "nori_readingform"]
                            }
                        }
                    },
                    "index": {
                        "number_of_shards": 1,
                        "number_of_replicas": 0
                    }
                },
                "mappings": {
                    "properties": {
                        "chunk_id": {"type": "keyword"},
                        "document_id": {"type": "integer"},
                        "text": {
                            "type": "text",
                            "analyzer": "korean",
                            "fields": {
                                "keyword": {"type": "keyword"}
                            }
                        },
                        "chunk_index": {"type": "integer"},
                        "total_chunks": {"type": "integer"},
                        "filename": {"type": "keyword"},
                        "created_at": {"type": "date"}
                    }
                }
            }
            self.analyzer_name = "korean"

            self.es.indices.create(index=self.index_name, body=index_settings)
            print(f"[ELASTICSEARCH] ✅ Created index '{self.index_name}' with Korean nori analyzer")

        except Exception as e:
            # Nori failed, use standard analyzer with CJK tokenization
            print(f"[ELASTICSEARCH] ⚠️  Nori failed ({e}), using standard CJK analyzer")
            index_settings = {
                "settings": {
                    "analysis": {
                        "analyzer": {
                            "cjk": {
                                "type": "custom",
                                "tokenizer": "standard",
                                "filter": ["lowercase", "cjk_bigram"]
                            }
                        }
                    },
                    "index": {
                        "number_of_shards": 1,
                        "number_of_replicas": 0
                    }
                },
                "mappings": {
                    "properties": {
                        "chunk_id": {"type": "keyword"},
                        "document_id": {"type": "integer"},
                        "text": {
                            "type": "text",
                            "analyzer": "cjk",
                            "fields": {
                                "keyword": {"type": "keyword"}
                            }
                        },
                        "chunk_index": {"type": "integer"},
                        "total_chunks": {"type": "integer"},
                        "filename": {"type": "keyword"},
                        "created_at": {"type": "date"}
                    }
                }
            }
            self.analyzer_name = "cjk"

            self.es.indices.create(index=self.index_name, body=index_settings)
            print(f"[ELASTICSEARCH] ✅ Created index '{self.index_name}' with CJK fallback analyzer")

    def index_document(self, chunk_id: str, text: str, metadata: Dict[str, Any]) -> bool:
        """
        Index a single document chunk

        Args:
            chunk_id: Unique chunk ID
            text: Text content
            metadata: Document metadata (document_id, filename, chunk_index, etc.)

        Returns:
            True if successful
        """
        try:
            doc = {
                "chunk_id": chunk_id,
                "text": text,
                **metadata
            }

            self.es.index(
                index=self.index_name,
                id=chunk_id,
                document=doc
            )

            return True

        except Exception as e:
            print(f"[ELASTICSEARCH] ❌ Error indexing document {chunk_id}: {e}")
            return False

    def index_documents_bulk(self, documents: List[Dict[str, Any]]) -> int:
        """
        Bulk index multiple documents

        Args:
            documents: List of documents with chunk_id, text, and metadata

        Returns:
            Number of successfully indexed documents
        """
        if not documents:
            return 0

        try:
            actions = [
                {
                    "_index": self.index_name,
                    "_id": doc["chunk_id"],
                    "_source": doc
                }
                for doc in documents
            ]

            success, failed = bulk(self.es, actions, raise_on_error=False)

            print(f"[ELASTICSEARCH] ✅ Bulk indexed {success} documents")
            if failed:
                print(f"[ELASTICSEARCH] ⚠️  {len(failed)} documents failed to index")

            return success

        except Exception as e:
            print(f"[ELASTICSEARCH] ❌ Error bulk indexing: {e}")
            return 0

    def search(
        self,
        query: str,
        limit: int = 10,
        min_score: float = 0.0
    ) -> List[Dict[str, Any]]:
        """
        Search documents using BM25 keyword search

        Args:
            query: Search query
            limit: Maximum number of results
            min_score: Minimum score threshold

        Returns:
            List of matching documents with scores
        """
        try:
            # BM25 search using match query
            search_body = {
                "query": {
                    "match": {
                        "text": {
                            "query": query,
                            "analyzer": self.analyzer_name
                        }
                    }
                },
                "size": limit,
                "min_score": min_score
            }

            response = self.es.search(index=self.index_name, body=search_body)

            results = []
            for hit in response["hits"]["hits"]:
                results.append({
                    "id": hit["_source"]["chunk_id"],
                    "text": hit["_source"]["text"],
                    "score": hit["_score"],
                    "metadata": {
                        "document_id": hit["_source"].get("document_id"),
                        "filename": hit["_source"].get("filename"),
                        "chunk_index": hit["_source"].get("chunk_index"),
                        "total_chunks": hit["_source"].get("total_chunks")
                    }
                })

            print(f"[ELASTICSEARCH] 🔍 Found {len(results)} results for query: '{query}'")

            return results

        except Exception as e:
            print(f"[ELASTICSEARCH] ❌ Error searching: {e}")
            return []

    def delete_by_document_id(self, document_id: int) -> int:
        """
        Delete all chunks belonging to a document

        Args:
            document_id: Document ID

        Returns:
            Number of deleted documents
        """
        try:
            response = self.es.delete_by_query(
                index=self.index_name,
                body={
                    "query": {
                        "term": {"document_id": document_id}
                    }
                }
            )

            deleted = response["deleted"]
            print(f"[ELASTICSEARCH] 🗑️  Deleted {deleted} chunks for document {document_id}")

            return deleted

        except Exception as e:
            print(f"[ELASTICSEARCH] ❌ Error deleting document {document_id}: {e}")
            return 0

    def delete_all(self) -> bool:
        """Delete all documents from the index"""
        try:
            response = self.es.delete_by_query(
                index=self.index_name,
                body={"query": {"match_all": {}}}
            )

            deleted = response["deleted"]
            print(f"[ELASTICSEARCH] 🗑️  Deleted all {deleted} documents")

            return True

        except Exception as e:
            print(f"[ELASTICSEARCH] ❌ Error deleting all documents: {e}")
            return False

    def get_count(self) -> int:
        """Get total document count"""
        try:
            response = self.es.count(index=self.index_name)
            count = response["count"]
            return count
        except Exception as e:
            print(f"[ELASTICSEARCH] ❌ Error getting count: {e}")
            return 0

    def get_stats(self) -> Dict[str, Any]:
        """Get index statistics"""
        try:
            stats = self.es.indices.stats(index=self.index_name)

            return {
                "document_count": stats["_all"]["primaries"]["docs"]["count"],
                "index_size_bytes": stats["_all"]["primaries"]["store"]["size_in_bytes"],
                "index_name": self.index_name
            }
        except Exception as e:
            print(f"[ELASTICSEARCH] ❌ Error getting stats: {e}")
            return {}
