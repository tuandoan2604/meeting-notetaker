# Third-party notices

Meeting Notetaker's own source code is released under the [MIT License](LICENSE).
The packaged app (`Meeting Notetaker.app`) also ships the programs and libraries below.
Each keeps its own license; none of them is relicensed by this project.

## Programs shipped as separate executables

| Component | License | Source |
|---|---|---|
| FFmpeg, FFprobe (static arm64 build by Martin Riedl, configured with `--enable-gpl --enable-version3`) | GPL-3.0-or-later | https://ffmpeg.org, build: https://ffmpeg.martin-riedl.de |
| Deno | MIT | https://github.com/denoland/deno |

FFmpeg and FFprobe are run as separate processes and are not linked into Meeting Notetaker.
Their complete corresponding source code is available from the links above. To use a different
FFmpeg build, replace `Contents/MacOS/ffmpeg` and `Contents/MacOS/ffprobe` in the app bundle,
or run from source, where the app uses the FFmpeg found on your `PATH`.

## Python runtime and libraries bundled by PyInstaller

| Component | License | Source |
|---|---|---|
| Python | PSF-2.0 | https://www.python.org |
| FastAPI | MIT | https://github.com/fastapi/fastapi |
| Uvicorn | BSD-3-Clause | https://github.com/encode/uvicorn |
| python-multipart | Apache-2.0 | https://github.com/Kludex/python-multipart |
| Requests | Apache-2.0 | https://github.com/psf/requests |
| yt-dlp | Unlicense | https://github.com/yt-dlp/yt-dlp |
| NumPy | BSD-3-Clause | https://github.com/numpy/numpy |
| Pillow | MIT-CMU | https://github.com/python-pillow/Pillow |
| google-api-python-client | Apache-2.0 | https://github.com/googleapis/google-api-python-client |
| google-auth-oauthlib | Apache-2.0 | https://github.com/googleapis/google-auth-library-python-oauthlib |
| gdown | MIT | https://github.com/wkentaro/gdown |
| PyInstaller bootloader | GPL-2.0-or-later with a special exception that allows bundling any program | https://github.com/pyinstaller/pyinstaller |

These libraries bring their own dependencies; their license texts are included in the
`*.dist-info` folders inside the app bundle.

## Services

Transcription and summaries are produced by [AssemblyAI](https://www.assemblyai.com) with your own API key.
Audio you process is sent to AssemblyAI under their terms; Meeting Notetaker has no server of its own
and collects no usage data. The only request the app makes to this project's infrastructure is the
update check: a download of a static `latest.json`, which can be turned off in Settings.
