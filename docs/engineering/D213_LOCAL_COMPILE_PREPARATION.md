# D213 | Narrow archive correction

Basis f5f78bbee435120ac75b5062c91033f72e80c295. Owner explicitly approved the bounded proposal in [D212 diagnostic](D212_SOURCE_BYTES_DIAGNOSTIC_2026-12-05.json). D211/D212 consumed; no replay.

Source changes: successor identifiers and unique stage/marker, exact git archive command adds -c core.autocrlf=false -c core.eol=lf, exact raw Git blob comparison still mandatory with relative name on mismatch. D212 outer isolation unchanged except successor identifiers and script pin. No recovery application or dependency source modifications. Script reverse comparison to D212 passed. Fresh independent disposable Linux Git 2.47.3 test with LF C#/JSON/PowerShell/HTML/Unicode, CRLF, mixed endings, binary and no newline: baseline 4/9 exact, corrected 9/9, persistent config unchanged. Not target-machine or PowerShell parser execution. No automatic third attempt: this is an explicitly approved unique successor after confirmed diagnosis and method review.

Before issue independently verify exact source tree, script/template, 22 recovery pins, prior consumed operation, references, no active main workflow, original audit/restore/publish and limits. No compile, runtime or physical proof yet. Strict R0.
