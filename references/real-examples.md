# Real Gate Scripts

These are the actual verification scripts that made a 30+ episode podcast pipeline deterministic. Each script produces exit 0 (pass) or exit 1 (fail) — the agent can't argue with the result.

## check_audiogram.py

**What it gates:** Post-render MP4 integrity.

**Checks:** file existence, moov atom (ffprobe readable), duration >0, duration matches source audio ±5s, H.264 video stream present, AAC audio stream present, file ≥10MB.

**Why the agent can't eyeball this:** A corrupt MP4 with missing moov atom still looks like a normal file on disk. ffprobe is ground truth.

## validate_output.py

**What it gates:** Distribution file format compliance.

**Checks:** 6 platform sections present, Title/Description in code blocks (not bold text), correct title conventions per platform, no placeholder URLs, Shorts have all 5 sub-elements, tweet character counts present, LinkedIn link order correct, no line-number prefix contamination.

**Why the agent can't eyeball this:** 8+ format rules across 6 platforms with platform-specific title conventions. Regex catches what human eyes miss during review.

## scope_fence.py

**What it gates:** Unintended file modifications during a phase.

**How it works:** Takes a snapshot of allowed files before a phase starts. After the phase, verifies no files OUTSIDE the allowed glob patterns were modified.

**Why the agent can't eyeball this:** Agent edits distribution.md while working on thumbnails — no visual signal. SHA-256 comparison catches it.

## humanize_check.py

**What it gates:** AI-generated prose patterns in text output.

**Checks:** Sentence length variance (stddev <4.0 = critical), staccato triplet detection (3+ consecutive very short sentences), 5-word phrase duplication, colon-list density, paragraph skeleton uniformity >50%.

**Why the agent can't eyeball this:** AI literally cannot hear its own voice. Statistical analysis catches what the writer can't perceive.

## which_phase.py

**What it gates:** Current phase determination.

**How it works:** Checks for artifact files on disk (briefing exists → Phase 2 done, MP3 exists → Phase 4 done, thumbnails exist → Phase 5 done). Returns next incomplete phase.

**Why the agent can't eyeball this:** Agent says "Phase 5 is done" from memory. Script checks if the Phase 5 output file actually exists on disk.

## phase_order_guard.sh

**What it gates:** Phase ordering enforcement via filesystem marker.

**How it works:** Each phase writes a marker file on completion. The next phase's guard script checks the previous phase's marker exists before allowing execution.

**Why the agent can't eyeball this:** Phase ordering enforced by filesystem, not trust. The agent physically cannot proceed without the marker.
