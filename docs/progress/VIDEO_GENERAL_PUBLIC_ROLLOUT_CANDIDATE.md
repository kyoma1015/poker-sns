# Video MVP general-public rollout candidate (2026-10-30)

Status: **DRAFT / NOT APPLIED**. This is a code candidate on PR #131 only.
Existing production: testplayer-only, tested separately. Never activate public mode by clearing the existing UUID allowlist.

## What changed

- `server/video-production-rollout.mjs` permits an authenticated non-allowlisted user only when **both** `VIDEO_GENERAL_PUBLIC_RELEASE_APPROVED=true` and `VIDEO_PUBLIC_ROLLOUT_ENABLED=true` are set server-side. Otherwise the existing `VIDEO_ALLOWED_USER_IDS` requirement remains.
- Even with both flags on, the request-scoped JWT must pass the `video_rollout_member` or `video_rollout_allowed` RPC. No bypass of database authorization.
- `sql/video_general_public_rollout_candidate.sql` creates an independent **default-OFF** `video_private.general_public_rollout` switch and updates `video_rollout_member()` to accept the existing per-user allowlist **or** that switch. The JWT must be valid and unexpired, with `auth.uid()`.
- Existing `video_private.rollout_settings.enabled` remains the global stop for new reservations and publication. Existing video ownership, signed finalize, private Storage, non-destructive hide, MIME, duration and byte restrictions remain unchanged.
- No new public access for anonymous viewers: anonymous Storage/post visibility remains restricted as in the limited rollout.

## Safe sequence (explicit approval required for every production mutation)

1. Confirm PR #131 exact SHA; validate changed SQL in a throwaway Auth/PostgREST/Storage environment and server-gate tests. Verify iPhone Safari MOV output separately: Chromium CI is not iPhone evidence.
2. Capture the existing production policies, posted video count, and deployment identity read-only. Explicitly accept that no full production disaster-recovery restore has been proven.
3. Apply **only** `sql/video_general_public_rollout_candidate.sql` to the existing production project after approval. Default `general_public_rollout.enabled=false`. Verify existing testplayer posting still works and non-allowlisted users remain denied. Do not reapply the first-install migration.
4. Review and deploy PR #131 with video general-public flags still **OFF**, retaining `VIDEO_ALLOWED_USER_IDS` with testplayer only.
5. After iPhone and negative-authorization HTTP validation and a separate, explicit general-release approval, enable `video_private.general_public_rollout.enabled=true` and both new server-side flags. Ensure existing `video_private.rollout_settings.enabled` is true only for the approved rollout. Recheck one other authenticated test account, invalid JWT, Storage owner denial, and emergency stop.
6. If anything fails, set `video_private.rollout_settings.enabled=false` **first**, then `video_private.general_public_rollout.enabled=false`, then `VIDEO_PUBLIC_ROLLOUT_ENABLED=false`; keep `VIDEO_GENERAL_PUBLIC_RELEASE_APPROVED` off during rollback. Preserve rows, stored files, previous user allowlist and policies. No destructive schema rollback.

No privileged API credentials in browser `VITE_*` variables. No full-backup claim, additional charges, main merge, SQL application or production deployment within this candidate work.


## Exact iPhone Safari acceptance (requires human device, no production mutation until approval)

1. On iPhone Safari, visit **the protected exact-SHA Preview**, not the production site. Sign in with the authorized test account through the normal app UI. If Preview is protected by Vercel Authentication, obtain access through the authorized Vercel flow; do not disable or bypass Deployment Protection. Keep test credentials and tokens out of chat, screenshots and CI logs.
2. In the iPhone Camera, capture a **2–5 second** MOV with audible speech and visible motion, under 20 MiB. Keep the app foregrounded for conversion. Use the Timeline's regular composer > Attach > Video and select this MOV.
3. Confirm in-place conversion to a `-converted.mp4` preview, correct aspect ratio, actual moving frames and audible recorded sound, with no remote upload before the user submits. Check that video duration is correct; mute/empty audio or frozen frames is a failure.
4. Repeat with an available HEVC/HDR iPhone capture. If Safari cannot decode or MediaRecorder cannot encode H.264 MP4, check the explicit failure message and **no reservation, Storage upload or post**; do not call that codec supported.
5. Cancel one conversion by closing the composer or switching account, then verify no stale thumbnail/attachment appears after reopening. Keep the app visible during valid recording.
6. A source MOV over 20 MiB is *currently rejected before conversion*. A clip longer than 30 s is rejected. This is a product limitation, not proof of all iPhone Camera defaults working. The documented fallback is the native iPhone Shortcuts **Encode Media** route producing an H.264 MP4, then attach the resulting file.
7. On Preview, verify posting/replay only if it is independently connected to an authorized isolated test backend. Do **not** point an unreviewed Preview at production writes. The ordinary production testplayer-only site **does not include this PR** until approved and deployed.

## Non-allowlisted authenticated JWT negative HTTP verification

This is a read/negative-access check, not a way to create or modify someone else's content. Use a **consenting, existing, authorized test account** other than testplayer (previously used `@kyoma` only if explicitly authorized). Log in to the current **production** origin through the ordinary UI. Do not create user accounts or modify RLS/allowlists for the test.

- Obtain the account's JWT solely within its authorized live browser session or a secure local test runner. Do **not** paste it in chat, CLI arguments, GitHub Actions, browser URL query params or logs. Do not copy testplayer's bearer token into the other account's session.
- Make exactly one ordinary authenticated `GET /internal/video/media/<verified-visible-video-post-uuid>` on the *same production origin*, with `Authorization: Bearer <that account JWT>` and `cache: no-store`. Use the existing real video post ID from an authorized read-only admin lookup (not a guessed path). The existing test video is hidden, so **404 alone cannot prove a nonmember's access is denied**; separately assert the test JWT gets `video_rollout_member=false` and that a request with the same nonmember token to the existing media endpoint does **not** return any bytes. If an existing non-hidden video is unavailable, record the media comparison as **BLOCKED**, not PASS.
- Expected before general-public activation: nonmember `video_rollout_member=false`; media request not 200, `Content-Type` not video, **zero playable media bytes**, and no writes or change to nonce, reservation, post or object counts. The current API's exception handler may answer **503** on authz denial; do not misinterpret that HTTP status as an authorization PASS by itself. Invalid or expired JWT must be refused separately in isolated tests (already covered).
- The prior @kyoma UI-level upload rejection establishes only that the operation failed; it does **not** establish the media API denied the right request. Do not label it a complete negative HTTP PASS.
- When the public rollout is finally authorized, repeat this test in a controlled staged window: the same authenticated nonmember should become allowed only after **both** server flags and the new private DB public membership switch are enabled, while anonymous/invalid JWT stays denied. Do not switch production flags just to run a preapproval test.

## Frozen release manifest (not an authorization)

- GitHub Draft PR #131 branch `codex/video-mov-native-conversion-20261030`. Reconfirm final HEAD and diff before requesting approval; HEAD changes after this document invalidate prior SHA assumptions.
- Based on current production merge `0e85cb2981b6290247eded54b695ad43d2e00338`, deployment `dpl_2Vu7D9giK8x73LyrfAdrzq6J5RMV`.
- New SQL **only**: `sql/video_general_public_rollout_candidate.sql`. The first-install `sql/video_production_limited_rollout.sql` is **already installed**; do not rerun it. Review the `CREATE OR REPLACE FUNCTION public.video_rollout_member()` effect on current RLS and grants.
- Existing server-only flags: `VIDEO_PRODUCTION_LIMITED_ROLLOUT=true`, `VIDEO_PRODUCTION_FENCED_READY=true`, `VIDEO_ATTESTED_RPC_RELEASE_APPROVED=true`, `VIDEO_SERVER_ENABLED=true` (when deliberately enabled), `VIDEO_ALLOWED_USER_IDS=<unchanged existing testplayer UUID>`. Preserve existing signing key ID/secret **without reading, rotating or reprinting it**. Keep `FFPROBE_BINARY_PATH` and existing production Supabase URL and anon key unchanged.
- **New server-only flags**: `VIDEO_GENERAL_PUBLIC_RELEASE_APPROVED=false` and `VIDEO_PUBLIC_ROLLOUT_ENABLED=false` until the separate general-public activation approval. Both must be the literal string `true` for general-public server acceptance; never use `VITE_` names for these.
- Existing client flag `VITE_VIDEO_SERVER_ENABLED=true` only on the deliberately reviewed candidate production build. Setting it is UI availability, *not* an authorization decision.
- DB default `video_private.general_public_rollout.enabled=false`. Existing `video_private.rollout_settings.enabled` remains the independent global mutation stop. There is no migration that makes guests anonymous video viewers.
- Rollback order: first stop the global DB switch `video_private.rollout_settings.enabled=false`; then `video_private.general_public_rollout.enabled=false`; then disable `VIDEO_PUBLIC_ROLLOUT_ENABLED` and `VIDEO_GENERAL_PUBLIC_RELEASE_APPROVED` on Vercel and redeploy reviewed flags; if the application itself regresses, build/deploy a known-safe previous SHA normally (a one-click rollback might be plan-gated). Never DROP, DELETE, overwrite Storage, or remove other users' posts. Database restoration is **not** guaranteed without a verified full backup.

**Release approval must authorize only this exact final HEAD, the above new migration, reviewed Vercel env changes, the controlled main merge + production deployment, and separately the public ON flip after iPhone + negative JWT acceptance. No general public enablement may occur on a CI result alone.**

## Initial video usage budget candidate

The review-only migration adds private administrator settings and a monthly UTC counter.
Set thresholds in the singleton row. Default allowances are 3 reservations per account
per hour, 5 per account and globally per rolling day, 24 total ledger rows, 1 GB each
of Storage-read and delivery allowance, and 1,000 metered operations per UTC month.
Each operation pessimistically reserves 20 MiB before video I/O. Range uses a full
200 response and pays the same allowance. Cloud Usage is measured separately.

Enable only after provisioning a dedicated non-human Auth reader and a separate
random 32-byte hexadecimal meter credential. Put only the credential SHA-256 in
the database. Configure VIDEO_USAGE_METER_KEY, VIDEO_STORAGE_READER_EMAIL and
VIDEO_STORAGE_READER_PASSWORD as server-side secrets. Turn on VIDEO_USAGE_BUDGET_ENABLED,
then enable the matching database settings before switching to general rollout.
No service-role key is needed in runtime. The reader credential stays server-side.
Confirm previously issued signed URLs have expired before general rollout.

For a delivery stop, keep budget enforcement enabled and set reads_enabled=false.
Direct authenticated Storage reads stay denied. Also turn off rollout_settings.enabled
for an upload and finalize stop. Requests already in flight can finish. This limits
application operations and does not bound provider-wide usage or rejected invocations.
Retain official Usage monitoring and 70% warning / 80% stop thresholds.

### Optional playback byte accounting

Apply `sql/video_media_actual_bytes_review_only.sql` before enabling the server-only
`VIDEO_MEDIA_ACTUAL_BYTES_ENABLED=true` flag. The default and the rollback (unset
the flag and redeploy) use the original meter. The SQL is additive. Keep it in
place while requests from an enabled deployment may still be in flight.

Each playback still reserves 20 MiB in both byte budgets and one operation before
Storage I/O. A complete identity-encoded Storage HTTP 200 with a matching
Content-Length releases the difference once, against the original UTC month.
Storage and application Range behavior intentionally remains full-body HTTP 200.
Failed or unverified reads keep the maximum debit. Client disconnects cannot
earn delivery credit. Finalize and recovery inspection retain fixed accounting.
After inflight requests have drained, abandoned ticket rows from past months may
be removed without refunding counters. Continue monitoring official provider Usage.

Poll-only run 47478438792 failed at the production dependency audit. Upgrade
react-router-dom and react-router to 7.18.5 for GHSA-2rq8-3rm6-2w8f and
GHSA-qhgm-jj2j-75wj. Local `npm audit --omit=dev --audit-level=high` exits 0.
The moderate Satori advisory GHSA-wx4j-mvgx-mqwp requires a separate review
of the @vercel/og major upgrade. The audit command and threshold are unchanged.

### On-demand timeline playback

A timeline card does not mount a video element or fetch media until the viewer
presses Play. A device-local poster for a visible post remains available to its
owner. Other viewers and older posts without a saved poster receive a play
placeholder; the existing frame decoder can make a poster after playback is
requested. The current schema does not store a shared poster image.

Rapid repeated activation is coalesced in the active card, and pause/resume
uses its current Blob. The Blob is revoked at playback end, on page hide,
on session/account invalidation, and when the card or its video identity is
removed. There is no cross-card or persistent video cache. Server JWT/RLS,
budget checks and delivery stops apply to each new request. A remote visibility
change cannot recall bytes already delivered to an active player.

Acceptance: zero media requests before interaction on initial load, reload
and scroll; one complete authorized transfer for rapid activation; existing
image selection and new video publication remain covered by isolated QA.

### Shared private JPEG posters

The additive review-only migration stores one JPEG on its already-published
post, up to 16 KiB binary, at most 320 pixels per side. The existing public image
bucket cannot apply post visibility to each read, so it is not used. A separate
Supabase query uses the viewing JWT and existing posts SELECT RLS; reading a
poster never fetches video bytes or calls the video meter. The DB rollout and
budget reads stop gate posters. Only the author can insert, after publication
or successful publication recovery. Duplicate inserts are ignored without
overwriting the first image. Missing posters retain the play placeholder.

Apply sql/video_shared_posters_review_only.sql before building with
VITE_VIDEO_SHARED_POSTERS_ENABLED=true. Leave
VITE_VIDEO_SHARED_POSTER_BACKFILL_ENABLED unset by default. A separately
approved build can enable it for manual author backfill: the author plays
one existing video, then chooses the poster backfill button after a usable
frame is decoded. This normal video playback remains subject to video budget.
No automatic scan, download, or rewrite is performed. To roll back the UI,
unset both flags and rebuild; leave the additive table intact.
