with mentions as (
    select * from {{ ref('fact_product_mentions') }}
),

daily_stats as (
    select
        mention_date,
        product_id,
        product_name,
        category,
        count(*)                                                                        as total_mentions,
        countif(sentiment_label = 'POSITIVE')                                          as positive_count,
        countif(sentiment_label = 'NEGATIVE')                                          as negative_count,
        countif(sentiment_label = 'NEUTRAL')                                           as neutral_count,
        avg(sentiment_score)                                                            as mean_sentiment,
        stddev(sentiment_score)                                                         as std_sentiment,
        sum(view_count)                                                                 as total_video_views
    from mentions
    group by 1, 2, 3, 4
),

bayesian as (
    select
        *,
        50                                                                              as prior_count,
        0.0                                                                             as prior_mean,
        (prior_count * prior_mean + (positive_count - negative_count))
            / (prior_count + total_mentions)                                            as bayesian_score,
        safe_divide(std_sentiment, abs(mean_sentiment) + 0.1)                          as controversy_index
    from daily_stats
),

ranked as (
    select
        *,
        rank() over (partition by mention_date, category order by bayesian_score desc) as daily_rank
    from bayesian
)

select
    mention_date,
    product_id,
    product_name,
    category,
    daily_rank,
    total_mentions,
    positive_count,
    negative_count,
    neutral_count,
    round(bayesian_score, 4)                                                            as bayesian_score,
    round(controversy_index, 4)                                                         as controversy_index,
    total_video_views
from ranked
