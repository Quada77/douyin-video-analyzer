---
name: douyin-video-analyzer
description: Analyze Douyin shared links and short-video pages by opening the real page, resolving short links, inspecting video elements/network requests, sampling frames/audio when possible, and producing evidence-grounded summaries without downloading full videos by default. Use when a user sends Douyin links or copied Douyin share text and asks Codex to view, summarize, verify, or analyze video content instead of guessing from titles, tags, or comments.
---

# Douyin Video Analyzer

Use this skill to inspect the actual content of Douyin videos. Treat titles, hashtags, comments, and related videos as metadata only; do not use them as a substitute for watching or sampling the media. Do not download full video files by default.

## Storage Policy

- Prefer browser playback, page snapshots, video-element metadata, network request metadata, and small frame screenshots.
- Do not save `.mp4`, `.mov`, `.m4a`, or other full media files unless the user explicitly asks, or unless a specific task such as transcription cannot be done another way.
- Before saving full media, state why it is needed and note likely size or duration when known.
- For many links, process videos one at a time and keep artifacts small: a few frame screenshots or a contact sheet are usually enough.
- If temporary media is created, delete it after the task unless the user asked to keep it.

## Workflow

1. Resolve the shared text or short link:
   - Run `scripts/resolve_douyin_link.py "<share text or URL>"`.
   - Record the resolved URL and video ID when available.
   - If the script cannot resolve the link, manually open the URL in a browser and inspect redirects.

2. Open the real page:
   - Prefer an available browser-control tool. If using the Playwright CLI skill, open the resolved URL in a headed or persistent browser when login may be needed.
   - If Douyin blocks playback behind login, show the login page and let the user log in. Continue only after the user confirms or the page becomes playable.
   - Do not try to bypass authentication, captchas, payment, privacy controls, or platform access restrictions.

3. Capture page evidence:
   - Extract the page title, caption, author, publish time, duration, counts, and top visible comments.
   - Keep comments and related-search text separate from video-content evidence.
   - Use a fresh page snapshot after navigation, login, or major UI changes.

4. Verify the actual media:
   - Inspect `document.querySelectorAll("video")` for `currentSrc`, `duration`, `videoWidth`, `videoHeight`, `currentTime`, `paused`, and `muted`.
   - Inspect browser network requests for `aweme/detail`, `douyinvod`, `video_mp4`, `.mp4`, or other media endpoints.
   - Record whether a real media source exists, but do not download it by default.
   - If the user explicitly requests a download, or a task requires temporary media, save it under a task-specific output directory and run `scripts/mp4_probe.py <file>` to confirm video/audio tracks.

5. Sample the visual content:
   - Watch or scrub through the full video when practical.
   - Capture frames across the timeline, not only the opening frame. Good default samples are around 0-5%, 15%, 30%, 45%, 60%, 80%, and 95% of duration.
   - If the browser can screenshot a video element, capture element screenshots; otherwise capture viewport screenshots and note overlays.
   - For batches, reduce samples to the minimum needed to understand each video, such as 3-5 representative frames.
   - Describe what is visible in the frames, including scene changes, on-screen text, UI context, people/objects, and whether the video appears to be a screen recording.

6. Handle audio carefully:
   - Prefer visible captions, subtitles, on-screen text, or platform-provided transcript data when available.
   - If audio transcription is necessary, explain that it may require temporary audio/video extraction and ask for user confirmation before saving full media.
   - If transcription is unavailable or not confirmed, state that audio was not transcribed; do not invent speech.
   - If available metadata or a temporary probe shows there is no audio track, say so.

7. Summarize with evidence levels:
   - Confirmed: content directly visible in video frames or heard in transcription.
   - Metadata: title, hashtags, author, publish time, counts, comments, and related videos.
   - Inference: likely tools, intent, or authenticity judgments. Label these as inference.
   - Limitations: login barriers, partial playback, missing audio transcription, low resolution, overlays, or blocked downloads.

## Useful Commands

Resolve a copied share text or short link:

```powershell
$codexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME ".codex" }
python "$codexHome\skills\douyin-video-analyzer\scripts\resolve_douyin_link.py" "<douyin share text or URL>"
```

Optionally probe a downloaded mp4 only when full media was explicitly saved:

```powershell
$codexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME ".codex" }
python "$codexHome\skills\douyin-video-analyzer\scripts\mp4_probe.py" "output\douyin\video.mp4"
```

Inspect active video elements in Playwright CLI:

```powershell
npx --yes --package @playwright/cli playwright-cli eval " () => JSON.stringify([...document.querySelectorAll('video')].map((v,i)=>({i,src:v.currentSrc||v.src,duration:v.duration,currentTime:v.currentTime,videoWidth:v.videoWidth,videoHeight:v.videoHeight,paused:v.paused,muted:v.muted})), null, 2)"
```

## Output Style

Answer in the user's language. Start with what was actually verified, then give the summary and authenticity judgment. Be explicit when a claim is based only on metadata or inference. For questions like "Is this made by Codex?", avoid binary certainty unless the video shows a Codex session, code history, prompt logs, repository commits, or other direct evidence.
