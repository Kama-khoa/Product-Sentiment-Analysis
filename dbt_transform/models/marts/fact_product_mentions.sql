SELECT
    {{ dbt_utils.generate_surrogate_key(['s.sentence_id', 's.entity_name']) }} AS mention_id,
    s.sentence_id,
    s.video_id,
    s.entity_name                                      AS product_name,
    s.aspect_l1,
    s.aspect_l2,
    s.sentiment_label,
    s.sentiment_score,
    s.confidence_score,
    s.inference_model,
    s.language_code,
    s.thread_resolved,
    COALESCE(CAST(v.like_count AS FLOAT64), 0)         AS video_like_count,
    COALESCE(CAST(v.view_count AS FLOAT64), 0)         AS video_view_count,
    LOG(1 + COALESCE(CAST(v.like_count AS FLOAT64), 0)) AS interaction_weight,
    s.data_quality_score,
    s.tenant_id,
    DATE(v.publish_date)                               AS mention_date,
    s.processed_at
FROM {{ ref('int_sentiment_results') }} s
LEFT JOIN {{ ref('stg_youtube_videos') }} v USING (video_id)
WHERE s.data_quality_score > 0.5
