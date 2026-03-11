SELECT
    post_id                                                AS video_id,
    title,
    TIMESTAMP(publish_date)                                AS publish_date,
    author_id                                              AS channel_id,
    JSON_EXTRACT_SCALAR(extra, '$.channel_title')          AS channel_title,
    COALESCE(SAFE_CAST(view_count    AS INT64), 0)         AS view_count,
    COALESCE(SAFE_CAST(like_count    AS INT64), 0)         AS like_count,
    COALESCE(SAFE_CAST(comment_count AS INT64), 0)         AS comment_count,
    url,
    tenant_id,
    CURRENT_TIMESTAMP()                                    AS loaded_at
FROM {{ source('raw', 'raw_youtube_videos') }}
WHERE post_id IS NOT NULL
