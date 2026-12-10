# Audarr plugins

Small, independently versioned feature plugins for [Audarr](https://github.com/apristel/audarr). Requires **Audarr 0.9.21 or newer**.

These packages and the 0.9.21 host changes are currently in private testing. No public plugin release has been published yet.

Open **Plugins → Browse plugins** in Audarr to install, enable, disable, update or uninstall these packages. **Check plugin updates** refreshes the official catalogue without updating Audarr. Packages are downloaded from their own releases and checked against the catalogue’s SHA-256. Audarr’s normal configuration backup includes installed plugins and cached lyrics.

| Plugin | What it does | External service |
| --- | --- | --- |
| Synced lyrics | Open Lyrics in the player; follow timed lyrics, click a line to seek, and optionally save `.lrc` beside the song. Existing files are kept. | Sends artist, title, album and duration to LRCLIB only when lyrics are requested. No audio upload. |
| Audio fingerprint matching | Choose **Identify by audio** in Match tracks. Review the recognized recording, then choose **Use suggestion** or select the destination yourself. Nothing imports or changes tags automatically. | FFmpeg decodes a temporary 12-second sample locally. SongRec sends its acoustic fingerprint to Shazam’s recognition service. The temporary sample is deleted. |

Local `.lrc` and `.lyrics.txt` sidecars work without the lyrics plugin. Windows and Docker Audarr distributions include FFmpeg and SongRec; source installations need those tools on the server’s PATH. No extra Python dependencies or API account are required. Availability and coverage depend on each external service.

Plugins run with Audarr’s service-account permissions; they are **not sandboxed**. Only install code you trust. The official installer accepts only the two expected files from a checksum-verified package. Your Google connection is not passed to these providers.

## Build and test

```sh
python -m unittest discover -s tests -v
python build.py
```

The deterministic universal ZIPs in `dist/` contain only `manifest.json` and `plugin.py`. `catalog.json` records their hashes. The same package runs on Windows, AMD64 Linux and ARM64 Linux using Audarr’s Python runtime.

## Release a plugin

1. Bump that plugin’s version in its manifest (and provider User-Agent where appropriate).
2. Run tests and `python build.py`; commit the updated source and catalogue.
3. Tag `lyrics-vX.Y.Z` or `fingerprint-vX.Y.Z` and push. CI verifies the catalogue and publishes that plugin’s ZIP plus its checksum.
4. Audarr users choose **Check plugin updates → Update plugin**. Existing compatible installations need no Audarr release. New capabilities can require a newer host, declared by `min_core`.

Publish release assets before announcing a catalogue update. Catalogue source lives at a fixed project URL; the host constructs release URLs rather than accepting arbitrary executable download locations.

## Protocol 1

One UTF-8 JSON request on stdin, one JSON response on stdout, process exits. Requests contain `protocol: 1` and `action` (`lyrics.lookup` or `audio.identify`). Providers return `protocol: 1` and either their result or a short `error`. Host hooks validate library/import file boundaries, guard against changed files, bound concurrency and runtime, and require explicit user action for file changes.

Licensed GPL-3.0-only. LRCLIB and SongRec/Shazam are external projects/services and are not affiliated with Audarr.
