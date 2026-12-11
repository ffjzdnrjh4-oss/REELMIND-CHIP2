# Trusted Skills, Tools, Models, and Research Infrastructure

**Registry date:** 2026-12-11  
**Status convention:** "Reviewed" means source/description/license information was checked for this registry entry. It does not mean installed, security-certified, benchmarked on REELMIND data, or approved for production.

## A. Upstream Agent Skills and methodologies

| Resource | Canonical source | What we adopt | License / handling | Decision |
|---|---|---|---|---|
| Agent Skills standard | https://github.com/agentskills/agentskills | Folder format, progressive disclosure, modular references and scripts | Spec/docs have separate licensing; use as a format reference | Adopt structure |
| Anthropic public Skills | https://github.com/anthropics/skills | Official Skill Creator workflow: define intent, draft, test prompts, evaluate, iterate | Do not wholesale-copy skills; inspect individual folder notices/licenses before reuse | Use as design/evaluation reference |
| Superpowers | https://github.com/obra/superpowers | Planning, test-driven development, systematic debugging, verification discipline | MIT; adapted project procedures are written in our own words; attribution/source retained | Adopt selected methods, not the entire framework |
| Official MCP Builder Skill | https://github.com/anthropics/skills/tree/main/skills/mcp-builder | MCP tool design guidance when REELMIND actually needs a custom connector/server | Reference only; not needed for current local marker prototype | Defer |

The project adapts selected methods into its own Skills and does not claim to have installed or run the upstream plugins. Upstream Skill text is not copied wholesale. Re-check upstream versions before future updates.

## B. Recommendation and retrieval libraries

| Tool | Canonical source | Fit | License/status | Decision |
|---|---|---|---|---|
| TorchRec | https://github.com/meta-pytorch/torchrec | PyTorch domain library for recommendation systems, embeddings and large sparse models | BSD-3-Clause; active large codebase | Preferred advanced PyTorch recommender reference |
| Transformers4Rec | https://github.com/NVIDIA-Merlin/Transformers4Rec | Sequential and session-based recommendation | Apache-2.0 as displayed on repository | Candidate for sequence-model experiments |
| FAISS | https://github.com/facebookresearch/faiss | Vector similarity search and approximate nearest-neighbour retrieval | Verify current license, build and GPU/CPU support before pinning | Candidate when vector retrieval is required |
| RecBole | https://github.com/RUCAIBox/RecBole | Broad reproducible recommender baselines | Audit current maintenance, version compatibility and license before adoption | Research candidate, not default dependency |

## C. Video and multimodal libraries

| Tool | Canonical source | Role | License/status | Decision |
|---|---|---|---|---|
| FFmpeg | https://ffmpeg.org/ ; https://github.com/FFmpeg/FFmpeg | Decode, encode, remux, inspect streams and transformations | LGPL/GPL depends on build configuration and enabled components | Essential candidate; audit exact binary/build |
| OpenCV | https://github.com/opencv/opencv | Frame processing, image operations and computer-vision primitives | Apache-2.0 for current project versions; verify exact version | Core candidate |
| PySceneDetect | https://github.com/Breakthrough/PySceneDetect | Scene/shot boundary detection | BSD-3-Clause | Core candidate |
| PaddleOCR | https://github.com/PaddlePaddle/PaddleOCR | OCR and document/image text extraction | Apache-2.0 repository; model-specific terms still checked | Strong OCR candidate |
| Tesseract | https://github.com/tesseract-ocr/tesseract | OCR engine and baseline comparison | Apache-2.0 | Alternative / benchmark baseline |
| Whisper | https://github.com/openai/whisper | Speech recognition and timestamped transcription | MIT code license; check model/data terms and runtime constraints | ASR candidate |
| librosa | https://github.com/librosa/librosa | Audio signal analysis | ISC | Audio feature candidate |
| MMAction2 | https://github.com/open-mmlab/mmaction2 | Video action understanding research toolbox | Apache-2.0; substantial PyTorch/OpenMMLab dependency stack | Advanced optional research tool |

## D. Statistics, experiment tracking, and data lineage

| Tool | Canonical source | Role | License/status | Decision |
|---|---|---|---|---|
| SciPy | https://github.com/scipy/scipy | Statistical tests, numerical methods and signal processing | Verify package version and dependency compatibility | Core numerical stack |
| statsmodels | https://github.com/statsmodels/statsmodels | Statistical estimation, regression, time-series methods | Verify current package license/version before pinning | Core analysis candidate |
| scikit-learn | https://github.com/scikit-learn/scikit-learn | Baselines, preprocessing, metrics and model evaluation | BSD-3-Clause | Core baseline candidate |
| DoWhy | https://github.com/py-why/dowhy | Explicit causal assumptions, effect estimation and refutation | MIT | Recommended when causal graphs/refutation are needed |
| MLflow | https://github.com/mlflow/mlflow | Experiment tracking, model evaluation, registry and observability | Apache-2.0 | Add when experiment/model volume justifies it |
| DVC | https://github.com/treeverse/dvc | Dataset/artifact versioning and reproducible pipelines | Apache-2.0 | Add when dataset/artifact lineage needs it |

## E. Engineering and security utilities

| Tool | Canonical source | Role | Decision |
|---|---|---|---|
| pytest | https://github.com/pytest-dev/pytest | Unit/integration tests | Preferred Python test runner |
| Ruff | https://github.com/astral-sh/ruff | Linting and formatting | Preferred fast lint/format candidate |
| mypy | https://github.com/python/mypy | Static type checking | Use for typed interfaces |
| pip-audit | https://github.com/pypa/pip-audit | Python dependency vulnerability audit | Run on pinned environments |
| OSV-Scanner | https://github.com/google/osv-scanner | Dependency and supply-chain vulnerability scanning | Add to CI when code/dependencies exist |
| pre-commit | https://github.com/pre-commit/pre-commit | Repeatable local quality hooks | Candidate for contributor workflow |

## F. Initial stack policy
Do not install everything. Start with a small, task-justified environment. Likely first local pipeline: Python, FFmpeg/ffprobe, OpenCV, PySceneDetect, one OCR engine, one ASR engine, NumPy/SciPy, pandas, scikit-learn, pytest, Ruff. Add Torch/PyTorch models only once a labelled task and compute budget are defined. Add TorchRec, FAISS, Transformers4Rec, DoWhy, MLflow, DVC, or MMAction2 only when a specific milestone needs them.

## G. Mandatory adoption checklist
For every tool/model/dataset/Skill:
1. Verify canonical source and maintainer.
2. Verify current release/commit and maintenance status.
3. Verify license for code, weights, datasets, and bundled assets separately.
4. Inspect dependency tree and known advisories.
5. Check platform, Python, CUDA, OS, hardware and model-size compatibility.
6. Check data terms, privacy, and redistribution permissions.
7. Pin version/commit and record the decision.
8. Test on a small synthetic or cleared fixture.
9. State whether it is merely researched, installed, or validated on project data.

A high star count is only a popularity signal; it is not proof of correctness, safety, reproducibility, or suitability.
