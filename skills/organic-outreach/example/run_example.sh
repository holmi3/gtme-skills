#!/usr/bin/env bash
# Build a voice corpus and reply tally from the made-up export. Python 3.8+, standard library only.
set -euo pipefail
cd "$(dirname "$0")"
python3 make_sample_export.py
rm -rf output
python3 ../scripts/voice_corpus.py all sample-export --data output
echo
echo "Now open output/reply-tally.md, output/voice-profile.draft.md and output/exemplar-candidates.md"
