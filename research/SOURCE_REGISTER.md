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



## Official platform and engineering sources — researched 2026-12-11

| ID | Title | Publisher | Date | URL | Claim scope | Evidence / limitation |
|---|---|---|---|---|---|---|
| META-001 | Introducing 22 system cards that explain how AI powers experiences on Facebook and Instagram | Meta AI | 2023-06-29 | https://ai.meta.com/blog/how-ai-powers-experiences-facebook-instagram-system-cards/ | Meta describes multiple separate/cooperating AI systems, multiple models, system-card surfaces, broad signal families | Verified disclosure; not a full technical spec and not all surfaces share one model |
| META-002 | The AI behind unconnected content recommendations on Facebook and Instagram | Meta AI | 2023-06-29 | https://ai.meta.com/blog/ai-unconnected-content-recommendations-facebook-instagram/ | Multimodal content understanding, retrieval/ranking, feedback, cold start, discovery | Verified Meta description; exact Instagram Reels feature extraction/weights remain undisclosed |
| META-003 | Scaling the Instagram Explore recommendations system | Meta Engineering | 2023-08-09 | https://engineering.fb.com/2023/08/09/ml-applications/scaling-instagram-explore-recommendations-system/ | Explore retrieval, Two-Tower embeddings, ANN, multi-stage ranking, reranking | Instagram Explore-specific; do not assume exact same Reels pipeline |
| META-004 | Journey to 1000 models: Scaling Instagram's recommendation system | Meta Engineering | 2025-05-21 | https://engineering.fb.com/2025/05/21/production-engineering/journey-to-1000-models-scaling-instagrams-recommendation-system/ | Instagram model fleet, per-surface ranking funnel, sourcing/ESR/LSR, model registry and reliability | Instagram engineering disclosure; not a creator-facing feature guide or complete ranking formula |
| META-005 | How AI Influences What You See on Facebook and Instagram | Meta Newsroom | 2023-06-29 | https://about.fb.com/news/2023/06/how-ai-ranks-content-on-facebook-and-instagram/ | Public explanation of AI ranking, transparency and user controls | High-level policy/technical disclosure; not model internals |
| META-006 | Instagram Feed Ranking System Card | Meta AI | Updated 2022-02-23 | https://ai.meta.com/tools/system-cards/instagram-feed-ranking/ | Feed candidate sourcing, predictions, scoring, integrity and diversity | Feed-only and dated; not a current complete Reels specification |
| META-007 | Powered by AI: Instagram's Explore recommender system | Meta AI | 2019-11-25 | https://ai.meta.com/blog/powered-by-ai-instagrams-explore-recommender-system/ | Explore candidate generation, embeddings, ranking funnel, IGQL | Historical Explore architecture; do not treat as current Reels internals |
| META-008 | Adapting the Facebook Reels RecSys AI Model Based on User Feedback | Meta Engineering | 2026-01-14 | https://engineering.fb.com/2026/01/14/ml-applications/adapting-the-facebook-reels-recsys-ai-model-based-on-user-feedback/ | Facebook Reels UTIS, direct interest feedback, audio/style/mood/motivation | Facebook Reels, not Instagram Reels; useful adjacent research only |
| META-009 | How Instagram suggests new content | Meta Engineering | 2020-12-10 | https://engineering.fb.com/2020/12/10/web/how-instagram-suggests-new-content/ | Feature families historically used in Instagram recommendations | Historical disclosure; not a current exhaustive signal list |

## Tool candidates — not yet installed or approved

| Tool | Official source | Intended role | License / review note |
|---|---|---|---|
| FFmpeg / ffprobe | https://ffmpeg.org/ ; https://github.com/FFmpeg/FFmpeg | Decode, transcode, inspect streams and metadata | Check exact build configuration and FFmpeg license (build-dependent) |
| OpenCV | https://github.com/opencv/opencv | Frame processing and computer vision | Apache-2.0; pin version and inspect optional modules |
| PySceneDetect | https://github.com/Breakthrough/PySceneDetect | Scene boundary detection and frame extraction | BSD-3-Clause per project; pin stable release |
| PaddleOCR | https://github.com/PaddlePaddle/PaddleOCR | On-screen text OCR | Apache-2.0 code; separately inspect model licenses |
| Tesseract | https://github.com/tesseract-ocr/tesseract | OCR baseline | Apache-2.0; language packs and performance need validation |
| Whisper | https://github.com/openai/whisper | ASR/transcription baseline | MIT code; model/data terms and compute requirements still review |
| librosa | https://github.com/librosa/librosa | Audio feature analysis | ISC; pin dependencies |
| Transformers | https://github.com/huggingface/transformers | Load research models for embeddings/classification | Apache-2.0 library; each model's weights/license must be reviewed separately |

Tool inclusion in this register is a candidate shortlist, not an instruction to install everything. Audit maintenance, release, dependency security, model weights, license, hardware, and reproducibility before adoption.


## Skills, engineering systems, and research infrastructure — audited 2026-12-11

| ID | Resource | Publisher / maintainer | URL | Scope checked | License / adoption caveat |
|---|---|---|---|---|---|
| TOOL-001 | Agent Skills specification | Agent Skills project; originally developed by Anthropic | https://github.com/agentskills/agentskills | Portable Skill directory structure, progressive disclosure, references and scripts | Repository reports Apache-2.0 for code and CC-BY-4.0 for documentation; retain attribution and check individual assets |
| SKILL-001 | Public Agent Skills repository | Anthropic | https://github.com/anthropics/skills | Official examples and Skill Creator workflow for drafting, evaluating and iterating Skills | Used as an official reference; individual Skill/package notices must be checked before copying or redistributing content |
| SKILL-002 | Superpowers | Jesse Vincent / contributors | https://github.com/obra/superpowers | Composable coding-agent workflows; planning, test-driven development, systematic debugging | MIT license verified; REELMIND uses an attributed, independently written adaptation rather than wholesale vendoring |
| TOOL-002 | TorchRec | Meta / PyTorch | https://github.com/meta-pytorch/torchrec | PyTorch recommendation-system primitives and large embedding/sharding infrastructure | BSD-3-Clause verified on repository; candidate, not installed |
| TOOL-003 | Transformers4Rec | NVIDIA Merlin | https://github.com/NVIDIA-Merlin/Transformers4Rec | Sequential and session-based recommendation with PyTorch | Repository displays Apache-2.0; candidate, not installed |
| TOOL-004 | DoWhy | PyWhy community | https://github.com/py-why/dowhy | Causal inference with explicit assumptions, causal graphs and refutation methods | MIT verified; a library cannot make an unidentified observational question causal |
| TOOL-005 | MLflow | MLflow community | https://github.com/mlflow/mlflow | Experiment tracking, model evaluation, registry and observability | Apache-2.0 displayed on repository; optional when project experiment volume justifies it |
| TOOL-006 | DVC | Iterative / Treeverse | https://github.com/treeverse/dvc | Data and artifact versioning; reproducible ML pipelines | Apache-2.0 displayed on repository; optional when dataset lineage requires it |
| TOOL-007 | MMAction2 | OpenMMLab | https://github.com/open-mmlab/mmaction2 | Video action understanding research toolbox | Apache-2.0 verified; heavyweight dependency stack, optional |
| TOOL-008 | PaddleOCR | PaddlePaddle | https://github.com/PaddlePaddle/PaddleOCR | OCR and image/PDF text extraction | Apache-2.0 verified for repository; verify model weights and assets independently |
| TOOL-009 | Whisper | OpenAI | https://github.com/openai/whisper | Speech recognition and timestamped transcription | MIT code license verified; validate model/runtime and data constraints separately |
| TOOL-010 | FFmpeg | FFmpeg project | https://ffmpeg.org/ ; https://github.com/FFmpeg/FFmpeg | Audio/video decode, encode, remux and stream inspection | Build configuration can affect LGPL/GPL obligations; inspect the exact binary/build |
| TOOL-011 | FAISS | Meta / contributors | https://github.com/facebookresearch/faiss | Dense-vector similarity search and approximate nearest-neighbour retrieval | Candidate only; verify current license, release, build and target hardware before adoption |

Registry notes:
- Repository popularity/stars are discovery signals, not proof of quality or scientific validity.
- "Reviewed" does not mean installed, security-certified, benchmarked on REELMIND data, or approved for production.
- Model-weight, dataset, tokenizer, font, and bundled-asset terms may differ from the software repository license.
- Re-check release activity, advisories, compatibility, and licenses before pinning any dependency.

## Primary sources opened and read in this iteration — 2026-12-12

Opened by fetching the page/PDF and reading the extracted text (not search snippets). "Read" = the passages quoted in the finding; pages were not audited line by line beyond that. Accessed 2026-12-12.

| ID | Title | Publisher / author | Date | URL | Opened | Claim scope (what it actually says) | Limitation / evidence label |
|---|---|---|---|---|---|---|---|
| META-010 | Labeling AI-Generated Images on Facebook, Instagram and Threads | Meta (about.fb.com newsroom; author not recorded) | published 2024-02-06; modified 2025-04-01 (page metadata) | https://about.fb.com/news/2024/02/labeling-ai-generated-images-on-facebook-instagram-and-threads/ | YES | Meta says it is building tools to identify invisible markers at scale — specifically the "AI generated" information in the C2PA and IPTC standards — to **label** AI images from other companies; Meta AI images carry visible markers, invisible watermarks and IPTC metadata. It states it **cannot yet detect such signals for video/audio from other companies** and uses a self-disclosure tool for them. It acknowledges "there are ways that people can strip out invisible markers". | Scope is **AI-content labelling**, not ranking/recommendation. Says nothing about reading an arbitrary creator-defined marker. Describes plans in Feb 2024; state in 2026 unknown (no later announcement was searched). Evidence label: Official platform statement (intent/capability as of its date). |
| META-011 | Helping Creators Find New Audiences (URL slug: recommendations-and-originality) | Instagram for Creators | publication date not shown in extracted text | https://creators.instagram.com/blog/recommendations-and-originality | YES | (a) Eligibility for recommendation is described as content that "is original, does not violate our community guidelines, has no visible watermarks and satisfies our recommendation guidelines". (b) When identical content exists, only the original is recommended; Instagram says it is "confident that content is a match based on audio and visual signals"; materially edited content (meme, new voiceover, remix) is not replaced. (c) Copies get a label; accounts that repeatedly repost others' content become ineligible for recommendations. | Documents **content-matching on audio/visual signals** for originality and a **"no visible watermarks"** criterion. Does not mention invisible markers, metadata or creator-supplied signals for ranking. "Visible" watermarks only; low-amplitude invisible marks are not addressed either way. Evidence label: Official platform statement. |
| WM-001 | Video Seal: Open and Efficient Video Watermarking | Pierre Fernandez + 3 co-authors (affiliations not read from the pages opened) | arXiv v1 submitted 2024-12-12 | https://arxiv.org/abs/2412.09492 (PDF read via https://arxiv.org/pdf/2412.09492) | YES (abstract page + full PDF text) | Neural embedder/extractor, 96-bit payload, 256x256 processing with up/down-scaling, temporal watermark propagation (k=4), trained with augmentations incl. H.264. SA-V video averages (bit accuracy / log10 p): identity 0.99 / -26.8; compression 0.85 / -15.7; geometric 0.85 / -17.0; combined 0.73 / -8.1. Imperceptibility on 5-s SA-V clips: PSNR 48.02 dB, SSIM 0.998, VMAF 93.77. Authors state video imperceptibility is not fully captured by these metrics and that artifacts "may be annoying to the human eye" even at very high PSNR/SSIM/VMAF. Code/models released "under permissive licenses" (paper wording). | Peer-review status not checked (arXiv preprint). Numbers are averages over many transformations/strengths on SA-V — **not comparable** to EXP-001 (48 vs 96 bits, different transforms, source, and aggregation). On pure compression, CIN (0.90) and TrustMark (0.87) beat Video Seal (0.85) in the same table; its advantage is geometric/combined. Repository LICENSE file and weights terms **not opened**; nothing installed or run. Evidence label: Preprint (published method + self-reported results). |
| WM-002 | Pixel Seal: Adversarial-only training for invisible image and video watermarking | Tomáš Souček + 7 co-authors | arXiv submitted 2025-12-18 | https://arxiv.org/abs/2512.16874 | YES (abstract page only; PDF NOT read) | Abstract: argues proxy perceptual losses (MSE/LPIPS) fail to mimic human perception and cause visible artifacts; proposes adversarial-only training and a three-stage schedule; adapts to video via temporal watermark pooling; claims state of the art for image and video watermarking. | Only the abstract was read: no numbers, no codec-specific results verified (an earlier search snippet claiming H.264/HEVC are harder is NOT confirmed). Preprint, claims self-reported. Relevance: supports treating PSNR/LPIPS as weak imperceptibility evidence (consistent with WM-001). |
