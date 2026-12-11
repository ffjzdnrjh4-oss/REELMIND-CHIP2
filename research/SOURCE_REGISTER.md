# Research Source Register

Use this file to track sources consulted for REELMIND CHIP. Do not list a source as supporting a claim until the relevant passage has been checked. The uploaded-paper review is at `.claude/skills/reelmind-intelligence/references/uploaded-paper-review.md`.

## Uploaded source set — reviewed 2026-12-11

| ID | Title | Publisher / author | Version/date in supplied PDF | URL / identifier | Project relevance | Evidence status / caveat |
|---|---|---|---|---|---|---|
| UP-001 | Catching Dark Signals in Algorithms: Unveiling Audiovisual and Thematic Markers of Unsafe Content Recommended for Children and Teenagers | Xue et al.; University of Utah / UC Davis | arXiv:2507.12571v2, 2025-08-01 | https://arxiv.org/abs/2507.12571 | Multimodal feature extraction; algorithm auditing; visual/audio/topic annotation | Study-specific associations; child-safety audit, not proof of Reels ranking features or hidden markers |
| UP-002 | Baseline and Incremental: User, Item, and Request Debiasing in Instagram Feed Ranking | Chen et al.; Meta | arXiv:2610.27423v1, 2026-10-20 | https://arxiv.org/abs/2610.27423 | Instagram Feed value models; viewer/item/request baselines; engagement debiasing | Feed-specific; do not automatically generalize to Reels |
| UP-003 | LIGE-GR: A Smooth Leap from Ranking to Generative Recommendation in the LLM Era | Srinivas et al.; Meta | arXiv:2609.18148v2, 2026-09-20 | https://arxiv.org/abs/2609.18148 | Instagram Reels listwise recommendation and sequence-level optimization | Platform-side architecture; not a creator-side marker technique |
| UP-004 | MuSeR: Scalable Long-sequence Recommendation with Multi-interest Modeling | Fu et al.; Baidu / City University of Hong Kong / CUHK | arXiv:2609.23677v1, 2026-09-20 | https://arxiv.org/abs/2609.23677 | Long histories, multi-interest representation, retrieval | Baidu system; transfer to Instagram is not established |
| UP-005 | Retentive Relevance: Capturing Long-Term User Value in Recommendation Systems | Bakhshi et al.; Meta | arXiv:2510.07621v1, 2025-10-08 | https://arxiv.org/abs/2510.07621 | Long-term satisfaction/return intent beyond immediate engagement | Platform-side survey feedback; not generally observable by creators |
| UP-006 | Mend the Measurement Gap: Latent User Preference Modeling for Short-Form Video Recommendation | Chang et al.; Google / YouTube | arXiv:2609.32839v1, 2026-09-26 | https://arxiv.org/abs/2609.32839 | Watch-time and completion confounding; latent preference measurement | YouTube Shorts system; not Instagram implementation |
| UP-007 | Multimodal Foundation Model-Driven User Interest Modeling and Behavior Analysis on Short Video Platforms | Zhao et al.; mixed academic/industry affiliations | Bibliographic identifier/venue not confirmed from supplied PDF | Supplied PDF: 250904751v1_261210_171120.pdf | Conceptual multimodal architecture and interest modelling | Lower-confidence lead; verify publication status, methods, dataset and reproducibility before relying on claims |
| UP-008 | RECAP: Feedback-Driven Streaming Semantic User Profiles for Short-Video Recommendation | Zhao et al.; Kuaishou / academic collaborators | arXiv:2607.15730v1, 2026-07-17 | https://arxiv.org/abs/2607.15730 | Streaming semantic user profiles and feedback-driven profile updates | Kuaishou system; not Instagram implementation |
| UP-009 | NEXT: Reasoning-Driven Video Recommendation via a Vision-Language Model | Liu et al.; Meta | arXiv:2607.24789v1, 2026-06-27 | https://arxiv.org/abs/2607.24789 | Video understanding, next-intent inference, semantic retrieval | Platform-side retrieval system; does not prove hidden payload control |

### Duplicate handling

The uploaded file `250712571v2-1_261210_170332.pdf` is byte-identical to `250712571v2_261210_170259.pdf`. It is an additional copy of UP-001, not a tenth independent paper.

## Existing project source

| ID | Title | Publisher / author | URL | Published | Accessed | Claim or topic | Limitations | Evidence label |
|---|---|---|---|---|---|---|---|---|
| SRC-0001 | GitHub Apps: installing a third-party app | GitHub Docs | https://docs.github.com/en/apps/using-github-apps/installing-a-github-app-from-a-third-party | — | 2026-12-11 | Distinction between authorization, installation, and repository selection | Describes GitHub integration, not Instagram ranking | Verified |

## Intake checklist
- Is the source primary or secondary?
- Is the author/publisher identifiable?
- Is the publication date and version known?
- Does the source directly support the claim?
- What are the limitations, cohort, platform surface, and conflicts of interest?
- Is the claim current and relevant to the platform version being studied?
- Is this source a duplicate or a distinct independent study?


## Uploaded source set — batch 2 reviewed 2026-12-11

| ID | Title | Publisher / author | Version/date in supplied PDF | URL / identifier | Project relevance | Evidence status / caveat |
|---|---|---|---|---|---|---|
| UP-010 | SilverTorch: A Unified Model-based System to Democratize Large-Scale Recommendation on GPUs | Xue et al.; Meta Platforms | arXiv:2511.14881v5, 2026-05-08; SIGIR '26; DOI 10.1145/3805712.3809755 | https://arxiv.org/abs/2511.14881 | ANN retrieval, GPU feature filtering and retrieval serving | Infrastructure paper; not Instagram content understanding or creator-side marker control |
| UP-011 | Understanding the Core: Generative Temporal-Hierarchical Behavior Modeling for Recommendation (GAMER) | Wang et al.; Tsinghua University / Kuaishou Technology | arXiv:2511.03155v3, 2026-12-07 | https://arxiv.org/abs/2511.03155 ; https://github.com/wzf2000/GAMER | Temporal user histories, engagement-depth hierarchy, core-behavior retrieval and response prediction | Short-video advertising benchmark and advertising A/B; not organic Instagram Reels |
| UP-012 | TGR: Advancing Industrial Recommendation from Generative-Paradigm Ranking toward Unified Generation and Reasoning | TGR Team; Tencent PCG | arXiv:2609.00986v1, 2026-09-01 | https://arxiv.org/abs/2609.00986 | Integrated generative ranking, item/slate generation and latent reasoning representations | Tencent technical report; not Instagram implementation or creator-side hidden-marker evidence |

### Batch 2 duplicate handling
- 260918148v2_261210_171336.pdf is LIGE-GR (arXiv:2609.18148v2), already registered as UP-003 in batch 1. Count once.
- Batch 2 adds three unique works. Combined corpus total: 12 unique works.

