# DARKGOSSIP

Zero-additional-cost foundation for an English-language entertainment news channel.

## Status

Development branch: `work/initial-pipeline`. Python 3.11+ foundation with no runtime third-party dependencies. Current scope: topic triage, research-ledger checks, and editorial package validation. Research discovery, script generation, media production, upload, scheduling, and publishing are not implemented yet.

## Current commands

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
PYTHONPATH=src python -m darkgossip.cli rank-topics examples/topic_queue.json
PYTHONPATH=src python -m darkgossip.cli validate-research examples/research_ledger.example.json
PYTHONPATH=src python -m darkgossip.cli validate path/to/story.json
```

Topic queue scores use transparent 0-5 inputs: relevance, recency, source quality, audience interest, originality, and legal risk. The score is a triage aid, not a truth, legality, or publication decision. The sample topic is illustrative only.

Research ledgers connect each claim to source IDs. Claims must be labelled `confirmed_fact`, `allegation`, `response`, or `analysis`. Allegations require response tracking (`sought`, `received`, or `no_response`); analysis must be explicitly labelled. Passing these checks confirms structure and traceability only, not that a claim is true.

Story packages require `title`, `working_angle`, `script`, `sources`, and `visuals`. Each source needs `url`, `publisher`, `published_at`, and `claim_supported: true`. Each visual needs a documented `rights_basis`.

## Target workflow

1. Topic intake and prioritisation.
2. Research ledger with attributable sources and dated claims.
3. Script drafting that distinguishes confirmed facts, allegations, responses, and uncertainty.
4. Human fact-check and editorial/legal review.
5. Visual asset manifest documenting rights for every asset.
6. Narration, editing, thumbnail, metadata, and export.
7. Private/unlisted test upload only after explicit approval and API integration.
8. Analytics review and iteration.

## Release safeguards

- Missing or unsupported evidence blocks a story package.
- Allegations must not be presented as established facts; include relevant responses and uncertainty.
- Every visual asset requires a documented rights basis.
- Public release requires a passed fact-check and separate approval.
- Never commit credentials. `.env` is ignored; `.env.example` contains placeholders only.
- Public auto-publication remains disabled until private testing passes and the owner explicitly enables it.

Initial planning target: two long-form videos and three Shorts per week, timezone `America/Recife`. This is a target for planning, not an automated publishing commitment.

## Costs

The foundation uses the Python standard library. Optional integrations will be assessed against existing/free tiers before adoption; no paid service or recurring cost is assumed.
