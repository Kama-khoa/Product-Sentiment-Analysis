WITH product_stats AS (
    SELECT
        s.entity_name                   AS product_name,
        s.tenant_id,
        MIN(DATE(v.publish_date))       AS first_seen_date,
        MAX(DATE(v.publish_date))       AS last_seen_date,
        COUNT(DISTINCT s.video_id)      AS video_count,
        COUNT(*)                        AS total_mentions,
        ROUND(AVG(s.sentiment_score), 4) AS avg_sentiment_score
    FROM {{ ref('int_sentiment_results') }} s
    LEFT JOIN {{ ref('stg_youtube_videos') }} v USING (video_id)
    WHERE s.entity_name IS NOT NULL
    GROUP BY s.entity_name, s.tenant_id
)

SELECT
    {{ dbt_utils.generate_surrogate_key(['product_name', 'tenant_id']) }} AS product_id,
    product_name,
    tenant_id,
    first_seen_date,
    last_seen_date,
    video_count,
    total_mentions,
    avg_sentiment_score,
    CURRENT_TIMESTAMP() AS updated_at
FROM product_stats
