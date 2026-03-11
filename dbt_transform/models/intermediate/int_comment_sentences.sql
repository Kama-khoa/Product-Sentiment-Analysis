WITH raw_sentences AS (
    SELECT *
    FROM {{ source('pipeline_outputs', 'sentences_raw') }}
    WHERE DATE(processed_at) = CURRENT_DATE()
),

normalized AS (
    SELECT
        s.sentence_id,
        s.comment_id,
        s.video_id,
        s.text_raw,
        s.text_original,
        s.language_code,
        s.word_count,
        s.data_quality_score,
        s.tenant_id,
        s.processed_at,
        CASE
            WHEN s.language_code = 'vi' THEN s.word_segmented_text
            ELSE s.text_original
        END AS clean_text
    FROM raw_sentences s
)

SELECT
    sentence_id,
    comment_id,
    video_id,
    text_original,
    clean_text,
    language_code,
    word_count,
    data_quality_score,
    tenant_id,
    processed_at,
    CASE
        WHEN data_quality_score = 0.0 THEN 'rejected'
        WHEN data_quality_score < 0.5 THEN 'low_quality'
        ELSE 'accepted'
    END AS quality_label
FROM normalized
WHERE data_quality_score > 0.0
