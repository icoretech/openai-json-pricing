# OpenAI JSON Pricing

[OpenAI JSON Pricing](https://icoretech.github.io/openai-json-pricing/pricing.json)
is a public machine-readable OpenAI pricing catalog offered by iCoreTech, Inc.
It is generated from the official OpenAI pricing page and published as static
JSON for services that need automated pricing refreshes.

Prices are public API USD rates for reporting estimates. They do not measure a
subscription charge, provider invoice, or quota debit. Subscription statements
about long-context fees do not establish an API pricing cutoff or make API rates
zero.

## Canonical URL

[https://icoretech.github.io/openai-json-pricing/pricing.json](https://icoretech.github.io/openai-json-pricing/pricing.json)

## Catalog schema

The catalog uses `schema_version: 2`. Its root contains `generated_at`, `source`,
`source_url`, `models`, `models_count`, `tools`, and `tools_count`. The root
`generated_at` is the only generation timestamp; model records and rule provenance
do not repeat it. Read inventory counts from the catalog itself.

Models with generic token pricing include `context_pricing` with rule `version: 1`
and a `tiers` object. Its keys exactly match the model's importable token-price
tiers. Rules apply separately to each model and tier; there is no global cutoff.
Modality-specific, tool, and per-minute descriptors retain their own pricing
shapes and do not gain a generic token rule.

For example, this synthetic model's `context_pricing` value defines a standard
tier cutoff. The fingerprint illustrates the required format, not real source
evidence:

```json
{
  "version": 1,
  "tiers": {
    "standard": {
      "status": "known",
      "long_context_input_tokens_gt": 500000,
      "provenance": {
        "locator": "gpt-example-a/standard/context-note",
        "evidence_sha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
      }
    }
  }
}
```

Models may include `pricing_applicability` when a published rate needs an applicability rule. Its `version` is `1`, and `tiers` maps a raw price tier to a rule. Unsupported rules use `status: "unsupported"`, a bounded `reason`, and a `mode` of `skip` or `unavailable`. Effective rules use `status: "supported"`, `mode: "effective"`, a bounded `reason`, a source `timezone`, and optional `effective_at` and `effective_until` ISO-8601 timestamps. A null `effective_at` means the rule is active from the catalog generation boundary, while a null `effective_until` means it has no published upper bound. A rule is eligible when its lower bound is absent or at or before the request timestamp and its upper bound is absent or strictly after it. At an exact shared boundary, the rule with `effective_at` equal to that timestamp wins. `skip` omits the tier from generic snapshots, `unavailable` retains the tier as an explicitly unavailable reporting row, and `effective` lets consumers select the tier by timestamp. Consumers that do not understand `pricing_applicability` must skip the affected tier or report it unavailable, including legacy v1 consumers. Consumers must not substitute another tier when an unsupported mode is present.

For Specialized models, a Standard rule with `status: "unsupported"`, `mode: "unavailable"`, and reason `promotional_at_least_through_YYYY-MM-DD` records the minimum duration OpenAI publishes for that promotion. For example, `promotional_at_least_through_2026-12-31` means OpenAI guarantees the promotional price at least through December 31, 2026. The actual end and any successor rates are unspecified. The catalog retains the quoted prices in both context bands. Consumers should report this tier as unavailable for automatic estimation and must not use the date to switch tariffs. The Standard promotion covers individual models and every member of a group named in the pricing note. For example, the Healthcare offer covers all configurations listed in that group in the Standard table. Fast rates remain independent. [OpenAI Specialized models pricing](https://developers.openai.com/api/docs/pricing#specialized-models)

Each tier descriptor has exactly the fields for its status:

| Status | Fields besides `status` and `provenance` | Meaning |
| --- | --- | --- |
| `known` | `long_context_input_tokens_gt` | A positive integer cutoff: input at or below it uses the lower band; input strictly above it uses long-context pricing. |
| `uniform` | None | No numerical cutoff applies. This requires no `long_context` price row and no explicit source condition requiring a cutoff. |
| `unknown` | `reason`, `observed_rules` | Source evidence cannot establish a rule. Consumers must report the estimate as unavailable, not zero. |

The cutoff counts total input, including cached reads and cache writes exactly
once, before splitting input into components for their respective rates. Output
tokens do not count. For the example, 500000 input tokens use the lower band and
500001 use the long band. Do not add cached-token counters to an input total that
already includes them.

Unknown `reason` is `missing_source`, `unsupported_source`, or
`conflicting_source`. `observed_rules` is a sorted, deduplicated array of objects
with exactly `bucket` (`short_context` or `long_context`), `operator` (`lt`, `lte`,
`gt`, or `gte`), and `input_tokens`. Sort by bucket, operator, then token count.
Missing source evidence uses an empty array. Cutoffs and observed token counts
must be positive integers no greater than 9007199254740991; booleans, strings, and
fractional values are invalid. Extra rule fields are invalid.

Every rule's `provenance` contains exactly a nonblank `locator` of at most 256 UTF-8
bytes and an `evidence_sha256` of 64 lowercase hexadecimal characters. The locator
refers to the root `source_url`; the digest fingerprints normalized public source
evidence. Explicit API conditions in headings, tooltips, and scoped notes establish
cutoffs. Model names, advertised context windows, compaction limits, and subscription
announcements do not establish them.

`default` and `short_context`, when both present in a tier's prices, are aliases
with identical rates and availability. Tier aliases such as `fast` and `priority`
must agree in both prices and rule semantics before a consumer coalesces them.
An unavailable price row is distinct from an unknown applicability rule.

### Conditional token rates

For GPT-6.3 Astra, use the published Standard, Fast or Batch rates. Its long-context rates apply above 272,000 input tokens. Only use Ultrafast for models that list it. When a model has both `ultrafast_promotion` and `ultrafast_list`, select one by request time before choosing the context band. For GPT-6.2 Astra and Sol the list rate starts at 00:00 Pacific on March 1, 2027 (`2027-03-01T08:00:00Z`) and costs six times Standard. [OpenAI pricing](https://developers.openai.com/api/docs/pricing#text-tokens)

The catalog lists [discounted completion windows](https://developers.openai.com/api/docs/guides/background#use-discounted-completion-windows) for `gpt-6.3-astra`, `gpt-6.2-astra`, `gpt-6.2-sol`, `gpt-6.1-terra` and `gpt-6-luna`. For each window below, the key in `prices` has a matching entry in `pricing_applicability.tiers`.

| Catalog key | `background_options.completion_window` | Discount from Standard | `reason` |
| --- | --- | --- | --- |
| `background_2h` | `2h` | 30% | `standard_background_2h_30_percent_off` |
| `background_8h` | `8h` | 40% | `standard_background_8h_40_percent_off` |

Both windows require a Responses API request with `background: true`, the exact window above, and `stream` false or omitted. Processing must be Standard. Set `service_tier` to `"default"` or confirm that `"auto"` selected Standard. Do not send the catalog keys as API service tiers.

Schema 2 records the discounted rates for reference. It does not evaluate request eligibility. Both rules have `status: "unsupported"` and `mode: "skip"`. Generic importers must skip these rates and must never apply them to ordinary Standard, Flex or Batch requests.

### Audio and video input

An input-only `prices.standard.audio` bucket carries `input` and `cached_input` per million tokens. It does not specify output pricing or a duration conversion. For `tools.video-understanding`, `price: null` and empty `amounts` mean there is no separate per-call fee. Frames and audio still incur model input charges. Count repeated reads as described in [OpenAI pricing](https://developers.openai.com/api/docs/pricing#built-in-tools).

### Transcription and speech

[Machine-readable billing units](https://icoretech.github.io/openai-json-pricing/billing-units.json) describe schema-2 `per_minute` records in `prices.standard`. Match the category, bucket and exact field set before choosing units. The companion file has its own version and contains no prices. Existing readers can continue fetching `pricing.json` alone.

For `audio_transcription`, the `transcription` and `transcription_+_diarization` buckets can mix units. The model's `per_minute` label describes the estimate only.

| Current field | Legacy field | Unit |
| --- | --- | --- |
| `audio_input` | absent | USD per million audio input tokens |
| `text_input` | `input` | USD per million text input tokens |
| `text_output` | `output` | USD per million text output tokens |
| `estimated_cost` | `estimated_cost` | estimated USD per minute |

With complete counters, multiply each token count by its matching rate, sum the products and divide by 1,000,000. For a duration estimate, multiply minutes by `estimated_cost`. Never add the estimate to token charges. [Speech and transcription](https://developers.openai.com/api/docs/pricing#transcription-and-speech) · [Token units](https://developers.openai.com/api/docs/models/gpt-4o-transcribe)

Schema 2 replaced `input` and `output` with the explicit text fields and added `audio_input`. Read either complete layout. A missing audio rate is unknown. Rows with only `estimated_cost`, including live transcription and translation, support duration estimates alone. Skip unfamiliar or partial layouts and report unavailable costs. Readers expecting only the legacy keys must update before using split rates.

### GPT-Live session duration

Read the rates from `prices.standard.default` in USD per minute. For sessions with `session_billing.version: 1`, count seconds in three mutually exclusive states.

| Seconds | Rate | Condition |
| --- | --- | --- |
| A | `active_rate` | Active audio without caller video |
| V | `active_audio_and_video_rate` | Active while the caller shares video, when this field is present |
| S | `standby_rate` | Paused WebRTC inference between `session.paused` and `session.resumed`. Silence alone does not qualify. |

Session cost in USD is `(A × active_rate + V × active_audio_and_video_rate + S × standby_rate) / 60`. If active time includes video, subtract V from it to get A. Omit the video term for audio-only sessions. Add backend model and tool charges separately. [Official pricing](https://developers.openai.com/api/docs/pricing#live-session-duration) · [Session guide](https://developers.openai.com/api/docs/guides/live-conversations#managing-idle-sessions)

For GPT-Live-1.2 the $0.07 video rate already includes $0.05 for audio. The extra $0.02 per minute applies only during caller video. Two active minutes including one video minute cost $0.12. Another 30 seconds in eligible standby at $0.02 per minute bring the session to $0.13. [OpenAI cost example](https://developers.openai.com/api/docs/guides/voice-latency-cost?api=live#estimate-conversation-costs)

If video duration or standby eligibility is unknown, exact session cost is unavailable. For a conservative session-only upper bound, multiply the total minutes by the highest applicable published rate, including video where supported. If video was used and no combined rate is available, report the estimate as unavailable.

Schema 2 retains `price_per_minute` as an alias of `active_rate` on qualified rows. Historical flat rows only have `price_per_minute`. Transitional rows only have `active_rate` and `standby_rate`. Qualified rows add the alias and `session_billing` with USD, minute units, one-second increments and the paused WebRTC condition. The combined video rate is optional on qualified rows. Readers that cannot distinguish video must skip video-capable rows or report session cost as unavailable.

## Compatibility and change detection

Use a consumer that supports schema 2, timestamp-free model records, and the
published duration descriptors. Codex Pooler introduced timestamp-free records
in importer format revision 3 and also accepts legacy catalogs without
`schema_version`. For catalogs containing split transcription or combined video rates, use a build with [media descriptor support](https://github.com/icoretech/codex-pooler/commit/cd03ada03cab5553c16ad330bd97fd1cf4c7634a). Earlier strict readers can reject the entire refresh. Pooler validates these records and excludes them from generic token snapshots.

For compatibility, that importer permits legacy or transitional model timestamps
only when they are valid, nonblank, and equal to root `generated_at`; explicit
null is invalid. A v2 token model must still have its rule. Legacy imports alone
receive an internal `legacy` rule with a tagged 272000-token assumption;
`legacy` is not a valid v2 catalog status or evidence for a new model's cutoff.

The producer's semantic SHA-256 includes schema/rule versions, rates, rule status,
cutoff, and unknown reasons/observations. Generation timestamps and rule provenance
are excluded from semantic comparison. Changing only a cutoff changes semantic
identity even when rates match; changing only a source locator or evidence digest
does not. A byte SHA-256 instead identifies the exact serialized file, including
timestamps, provenance, and formatting.

Publication handles timestamp-layout cleanup separately from semantic equality:
each destination replaces a catalog with repeated model timestamps once, even
when prices are unchanged. Later root-time-only changes do not replace the pricing
object; the S3 manifest can still refresh. The manifest's schema version remains 1
and its pricing hash remains semantic; it is separate from catalog schema 2.

## Codex Pooler

The generated `pricing.json` file is consumed by
[Codex Pooler](https://github.com/icoretech/codex-pooler) for scheduled pricing
snapshot refreshes.

Imported generations are immutable. The current importer records the root generation
string in `<generated_at>:importer-format-5` and keeps each model/tier's rule and
rates together. Completion selects the applicable generation at completion time,
which can differ from the reservation's generation. Later imports do not reprice
recorded costs or reconstruct missing historical rule facts. Advertised context
windows and compaction remain independent of pricing.
