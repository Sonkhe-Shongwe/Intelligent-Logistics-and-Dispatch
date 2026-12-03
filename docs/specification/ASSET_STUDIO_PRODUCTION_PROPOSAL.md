# LaPioché Asset Studio | production workflow proposal v0.1

**Status: APPROVED FOR BOUNDED WORKFLOW AND OFFLINE PROCESSOR UNDER D-180, 3 December 2026.** Historical proposal follows; see approval and implementation record below. Preparation authorised by the owner's continuation request; not authority to generate, execute software, install, create a Project, provision services, publish asset binaries or advance M1. Parent snapshot: `638b323d14e0730701c7c431d0892d1f78d7c9b9`. This is a subordinate workflow proposal for the existing [visual specification](VISUAL_AND_SYNTHETIC_ASSETS.md), D-103, D-139 and D-179. Original P0.16/G18-04 acceptance, R0, rights and synthetic-only requirements remain binding; [live state](../../CONTINUATION_STATE.json) routes execution and [scorecard](../PROJECT_STATUS_CURRENT.md) owns acceptance.

## 1. Problem and evidence

The goal is realistic distinct fictional employees and fleet imagery, with local prebuilt assets, not a runtime generation service. The historical illustrative 667-asset population was superseded by D-181's 143-asset planning target (80 portraits, 16 reusable vehicle-model images, 12 facilities, 20 products, 15 brand assets). Neither full-scale generation nor production implementation is authorised. The present sample remains exactly 12 portraits and four fleet classes. The previous workflow conflated visual generation, technical processing and Git operations.

| Evidence at parent | Implication |
| --- | --- |
| [Initial hold](../engineering/m0/P0_16_D179_GENERATION_HOLD_2026-12-03.md) | Tool error; no output |
| [Retry02](../engineering/m0/P0_16_D179_RETRY02_RECEIPT_2026-12-03.json) | 1254x1254 4x4 sheet; 16 decoded candidates, insufficient full-size resolution |
| [Revised03](../engineering/m0/P0_16_D179_REVISED03_RECEIPT_2026-12-03.json) | Returned combined montage instead of requested isolated sheet; stop |
| [Isolated04](../engineering/m0/P0_16_D179_ISOLATED04_RECEIPT_2026-12-03.json) | Four portraits; 607x607 crops, eight technical variant passes, 125064 bytes; retrospective write-ahead deviation |
| [Isolated05](../engineering/m0/P0_16_D179_ISOLATED05_RECEIPT_2026-12-03.json) | First source four portraits/eight technical passes, 137962 bytes; two outputs vs one authorised, excluded output never reuse; owner acknowledged |
| [Isolated06](../engineering/m0/P0_16_D179_ISOLATED06_RECEIPT_2026-12-03.json) | Non-start, no output, no retry |

Receipts report eight conforming candidates and sixteen private variants (263026 bytes total), not approved imagery. These are historical recorded measurements, not independently rerun in this documentation task. Original chat attachments/private derivatives must be recovered and rehashed before actual publication; access across conversations is not guaranteed. No final rights, cross-sheet visual distinctness, browser loading or fallback proof. P0.16 PARTIAL, 0 points; P0 15/20 (75%). Do not regenerate passing subjects merely for uniformity. Preserve every prior receipt, including errors and the excluded image.

## 2. Current official-source research

Sources accessed 3 December 2026; platform documentation is not a runtime entitlement or quality proof.

| Source | Supported finding and limitation |
| --- | --- |
| [Images in ChatGPT](https://help.openai.com/en/articles/11084440-images-in-chatgpt) | Image creation, aspect ratio controls, editing, normal save/download, optional saved references and Images with thinking on Plus. Limits vary by plan; exact native pixel output, remaining allowance, fixed daily capacity and layout compliance not guaranteed. |
| [Projects in ChatGPT](https://help.openai.com/en/articles/10169521-projects-in-chatgpt) | Group chats, reference files and instructions; image generation supported. A dedicated Project is optional organisation, not a new allowance or proof of isolation. Owner can use fresh individual chats instead. |
| [ChatGPT Plus](https://help.openai.com/en/articles/6950777-what-is-chatgpt-plus) | Included image functionality subject to varying limits; separate API billing. No inference of free API or unlimited generation. |
| [OpenAI Terms of Use](https://openai.com/policies/terms-of-use/) (published 1 January 2026) | Output ownership as between user and OpenAI, subject to applicable law; outputs may be non-unique, third-party rights and appropriate review remain relevant. No automated/programmatic extraction or circumvention of restrictions. Not a redistribution clearance or exclusivity guarantee. |

Primary candidate: ChatGPT's supported interactive Images interface under the existing included allowance. No new account, credits, plan upgrade, paid API, provider, browser scraping, undocumented endpoints, unattended harvesting or limit circumvention. Manually save output using supported UI; automate processing of already saved files only. Existing subscription is baseline, R0 means no additional expenditure, not zero electricity/data or unlimited usage. Do not predict quota or completion date. No new ChatGPT Project or custom GPT is required to prove this workflow.

## 3. Separation of responsibilities

- Engineering chat/GitHub: canonical manifest, approved batch scope, review decisions, checkpoint and acceptance; do not request image generation as a side effect of a generic continuation.
- Dedicated image-only chat: one focused visual prompt per requested output, no repository, coding or mixed montage instructions. Use new chat when context conflicts. Optional Images with thinking or aspect ratio selector if available. No independent parallel requests. A fresh chat is not a quota bypass.
- Owner/manual supported interface: save original files to a private local intake folder; record source chat/output identifiers when available. Transfer through ordinary upload or owner-local processing. No assumption that chat files are durable, locally mounted or accessible to another chat.
- Offline processing utility (proposed): read approved manifest and files; crop, validate, optimise, screen duplicates, create preview/report; no network access or generator integration. Candidate implementation Python standard library plus Pillow, optional perceptual screening only when justified. Verify version/licence and existing availability before execution; no new installations assumed. Keep scope small, not a production subsystem.
- Review: AI-assisted and owner visual review at actual crop size; explicit synthetic labels, correct role/class, no obvious repeated identity, misleading geometry, artefacts, logos, real plates or third-party rights concerns. Similarity screening is not identity recognition or proof of uniqueness. Final review before publication.
- GitHub: publish reviewed optimised sample only, manifest and test evidence with non-force verified HEAD; private originals and rejected images stay outside Git. Runtime reads local assets, not remote image generation. No production integration or M1.

## 4. Visual standards and native-resolution constraints

Precision (D-139) remains a preference, not final brand selection. Portraits: realistic fictional adults, varied appearances, consistent neutral light-grey background, soft lighting, head and shoulders, generous crop margin, navy role-appropriate clothing and PPE where appropriate. No real-person references, names in image, text, trademarks or watermarks. Avoid repetitive likenesses. A style reference may convey framing/lighting only; do not request copying a face. Vehicles: one generic accurate vehicle per class, consistent three-quarter angle, neutral background, proposed navy/white/blue livery, full vehicle within frame, no manufacturer-like emblems, actual plates or readable third-party marks. Exact fictional fleet IDs and approved wordmark may be applied as controlled overlays after review, not invented brand lock.

Existing sample targets unchanged:

| Type | Full WebP | Thumbnail WebP |
| --- | --- | --- |
| Portrait | 512x512, <=80000 bytes | 128x128, <=16000 bytes |
| Vehicle | 960x640, <=200000 bytes | 320x213, <=40000 bytes |

Aggregate maximum 2112000 bytes for 32 derivatives of the 16 subjects, originals excluded. No upscaling to satisfy a target; crop and downsample only. Vehicle landscape ratio 3:2; preserve complete silhouette and avoid distortion. Reject insufficient native resolution or quality rather than silently relaxing targets. Determine actual grid boundaries; verify margin and no neighbouring content, never assume nominal dimensions. For equal square cells with 10 pixels trimmed per edge: minimum source side for a 512px crop is n*(512+20): 1064 for 2x2, 1596 for 3x3, 2128 for 4x4. 1254 observed source gives 607px at n=2, 398px at n=3, 293px at n=4 under this margin assumption. Higher resolutions are hypotheses, not capabilities established in ChatGPT. Keep 2x2 as baseline; defer larger-grid/extra-subject experiments until explicitly approved, not part of D-179 completion. 450 portraits would require at least 113 successful 2x2 sheets (or 50 successful 3x3 sheets only if later proven), excluding rejections; this is arithmetic, not measured throughput.

## 5. Proposed completion batch AS-P016-B01

**Approved under D-180, conditional and not activated.** One bounded batch, existing eight candidates retained. Exactly five planned outputs/maximum five generation submissions, one at a time, no automatic retries or substitutions. Maximum eight new subject candidates; no additional subjects or experimental variants. One operation can be active at a time. All original D-179 requirements remain. No use of excluded isolated05 output. Recover existing originals before relying on them. Missing originals block their publication; fresh replacement needs separate explicit authority.

| Slot | Target IDs | Layout |
| --- | --- | --- |
| O01 | P016-P09–P12 | One square 2x2 portrait sheet: dispatch, administration, management, finance |
| O02 | P016-V01 | One landscape articulated tractor/trailer |
| O03 | P016-V02 | One landscape medium rigid delivery truck |
| O04 | P016-V03 | One landscape cargo van |
| O05 | P016-V04 | One landscape utility pickup |

Example O01 prompt (ready after authority, visual-only):

> Create exactly one square 2x2 contact sheet of four distinct fictional adult logistics office professionals. Top left dispatch planner; top right administrator; bottom left manager; bottom right finance analyst. Four separate evenly sized cells, one person centred per cell, head-and-shoulders professional studio portrait, consistent light-grey background, soft neutral lighting, varied appearances and navy role-appropriate office attire. Keep generous crop margins so each cell supports a clean 512x512 crop without enlargement. Highest available native square resolution. No vehicles, extra people, text, logo, watermark, or reference to previous collages. Return one image only.

Vehicle prompt template:

> Create exactly one landscape 3:2 photorealistic studio image of a fictional logistics [CLASS]. Show the entire vehicle in a consistent front three-quarter view, neutral light-grey background, restrained navy/white/blue livery, accurate generic [CLASS] geometry, generous framing and realistic lighting. No other vehicles, people, text, manufacturer emblems, actual plates, trademarks or watermarks. Highest available native resolution suitable for a 960x640 crop without enlargement. Return one image only.

Supply one class per prompt, not four combined. Initial generic vehicle livery is a candidate; final fictional branding and class review before acceptance. No image request is executed by this document.

## 6. Proposed governance amendment and recovery

Current isolated-operation rules remain until explicit approval. Proposed narrowly scoped amendment for B01: one verified Git write-ahead checkpoint recording owner authority, exact base HEAD, ordered slots, input manifest, cap of five submissions/outputs, R0 and no-retry boundaries; per-slot durable pre-send journal entry (unique slot, intended prompt, status ISSUED, timestamp, private path), then reconcile actual result/bytes before next slot. Durable owner-held journal and private originals are required if moving between chats. No reliance on an in-memory chat ledger alone. Keep enough evidence to resume without duplicate requests; if durable journal cannot be maintained, fall back to existing per-operation write-ahead, not a weaker procedure. Consolidated Git reconciliation after the batch or immediate hold. No repeated owner approval for each valid subsequent slot after explicit batch approval, but each generation remains an interactive supported request. No unattended generation or automatic extraction.

Stop immediately on non-start/error/unknown outcome, quota/cost prompt, excess output, layout or resolution failure, lost journal or originals, rights concern, concurrent repository changes, or unexpected scope. Inspect actual result and reconcile before any future request. Do not repeat an issued/unknown or consumed slot. Excess output excluded without reuse; owner review before continuing after any scope deviation. No implicit correction/retry allowance. If a slot passes technical checks, owner can continue next authorised slot within batch, but final review and publication still gated. Any new subject, higher-grid experiment, provider, retry, quota purchase, installation, new account or M1 requires separate applicable authority. This is a proposed amendment to workflow granularity only, not reduction of evidence/acceptance.

## 7. Proposed minimal processing contract

Inputs: approved sample plan, batch slot manifest, manually saved source images, private intake/output folder, source provenance and review state. Reject missing/unknown IDs, absolute/escaping paths, duplicate IDs, unsupported or corrupt content, insufficient crop, unbounded file size, hash mismatch and unexpected source count; no overwrite of originals. Bounded image decode and safe paths; no network, shell from manifests, credential inputs or executable imports from intake. Preserve source bytes and SHA256, crop coordinates and actual dimensions. Encode WebP, use deterministic resizing settings, decode derivatives, verify exact dimensions, MIME, SHA256 and byte limits. Use sensible quality adjustment bounded by visual acceptability; hold if quality or budget fails. Screen identical hashes and optionally perceptual similarity with manual distinctness review, not biometrics. Manifest uses the existing required completed fields in [sample plan](../../proofs/m0/synthetic-assets/sample-plan.json): stable asset/entity IDs, type, synthetic flag, review state, method/version or UNKNOWN, prompt reference, source SHA256, rights basis and variants with relative URI, hash, width, height, MIME and bytes. Add source-to-crop linkage and batch/slot; do not invent seed or tool version. No published URI for private or rejected assets.

Suggested state machine per slot: PLANNED -> ISSUED -> RECEIVED -> TECHNICAL_PASS or HELD; then REVIEWED -> APPROVED -> PUBLISHED after final gate; explicit UNKNOWN recovery. A technical pass does not imply approval. Idempotent local processing uses exact source hash and settings, skips verified completed derivatives, refuses conflicting bytes; stage output then validate before atomic manifest write. Preserve quarantined files separately. Tests to design: valid 2x2, invalid montage, short dimensions, malformed image, wrong aspect, duplicate/escaping ID/path, budget fail, corrupted output, interrupted/resumed processing, same-input reprocessing. First use existing recorded originals if available; no generation needed for processor tests. Actual utility, tests and execution not yet authorised or performed.

## 8. Acceptance and measurement

Retain G18-04: 16 distinct approved fictional subjects and 32 qualifying variants; real bytes and decoding, source provenance and manifest uniqueness/linkage, exact original size budgets, visual and rights review, actual browser proof of full and thumbnail loading/lazy loading, broken/missing/corrupt fallback (initials or class icon), accessible synthetic labels, safe paths, no runtime provider. Use a bounded static local fixture, not production app. Verify actual rendering and network/file evidence; merely writing HTML is not a pass. Final rights review includes applicable terms, source assets/marks and redistribution; any unknown or material rights conflict held. Publication of reviewed sample only under applicable existing authority. Final independent evidence review and earned score separately from source progress; P0.16 remains PARTIAL until original criteria pass.

Additional non-scoring scalability measurements: actual requested/returned/held/accepted outputs, layout compliance, native resolution, user interactions per successful asset, generation and processing elapsed time where observed, total bytes, review time and observed quota notices; record unknown rather than estimate as measured. No claim of dependable 667-asset throughput from five outputs. A repeatable processing utility and measured batch reliability are proposed readiness improvements, not new mandatory scoring gates or changes to P0.16 unless owner separately decides.

## 9. Decision and next dependency

Approve or amend the narrow Asset Studio workflow and B01 batch authority. Proposed immediate next work after explicit approval: prepare minimal offline processor/source and tests (no installation or execution unless explicitly authorised or already covered), recover existing two selected source sheets and verify their recorded hashes, establish durable intake/journal, verify included allowance and exact batch write-ahead, then interactive O01–O05 in order with stop conditions. Do not create a separate Project, regenerate images or implement M1 merely from acceptance of this proposal. If owner prefers existing manual method, retain original one-output approval route. No new account, spend, API, full population or phase advancement. ChatGPT remains preferred candidate; alternative providers deferred, not rejected on unmeasured assumptions.

**Exit status of this documentation task:** proposal only, no actual image, script, installation, account, CI, runtime or new acceptance evidence. Historical receipts retained. Exact remaining allowance, current original-byte access, workflow reliability, local/browser proof and final rights remain open.


## 10. D-180 approval and verified offline processing

Owner explicitly approved v0.1, bounded offline processor preparation and testing and B01 batch-level governance with durable per-slot journaling. Generation held until utility verified. [Decision](../DECISIONS.md#d-180--asset-studio-workflow-and-bounded-offline-processor-approved). [Actual processor receipt](../engineering/m0/P0_16_ASSET_STUDIO_PROCESSOR_RECEIPT_2026-12-03.json): initial 9/18 pass and 9 errors, corrected 18/18, two recovered original hashes match, sixteen private derivative hashes and byte counts match historical receipts (263026 bytes). Source and test Git blobs pinned. No new image or publication. No change to P0.16 original acceptance. Previous provisional statements above are historical where superseded by D-180. B01 remains unactivated: private owner-held workspace/journal, included allowance confirmation and verified batch write-ahead still required. No automatic retry or further authorisation per successful slot within exact approved batch. [Processor instructions](../../proofs/m0/synthetic-assets/ASSET_STUDIO_README.md).


## 11. D-181 reduced visual population

The [approved visual direction](VISUAL_AND_SYNTHETIC_ASSETS.md) reduces the future image workload without reducing the 450-employee/150-powered-asset operational scenario candidate. Minimum successful request arithmetic is now 83 (20 portrait sheets, 16 model images, 12 facilities, 20 products, 15 branding), not a quota or throughput guarantee. Preserve the existing processor, exact P0.16 sample, B01 journal, all source/rights/loading gates and original excluded output. One approved vehicle model image can serve multiple compatible fleet records; employee faces remain individual. No full population generation, new account, paid service or M1 authority. O01 provenance/count/allowance remains pending and O02 not issued. Historical estimates above remain historical.
