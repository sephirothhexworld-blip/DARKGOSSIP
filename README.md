# DARKGOSSIP

Zero-additional-cost foundation for an English-language entertainment news channel.

## Status

Development branch: `work/initial-pipeline`. Python 3.11+ foundation with no runtime third-party dependencies. Current scope: topic triage, RSS/Atom lead intake, research-ledger checks, editorial package validation, private-first production manifests, and a local narration/video preview renderer. Automated research, scheduling, and public publishing are not implemented. A guarded private-only YouTube upload command is available; it cannot publish publicly.

## Current commands

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
PYTHONPATH=src python -m darkgossip.cli rank-topics examples/topic_queue.json
PYTHONPATH=src python -m darkgossip.cli validate-research examples/research_ledger.example.json
PYTHONPATH=src python -m darkgossip.cli draft-script examples/research_ledger.example.json --output data/script_draft.json
PYTHONPATH=src python -m darkgossip.cli ingest-feeds path/to/feeds.json --output data/feed_leads.json
PYTHONPATH=src python -m darkgossip.cli validate path/to/story.json
PYTHONPATH=src python -m darkgossip.cli build-production-manifest path/to/story.json --output data/production_manifest.json
PYTHONPATH=src python -m darkgossip.cli render-media path/to/story.json --output-dir data/media
PYTHONPATH=src python -m darkgossip.cli youtube-upload-private data/media/darkgossip_preview.mp4 --title 'DARKGOSSIP — Private Upload Test' --description 'Synthetic DARKGOSSIP pipeline test. Not a news report.'
```

Topic queue scores use transparent 0-5 inputs: relevance, recency, source quality, audience interest, originality, and legal risk. The score is a triage aid, not a truth, legality, or publication decision. The sample topic is illustrative only.

The `draft-script` command creates a conservative narration draft from a valid research ledger. It preserves claim wording, attributes claims to listed publishers, marks allegations and analysis distinctly, and retains source IDs for every generated block. This is deterministic templating, not an AI writer, research agent, or fact-checker. The output is explicitly marked for human editorial review and is not approved for publication.

Research ledgers connect each claim to source IDs. Claims must be labelled `confirmed_fact`, `allegation`, `response`, or `analysis`. Allegations require response tracking (`sought`, `received`, or `no_response`); analysis must be explicitly labelled. Passing these checks confirms structure and traceability only, not that a claim is true.

Story packages require `title`, `working_angle`, `script`, `sources`, and `visuals`. Each source needs `url`, `publisher`, `published_at`, and `claim_supported: true`. Each visual needs a documented `rights_basis`.

## RSS/Atom lead intake

Configure reviewed public HTTPS RSS/Atom feeds in a JSON file based on `examples/feeds.example.json`, then run:

```bash
PYTHONPATH=src python -m darkgossip.cli ingest-feeds path/to/feeds.json --output data/feed_leads.json
```

The reader supports RSS 2.0 and Atom, limits responses to 1 MB, uses a 15-second timeout, rejects redirects and non-public feed hosts, and deduplicates normalized article URLs. Each result retains its publisher, article URL, publication date when supplied, access time, feed URL, and a short summary. Missing dates remain blank. Results are explicitly marked `unverified_lead`: a feed entry is a discovery lead, not evidence that its claims are true. Review the publisher, open the original article, record supporting sources, seek responses to allegations, and complete human fact-checking before scripting or publication. Feed publishers' terms and access policies must be respected; configure only feeds you are entitled to access.

## Target workflow

1. Topic intake and prioritisation.
2. Research ledger with attributable sources and dated claims.
3. Script drafting from a validated ledger (currently deterministic templates that preserve claim wording and source IDs; human review required).
4. Human fact-check and editorial/legal review.
5. Visual asset manifest documenting rights for every asset.
6. Narration, editing, thumbnail, metadata, and export.
7. Private/unlisted test upload only after explicit approval and API integration.
8. Analytics review and iteration.

## Local media preview

Install free system tools in a Debian/Ubuntu Codespace:

```bash
sudo apt-get update
sudo apt-get install -y ffmpeg espeak-ng fonts-dejavu-core
```

Then render:

```bash
PYTHONPATH=src python -m darkgossip.cli render-media path/to/story.json --output-dir data/media
```

The renderer creates one original typographic scene card per script paragraph, retains a consistent DARKGOSSIP identity, adds subtle per-scene slide/fade motion and an animated progress underline, and generates caption timings from the measured duration of each synthesized speech segment instead of a fixed words-per-minute estimate. It uses no third-party footage or downloaded celebrity images; scene cards are text-led motion-graphics foundations. The espeak voice remains synthetic and robotic, and this is still a preview renderer rather than a finished documentary-style edit. Listen to the audio, inspect scene changes, thumbnail and captions, and correct editorial content before any use. The renderer does not upload or publish. Generated media under `data/` should remain local and must not be committed.

## Private-first production handoff

`build-production-manifest` prepares a machine-readable handoff from a story package. It carries the narration text and visual scene descriptions into a production manifest, but marks audio and video as not created. YouTube defaults are always `privacy_status: private`, `publish_at: null`, and `public_scheduling_enabled: false`, even if approval flags are present in the input. This command does not call a media service, create audio/video, upload, schedule, or publish. It is a staging contract for later integrations.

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

## Provisional topic queue

After feed intake, run:

```bash
PYTHONPATH=src python -m darkgossip.cli build-topic-queue data/feed_leads.json --output data/topic_queue.json
PYTHONPATH=src python -m darkgossip.cli rank-topics data/topic_queue.json
```

The builder groups similar headlines with a title-token similarity heuristic, removes duplicate article URLs, and preserves lead URLs and publisher names. Only recency is estimated from publication dates. Relevance, source quality, audience interest, originality, and legal risk remain neutral placeholders requiring human review. Every output is marked `candidate_unverified` and `review_required`. Similarity grouping can make mistakes, so inspect candidates and sources manually. The ranking score is triage only, never a truth, legal, or publication decision.


## YouTube private upload test

Install the optional official YouTube Data API client:

```bash
pip install -e '.[youtube]'
cp .env.example .env
```

Create a Google Cloud project, enable YouTube Data API v3, and create OAuth 2.0 credentials for a Desktop app. Obtain a refresh token for the exact Google account/channel you intend to use, granting both `https://www.googleapis.com/auth/youtube.upload` (upload) and `https://www.googleapis.com/auth/youtube.readonly` (verify the private upload). Store the client ID, client secret, and refresh token in the local `.env`; do not paste them into chat or commit the file. In a bash Codespace, load them with `set -a; source .env; set +a`. If using OAuth Playground, configure it to use your own OAuth client credentials and verify the granted scope before storing the refresh token.

Run the first test with the reviewed preview file:

```bash
PYTHONPATH=src python -m darkgossip.cli youtube-upload-private data/media/darkgossip_preview.mp4 --title 'DARKGOSSIP — Private Upload Test' --description 'Synthetic DARKGOSSIP pipeline test. Not a news report.'
```

**Hard safety boundary:** this command hardcodes `privacyStatus=private`, disables subscriber notifications, and verifies the returned video's privacy status with `videos.list`. There is no public-upload flag, scheduling command, or automatic visibility change. A separate, explicit owner-approved step is required to make a video public. Google also documents that uploads from unverified API projects are restricted to private viewing, so public publishing may require completing Google's YouTube API compliance/audit process. The upload command does not validate editorial truth, copyright, or final creative quality; this preview is synthetic and must not be presented as a real news report.
