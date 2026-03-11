SELECT
    sentence_id,
    comment_id,
    video_id,
    clean_text,
    entity_name,
    aspect_l1,
    aspect_l2,
    sentiment_label,
    CAST(sentiment_score     AS FLOAT64) AS sentiment_score,
    CAST(confidence_score    AS FLOAT64) AS confidence_score,
    inference_model,
    routing_reason,
    language_code,
    thread_resolved,
    tenant_id,
    processed_at
FROM {{ source('pipeline_outputs', 'sentiment_results_raw') }}
WHERE confidence_score  > 0.50
  AND entity_name       IS NOT NULL
  AND aspect_l1         IS NOT NULL
  AND sentiment_label   IN ('POSITIVE', 'NEUTRAL', 'NEGATIVE')
