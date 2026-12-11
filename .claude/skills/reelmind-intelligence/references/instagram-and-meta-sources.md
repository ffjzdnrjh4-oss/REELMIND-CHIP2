# Instagram and Meta — Primary Research Sources

Accessed: 2026-12-11

This is a starting source list. Read the original pages before relying on a claim; note the platform surface and publication date.

## Official Meta sources

1. **How AI Influences What You See on Facebook and Instagram** (Meta, 2023-06-29)
   https://about.fb.com/news/2023/06/how-ai-ranks-content-on-facebook-and-instagram/
   - Meta describes AI predictions, multiple predictions in combination, and system cards for Feed, Stories, Reels, and other surfaces.
   - Scope: broad platform transparency; do not infer undisclosed Reels implementation details.

2. **Instagram Feed Ranking System Card** (Meta)
   https://ai.meta.com/tools/system-cards/instagram-feed-ranking/
   - Explains components and terminology for Feed ranking.
   - Scope: Feed; do not automatically generalize to Reels.

3. **Scaling the Instagram Explore recommendations system** (Meta Engineering, 2023-08-09)
   https://engineering.fb.com/2023/08/09/ml-applications/scaling-instagram-explore-recommendations-system/
   - Describes Explore, multi-stage ranking, and Two-Tower neural networks.
   - Scope: Explore; useful architectural context, not a complete Reels specification.

4. **Journey to 1000 models: Scaling Instagram's recommendation system** (Meta Engineering, 2025-05-21)
   https://engineering.fb.com/2025/05/21/production-engineering/journey-to-1000-models-scaling-instagrams-recommendation-system/
   - Discusses Instagram recommendation infrastructure and ranking funnel layers such as sourcing, early-stage ranking, and late-stage ranking.
   - Scope: infrastructure overview; verify exact surface and details in the full article.

5. **How Instagram suggests new content** (Meta Engineering, 2020-12-10)
   https://engineering.fb.com/2020/12/10/web/how-instagram-suggests-new-content/
   - Historical technical description of candidate selection and ranking signals.
   - Scope: historical; do not assume unchanged current implementation.

6. **Adapting the Facebook Reels RecSys AI Model Based on User Feedback** (Meta Engineering, 2026-01-14)
   https://engineering.fb.com/2026/01/14/ml-applications/adapting-the-facebook-reels-recsys-ai-model-based-on-user-feedback/
   - Describes a Facebook Reels recommendation model and user-feedback research.
   - Scope: Facebook Reels, not Instagram Reels. Useful comparative evidence only.

## Research cautions
- Meta's public disclosures are incomplete by design; they are not source code or a full feature inventory.
- A public description of a signal does not prove a given signal is used on every surface.
- A model architecture disclosure does not reveal exact current weights, features, thresholds, or production configuration.
- Always record the publication date and distinguish current from historical disclosures.
