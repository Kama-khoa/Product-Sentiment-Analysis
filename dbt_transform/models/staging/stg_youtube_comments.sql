WITH raw_comments AS (
    SELECT
        comment_id,
        post_id                                            AS video_id,
        text_original,
        author_id,
        TIMESTAMP(published_at)                            AS published_at,
        COALESCE(SAFE_CAST(like_count AS INT64), 0)        AS like_count,
        CAST(is_reply AS BOOL)                             AS is_reply,
        parent_comment_id,
        tenant_id
    FROM {{ source('raw', 'raw_youtube_comments') }}
    WHERE comment_id     IS NOT NULL
      AND text_original  IS NOT NULL
      AND LENGTH(TRIM(text_original)) > 0
),

quality_scored AS (
    SELECT
        *,
        CASE
            WHEN LENGTH(TRIM(text_original)) < 3               THEN 0.0
            WHEN REGEXP_CONTAINS(text_original, r'(.)\1{4,}')  THEN 0.1
            WHEN LENGTH(TRIM(text_original)) BETWEEN 3 AND 10  THEN 0.5
            ELSE 1.0
        END AS data_quality_score
    FROM raw_comments
)

SELECT *
FROM quality_scored
WHERE data_quality_score > 0
