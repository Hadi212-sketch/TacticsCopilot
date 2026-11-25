# Local broadcast preview

StatsBomb Open Data supplies match events and 360 freeze-frame coordinates.
Broadcast recordings and images come from your local files or a configured embed.

1. Install ffmpeg with H.264 encoding support and confirm `ffmpeg -version` works from the app's terminal.
2. From the repository root, create `.local_media/videos/` and place your authorized MP4 recordings there.
3. Copy `docs/media_manifest.example.json` to `.local_media/media_manifest.json`. Update each `video_path` to match the file in your media folder.
4. In the recording, pause at the first kickoff of each period. Replace each corresponding `null` with the timestamp shown by the video player, for example `"01:02:03.500"` or `3723.5` seconds. Use the start of extra time periods 3 and 4 and, if present, the start of the shootout for period 5.
5. Open the match and use **Real-life screenshot**, **Watch real-life scenario video**, or **Watch real-life clip**. Verify a known event in each calibrated period and adjust that period's offset if needed.

The app adds the event's StatsBomb period-relative time to its kickoff offset.
Stoppage time uses the same period as the event. Use a recording that plays continuously during each calibrated period. Cuts inside a period can shift later previews away from the recorded event.

For match-specific overrides, put an entry object in
`.local_media/calibrations/<match_id>.json` without wrapping it in a match ID.
An override can supply just one offset. A `null` offset disables that period.

To use an iframe, add `"embed_url": "https://provider.example/embed/video-id"`
to a match entry. The provider must allow embedding. Use
`moment_embeds` to map StatsBomb event UUIDs to HTTPS embed URLs for individual moments.
The iframe loads the configured URL as supplied. Use a provider-specific start-time URL when available.

Frames and clips are generated on first use and reused from `.local_media/.cache/`.
Scenario videos start near the earliest displayed snapshot and run for up to 60 seconds.
The default root is `.local_media/` in the repository. Set
`TACTICSCOPILOT_MEDIA_ROOT` before launching to use a different private folder.
Keep recordings, calibrations and generated media out of Git and submission archives.
