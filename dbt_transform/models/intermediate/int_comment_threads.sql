WITH parent_comments AS (
    SELECT
        comment_id,
        video_id,
        text_original,
        author_id,
        published_at,
        like_count,
        data_quality_score,
        tenant_id
    FROM {{ ref('stg_youtube_comments') }}
    WHERE is_reply = FALSE
      AND data_quality_score > 0
),

replies AS (
    SELECT
        comment_id,
        parent_comment_id,
        text_original AS reply_text,
        like_count    AS reply_like_count,
        data_quality_score
    FROM {{ ref('stg_youtube_comments') }}
    WHERE is_reply = TRUE
      AND data_quality_score > 0
),

threads_aggregated AS (
    SELECT
        p.comment_id                                          AS thread_id,
        p.video_id,
        p.text_original                                       AS parent_text,
        p.author_id                                           AS parent_author_id,
        p.published_at,
        p.like_count,
        p.data_quality_score,
        p.tenant_id,
        ARRAY_AGG(
            STRUCT(
                r.comment_id   AS reply_id,
                r.reply_text,
                r.reply_like_count
            )
            ORDER BY r.reply_like_count DESC
        )                                                     AS replies,
        COUNT(r.comment_id)                                   AS reply_count,
        NULL                                                  AS resolved_entities
    FROM parent_comments p
    LEFT JOIN replies r ON r.parent_comment_id = p.comment_id
    GROUP BY
        p.comment_id, p.video_id, p.text_original,
        p.author_id, p.published_at, p.like_count,
        p.data_quality_score, p.tenant_id
)

SELECT
    thread_id,
    video_id,
    parent_text,
    parent_author_id,
    published_at,
    like_count,
    data_quality_score,
    tenant_id,
    replies,
    reply_count,
    resolved_entities,
    CASE WHEN reply_count > 0 THEN TRUE ELSE FALSE END AS has_replies,
    CURRENT_TIMESTAMP()                                AS created_at
FROM threads_aggregated
