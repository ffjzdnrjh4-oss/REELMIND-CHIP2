# Uploaded Research Review — Batch 2

Review date: 2026-12-11. Four PDFs received; three unique new works. LIGE-GR (arXiv:2609.18148v2) is a duplicate of UP-003 from batch 1 and is not counted again.

## Intake and deduplication

| Uploaded file | Identification | Decision |
|---|---|---|
| 260918148v2_261210_171336.pdf | LIGE-GR, arXiv:2609.18148v2 | Duplicate of UP-003 |
| 251114881v5_261210_171702.pdf | SilverTorch, arXiv:2511.14881v5 | New: UP-010 |
| 251103155v3_261210_171711.pdf | Understanding the Core / GAMER, arXiv:2511.03155v3 | New: UP-011 |
| 260900986v1_261210_171723.pdf | TGR Technical Report, arXiv:2609.00986v1 | New: UP-012 |

## UP-010 — SilverTorch: A Unified Model-based System to Democratize Large-Scale Recommendation on GPUs

- Authors/organization: Bi Xue et al.; Meta Platforms.
- PDF metadata: arXiv:2511.14881v5, 8 May 2026; ACM SIGIR '26; DOI 10.1145/3805712.3809755.
- Sources: https://arxiv.org/abs/2511.14881 ; https://doi.org/10.1145/3805712.3809755
- Problem: Industrial recommenders cannot score every item online. Traditional ANN retrieval and feature filtering are separate services, adding orchestration, data movement, versioning and cost overhead.
- Method: SilverTorch unifies serving components as PyTorch model layers. It introduces a GPU Bloom index for feature filtering, a fused Int8 ANN kernel, an OverArch learned scoring layer to re-rank retrieved candidates beyond dot-product similarity, and a multi-task Value Model that aggregates predictions such as likes, shares and comments.
- Reported results: On industry-scale datasets containing 10 million and 80 million items, the paper reports up to 23.7× throughput over compared baselines, 13.35× cost efficiency relative to a CPU solution, and recall improvement above 5.6% for the described retrieval extensions.
- Relationship to batch 1: Complements NEXT (UP-009) and MuSeR (UP-004). NEXT emphasizes semantic video understanding and intent reasoning; MuSeR models long-history multi-interest representations; SilverTorch focuses on efficient ANN retrieval and filtering infrastructure. These are adjacent layers, not duplicates.
- REELMIND relevance: Explains why retrieval and filtering must be distinguished from later ranking. It motivates separate hypotheses for candidate generation, eligibility filtering and ranking rather than assuming a single marker controls distribution. Potentially useful for a future local vector-search prototype.
- Limitations: This is a serving-infrastructure paper, not Instagram Reels content understanding or hidden metadata research. It does not show that Instagram uses this exact stack or that creators can control retrieval.
- Evidence: The system and results are reported by the authors. Instagram-specific use is unknown; hidden-marker influence is unsupported.

## UP-011 — Understanding the Core: Generative Temporal-Hierarchical Behavior Modeling for Recommendation (GAMER)

- Authors/affiliations: Zhefan Wang, Siyu Gu, Guokai Yan, Jinbei Yu, Jingyan Chen, Yunhe Guo, Peng Jiang and Min Zhang; Tsinghua University and Kuaishou Technology.
- PDF metadata: arXiv:2511.03155v3, 7 Dec 2026.
- Sources: https://arxiv.org/abs/2511.03155 ; code/data link printed in PDF: https://github.com/wzf2000/GAMER
- Problem: User histories contain many shallow events (exposure, play, click) but fewer deep/core events (for example conversion). Core-only training makes histories sparse; treating all shallow events equally can dilute the primary objective.
- Method: GAMER builds Temporal-Hierarchical Behavior Sequences. Each local user-item chain is consolidated to its deepest observed state and timestamp; these states are serialized chronologically. Temporal-Hierarchical Attention conditions sequence modelling on behavior depth. One decoder-only backbone supports core-behavior item retrieval, behavior-conditioned item generation and user-response prediction.
- Dataset/results: The authors introduce ShortVideoAD, a sessionized short-video advertising benchmark with explicit behavior hierarchy and semantic item IDs, and also evaluate on public datasets. On ShortVideoAD core-behavior retrieval with semantic IDs, the abstract reports relative gains of 22.13% HR@10 and 33.73% NDCG@10 over MBGen. The paper also reports an online A/B test in a production advertising system serving hundreds of millions of users: +2.107% conversions and +2.189% advertising spend versus control on the traffic where the model was applied.
- Relationship to batch 1: Conceptual overlap with MuSeR (UP-004) and RECAP (UP-008) in user-history modelling, but not duplicate. MuSeR uses hierarchical temporal compression and multi-query interests; RECAP maintains a compact semantic profile updated from feedback; GAMER explicitly encodes engagement depth in chronological consolidated user-item chains. It also complements Retentive Relevance (UP-005) and Mend the Measurement Gap (UP-006): shallow engagement, deeper intent and longer-term outcomes are not interchangeable.
- REELMIND relevance: Design analytics so exposures, plays, clicks, shares, follows, profile visits and downstream conversions remain distinct where observable. Define the primary outcome before evaluating variants; preserve event order and progression rather than relying on one snapshot metric.
- Limitations: The online result is from an advertising/conversion system, not organic Instagram Reels distribution. ShortVideoAD is an advertising benchmark; its task and behavior hierarchy are not equivalent to creator reach. Results are specific to the authors' baselines and protocol. They do not show that a content marker causes recommendation changes.
- Evidence: Method, dataset and results as reported by authors. Transfer to organic Instagram Reels is unknown; creator-controlled hidden payload is unsupported.

## UP-012 — TGR: Advancing Industrial Recommendation from Generative-Paradigm Ranking toward Unified Generation and Reasoning

- Organization: TGR Team; Tencent Platform and Content Group, according to the report.
- PDF metadata: arXiv:2609.00986v1, 1 Sep 2026; 50-page technical report.
- Source: https://arxiv.org/abs/2609.00986
- Scope: An industrial recommendation framework described across Tencent news, video and web-novel surfaces. Three coupled tracks:
  1. TGR-GenRank / CCFormer: unified feature tokenization and Transformer ranking, cross-field attention and hierarchical sequence compression, retaining per-item multi-task scores for deployment compatibility.
  2. TGR-GenRec: BARGE adapts next-token semantic-ID generation to item retrieval; HiGR generates a whole recommendation slate with coarse-to-fine planning and listwise multi-objective alignment.
  3. TGR-Reason: offline reasoning-derived semantic-ID reason tokens are injected as hierarchy-aligned prompts to condition online generation without a full online reasoning rollout.
- Reported production results: The abstract reports outcomes across several Tencent scenarios, including CCFormer launches, BARGE retrieval-channel results, HiGR slate-generation results and TGR-Reason cold-start/online improvements. These are different tasks and metrics; they must not be merged into one universal lift.
- Relationship to batch 1: Directly overlaps with LIGE-GR (UP-003) on moving from itemwise ranking toward sequence/listwise optimization, but uses distinct components and a Tencent context. It broadens the landscape with CCFormer ranking, BARGE item generation, HiGR slate generation and latent reasoning tokens. It also relates conceptually to NEXT (UP-009) on semantic intent and to RECAP/GAMER on user histories.
- REELMIND relevance: Provides a system-level map of retrieval, ranking, item generation, slate generation and reasoning. Crucial distinction: semantic IDs and reason tokens in this report are learned/generated inside platform-side models. They are not arbitrary strings or payloads a creator can insert into a video.
- Limitations: Tencent technical report, not disclosure of Instagram implementation. Components address different surfaces, objectives and experiments. Production numbers are author-reported and do not transfer automatically to other platforms. The report does not test hidden text, steganographic payloads, video metadata markers or creator-side control.
- Evidence: Framework and results as described in the report. Instagram implementation is unknown; hidden-marker control is unsupported.

## Cross-batch comparison

| Topic | Earlier sources | New source | Relationship |
|---|---|---|---|
| Listwise / sequence recommendation | LIGE-GR (UP-003) | TGR (UP-012) | Strong paradigm overlap; distinct architecture and platform |
| Candidate retrieval and semantic matching | NEXT (UP-009), MuSeR (UP-004) | SilverTorch (UP-010) | Complementary layers: semantic/user representations versus retrieval serving |
| Long/multi-level behavior history | MuSeR (UP-004), RECAP (UP-008), Retentive Relevance (UP-005) | GAMER (UP-011) | Shared theme; GAMER uniquely emphasizes deepest behavior in chronological chains |
| Multimodal semantics and intent | NEXT (UP-009), multimodal interest paper (UP-007) | TGR (UP-012) | Related semantic/reasoning direction; platform-side architecture |
| Hidden creator-side marker | No earlier paper establishes it | None of these three papers tests it | Remains unproven |

## Updated corpus-level conclusions

1. The corpus now contains 12 unique works across two batches, not 13: LIGE-GR was re-uploaded and remains UP-003.
2. Recommendation is best modelled as layers: content/user representation; candidate retrieval and filtering; ranking/value estimation; listwise/slate decisions; feedback and longer-term outcomes. Exact stacks differ by platform and surface.
3. Viewer response should be represented as a hierarchy and time series, not a single engagement number. Shallow events, deeper intent and long-term return are not interchangeable.
4. Internal semantic IDs, latent reason tokens and model embeddings are not arbitrary creator-authored hidden strings. No supplied paper demonstrates that a creator-inserted payload is interpreted as an instruction by Instagram.
5. Practical REELMIND priority remains reproducible local content analysis and controlled experiments. Separate what is measurable in the file, what survives platform processing, what the platform may infer, and what demonstrably changes outcomes.

## Implementation consequences

- Extend the event schema with event type, event time, video ID, exposure context and outcome hierarchy.
- Keep exposure/reach, plays, watch duration, completion, skips, explicit engagement, profile actions, follows and downstream conversions separate where available.
- Represent retrieval/filtering, ranking, listwise selection and feedback as distinct stages in architecture notes.
- Do not implement reason tokens or semantic IDs as creator-side hidden payloads; in these papers they are internal learned/generated model representations.
- Use these papers as architecture and experimental-design references, not proof of the REELMIND marker hypothesis.
