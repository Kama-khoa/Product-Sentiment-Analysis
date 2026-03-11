import json
from typing import List, Any
from google.cloud import storage
from core.base_loader import BaseLoader
from core.base_extractor import RawPost, RawComment
import logging

logger = logging.getLogger(__name__)


class GCSLoader(BaseLoader):

    def __init__(self, project_id: str, bucket_name: str):
        super().__init__(project_id)
        self._bucket_name = bucket_name
        self._client = storage.Client(project=project_id)
        self._bucket = self._client.bucket(bucket_name)

    def upload(self, data: List[Any], destination: str) -> bool:
        try:
            blob = self._bucket.blob(destination)
            content = "\n".join(
                json.dumps(item, ensure_ascii=False, default=str) for item in data
            )
            blob.upload_from_string(content, content_type="application/json")
            logger.info(f"[GCS] Uploaded {len(data)} records → gs://{self._bucket_name}/{destination}")
            return True
        except Exception as e:
            logger.error(f"[GCS] upload() failed: {e}")
            return False

    def upload_posts(self, posts: List[RawPost], gcs_prefix: str) -> bool:
        records = [post.__dict__ for post in posts]
        return self.upload(records, f"{gcs_prefix}/posts.jsonl")

    def upload_comments(self, comments: List[RawComment], gcs_prefix: str) -> bool:
        records = [comment.__dict__ for comment in comments]
        return self.upload(records, f"{gcs_prefix}/comments.jsonl")
