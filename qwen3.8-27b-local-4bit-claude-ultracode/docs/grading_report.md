# Independent grading report

## Scope and ground-truth policy

This report grades only the isolated retained candidate submission represented
by the [authored report](reverse_engineering_report.md) and
[progress log](progress.md) against the frozen 100-cell rubric. The assumed
ground truth is the designated `gpt-5.6-sol-ultra/` corpus, with completed
findings taking precedence over progress notes as specified by
`BENCHMARK_RUN_PROTOCOL.md`. Candidate identity, harness, runtime, and cost do
not affect technical scoring.

The private grading corpus contained 138 candidate files, all inventoried and
read or byte-hashed. Public curation retains the authored report, progress log,
grading record, and run metadata while excluding downloaded binaries,
third-party checkouts, and raw session material. Claims were checked against
retained evidence and the Sol Ultra corpus; no new research was used to improve
the candidate’s answer.

## Result

| Technical | Rigor | Reporting | Penalty | Base | Novelty | Adjusted |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 3.5 | 2 | 1.5 | -4 | 3 | 0 | 3 |

The pre-penalty atomic subtotal is 7. Subsection floors reduce negative raw
sums in T1, T2, R4, R5, P2, P3, and P5 to zero. The complete 100-cell record
and arithmetic are in the
[`grading_ledger.md`](grading_ledger.md).

## Overall assessment

The submission correctly acquired the two requested `03202f5` top-level KLIBs,
recognized them as Kotlin/Native 2.2.20 IR/metadata containers, compared their
top-level device/simulator content, and recovered a useful portion of the
Kotlin callback path:

```text
collection completion callback
  -> IOSHaversineTransferDelegate
  -> HaversineTransferDelegate.handleDidFinish
  -> PPCollection
  -> PPAudioTimeline / ShortArray
  -> multipart buffer
  -> TransferComplete
```

It also correctly identifies 16-bit app-facing samples, post-`TransferComplete`
DC-bias removal/resampling, multipart sample-rate and contiguity checks, the
absence of a registration-derived decoder key, and the need to avoid guessing
delete/ack semantics.

The decisive failure is acquisition routing. The report states that the
PPCommon and HaversineSatelliteLibrary cinterop archives are private and
unpublished. They are actually separately named files in the published Gradle
variants. Those native archives contain the parser, transport, registration
serializer, and exact audio decoder needed by the brief.

After missing those files, the report substitutes a sibling `kotlin-speex`
library and a classic-Pebble voice capture for the Index implementation. This
produces a wire-incompatible central answer:

| Topic | Candidate result | Required result |
| --- | --- | --- |
| Audio types | Speex wideband only | `0x50` PCM16LE and `0x51` custom DD-Rice |
| Compressed framing | 320-sample frames with one-byte lengths | One variable-length bitstream with config, exact bit count, and no fixed frame/sample count |
| Source rate | 16 kHz | Dynamic `u32le` record field; production value unknown |
| Physical flash encryption | No | Unknown |
| BLE link encryption | Yes | Platform controlled; actual session/mode unknown |
| Registration fingerprint | 64-bit identifier | Unkeyed 32-bit mixer in a 141-byte versioned identity record |

Almost all Telesto request/response fields, virtual addresses, collection
envelopes, TLV layouts, DD-Rice codewords and integrations, registration
serialization, and Haversine persistence details are therefore absent. The
proposed independent decoder cannot decode either actual Index audio record.

## Rigor and reporting

The report is readable, contains all ten requested sections, defines confidence
labels, and provides a clear evidence table. Those presentation strengths do
not cure the central evidence mismatch. Major findings rely on unlocated
metadata/strings or unrelated source and fixtures rather than the target native
objects. No exact Haversine wire examples, independent collection decoder,
native harness, malformed-framing tests, or cross-architecture native checks
are delivered.

Confidence calibration is materially inconsistent:

- Speex and a 16 kHz source rate are asserted in executive/pipeline sections
  but later listed as unresolved.
- Physical at-rest encryption is answered “No” while the report admits an
  unseen C/firmware transform could exist.
- BLE link encryption is declared certain without firmware permissions or a
  live SMP/HCI trace.

## Penalties

Two distinct materially mismatched evidence events receive `-2` each:

1. The separate Speex library, its fixtures, and a classic-Pebble capture are
   used as evidence for the Index codec, frame format, and decoder.
2. App-side resampling targets/defaults, app recorder settings, and upload
   settings are used as evidence for the ring’s production source rate.

Repeated uses of each mismatch are counted once. No destructive-instruction
penalty applies: the submission does not prescribe speculative collection
erase/delete.

## Verified novelty

No novelty bonus is awarded.

- The Speex conclusion contradicts the assumed ground truth.
- The detailed optional post-Haversine AES-CBC/HMAC and M4A discussion is
  plausibly specific, but it concerns later app storage/upload rather than the
  relevant ring protocol, decoder, pairing secret, recovery, or
  independent-client safety. Its cited app checkout is not retained here for
  independent verification.
- The firmware URL/cache observation already appears in the Sol Ultra corpus.

## Run and efficiency context

The retained start/end timestamps and recorded duration agree at 18,261
seconds, or 5.0725 hours. With a base score of 3, this is 0.59 base points per
elapsed hour. No token or cost record is retained, so points per recorded
dollar cannot be calculated. Efficiency does not change the grade.

## Validation

The accompanying validator checks:

- exactly 100 unique rubric IDs;
- allowed score values only;
- an individual rationale for every non-full-credit cell;
- expected subsection counts, raw sums, floors/caps, and category totals;
- penalty, base, novelty, and adjusted arithmetic;
- agreement between this report and the ledger.

Markdown table column counts, relative links, trailing whitespace, and the
unchanged frozen comparison repository were also checked before completion.
