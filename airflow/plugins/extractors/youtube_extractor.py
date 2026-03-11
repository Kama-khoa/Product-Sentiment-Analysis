from typing import List, Optional
from googleapiclient.discovery import build
from core.base_extractor import BasePlatformConnector, RawPost, RawComment
import logging

logger = logging.getLogger(__name__)


class YoutubeExtractor(BasePlatformConnector):

    MAX_RESULTS_PER_PAGE = 50

    def __init__(self, tenant_id: str, api_key: str):
        super().__init__(tenant_id, api_key)
        self._service = build("youtube", "v3", developerKey=api_key)

    def get_platform_name(self) -> str:
        return "youtube"

    def search(self, keywords: List[str], date_from: str, date_to: str) -> List[RawPost]:
        query = " | ".join(keywords)
        request = self._service.search().list(
            part="snippet",
            q=query,
            type="video",
            publishedAfter=f"{date_from}T00:00:00Z",
            publishedBefore=f"{date_to}T23:59:59Z",
            maxResults=self.MAX_RESULTS_PER_PAGE,
            relevanceLanguage="vi",
        )
        response = request.execute()
        video_ids = [item["id"]["videoId"] for item in response.get("items", [])]
        if not video_ids:
            return []
        return self.enrich_video_stats(video_ids)

    def enrich_video_stats(self, video_ids: List[str]) -> List[RawPost]:
        request = self._service.videos().list(
            part="snippet,statistics",
            id=",".join(video_ids),
        )
        response = request.execute()
        posts = []
        for item in response.get("items", []):
            snippet = item.get("snippet", {})
            stats = item.get("statistics", {})
            posts.append(RawPost(
                post_id=item["id"],
                platform="youtube",
                title=snippet.get("title", ""),
                url=f"https://www.youtube.com/watch?v={item['id']}",
                publish_date=snippet.get("publishedAt", "")[:10],
                author_id=snippet.get("channelId", ""),
                view_count=int(stats.get("viewCount", 0)),
                like_count=int(stats.get("likeCount", 0)),
                comment_count=int(stats.get("commentCount", 0)),
                tenant_id=self.tenant_id,
                extra={
                    "channel_title": snippet.get("channelTitle", ""),
                    "description": snippet.get("description", "")[:500],
                },
            ))
        return posts

    def get_comments(self, post_id: str, max_results: int = 100) -> List[RawComment]:
        comments: List[RawComment] = []
        page_token: Optional[str] = None
        while len(comments) < max_results:
            request = self._service.commentThreads().list(
                part="snippet,replies",
                videoId=post_id,
                maxResults=min(self.MAX_RESULTS_PER_PAGE, max_results - len(comments)),
                pageToken=page_token,
                textFormat="plainText",
            )
            try:
                response = request.execute()
            except Exception as e:
                logger.warning(f"[YouTube] get_comments({post_id}) failed: {e}")
                break

            for item in response.get("items", []):
                top = item["snippet"]["topLevelComment"]["snippet"]
                comments.append(RawComment(
                    comment_id=item["id"],
                    post_id=post_id,
                    platform="youtube",
                    text_original=top.get("textOriginal", ""),
                    author_id=top.get("authorChannelId", {}).get("value", ""),
                    published_at=top.get("publishedAt", ""),
                    like_count=int(top.get("likeCount", 0)),
                    is_reply=False,
                    parent_comment_id=None,
                    tenant_id=self.tenant_id,
                ))
                for reply in item.get("replies", {}).get("comments", []):
                    rs = reply["snippet"]
                    comments.append(RawComment(
                        comment_id=reply["id"],
                        post_id=post_id,
                        platform="youtube",
                        text_original=rs.get("textOriginal", ""),
                        author_id=rs.get("authorChannelId", {}).get("value", ""),
                        published_at=rs.get("publishedAt", ""),
                        like_count=int(rs.get("likeCount", 0)),
                        is_reply=True,
                        parent_comment_id=item["id"],
                        tenant_id=self.tenant_id,
                    ))

            page_token = response.get("nextPageToken")
            if not page_token:
                break
        return comments
