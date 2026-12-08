# MX-03 | Assisted preparation, source preparation

8 December 2026. D238/D243/D244 existing authority only. CI55 run 48040991069 remains pinned to bf6ce54547077ce36f30f520b30dbfd81a0845c0 and application tree fe8166846d938c4297a4009c9bdaaccc77f524db. The newer source is outside that result. No new acceptance or CI request.

## Implemented bounded behaviour

Optional unchecked assisted-preparation control on the shared dispatch workbench. Explicit opt-in; manual comparison and Prepare from demand retained. Input changes, entering dispatch routes, and explicit workspace/planning refresh can offer a read-only comparison. Queue deduplicates equal pending input keys and replaces older pending keys, debounces for 250 ms, waits behind the existing serial action gate and rechecks authorisation, route, visibility, inputs, resource/demand readiness and form validity at dispatch. Existing revision checks now also apply before sending preview after CSRF acquisition. Material transactions never enter the queue; unrelated actions cancel pending work. Access loss clears opt-in and pending work; leaving dispatch or hiding the document invalidates an in-flight assisted result; failed/unknown comparison stops assisted preparation. No automatic publication, custody acceptance, retry or changed server contract. Existing server validation remains authoritative. Opt-in instead of proposed default assisted mode is a conservative transitional choice pending integrated verification, not a change to original acceptance criteria.

## Evidence and holds

Full ui.js parsed in tool runtime; seven deterministic queue tests passed using the persisted test body and adapted assertion/scheduler harness, not Node file loading. Browser and Windows validation not run for this revision. Test source draft-queue.test.mjs is included in the existing browser CI script for the next compatible request. Integrated acceptance must verify actual preview request counts under rapid input/refresh, stale response/input/view/access cancellation, failed comparison no retry, explicit publication and unchanged server facts before approval, restart/idempotency and unserved demand for E5-05. No new score, data changes, dependency, provider, expenditure or unattended material writes. Remaining MX-02 acceptance requires CI55 consumption and affected latest-tree regression where needed.

## Integrated verification prepared

CI55 consumed; E3 complete at tested revision. CI56 exact newer source fef7479f5b9aae7cda43e3df4cd905f769958e5a / application subtree cbf6d72f6bacee9eb1936d400151c9faae2936c3 tests real read-only preview coalescing across rapid input changes, delayed stale response suppression, explicit refresh, view departure, synthetic 503 and 403 stop/no replay, reauthorised recovery, planning record parity and retained manual explicit approval. Controller parsed in adapted JS isolate with imports stripped/wrapped; browser execution remains pending. E5-05 full assisted restart/idempotency/unserved independent oracle remains separate. No new source-only credit.

## CI56 portability failure and correction

[CI56 failure receipt](../continuation/BROWSER_CI_56_RESULT.json): compile, application syntax and 15 existing contract cases passed; new queue test failed extracting LF-only source marker before browser execution. Exact exception reproduced with CRLF conversion of committed UI source; actual runner file bytes not independently logged. Correction is test-only: match complete marker lines across LF/CRLF, reject missing, duplicate and reversed markers. Both newline variants run all seven queue cases and marker checks successfully in adapted JS runtime. CI57 requests unchanged product source and original integrated regression scope. No new acceptance; E5-04/E5-05 remain held.
