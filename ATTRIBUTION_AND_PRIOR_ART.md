# Attribution, Prior Art, and Originality Notice

This repository contains **original, clean-room procedural rendering and audio-synthesis code** released under the MIT License (`LICENSE`). Zero copyrighted video clips, music tracks, or third-party templates are bundled.

| Concept Used | Foundational Reference / Standard | Our Implementation |
| :--- | :--- | :--- |
| Procedural Audio Synthesis | Standard DSP additive waveform synthesis (Python `wave`/`math`) | Original synthesized chimes and rhythmic accents with zero sampled recordings. |
| Raster Frame Composition | Pillow (`PIL`) optional rendering dependency (MIT-CMU / HPND) | Original geometric silhouette and unit-counter frames; never bundled in source. |
| External Encoding | FFmpeg (user-installed binary; not bundled) | Subprocess muxing of original generated frames and audio. |
| Human Approval Before Publishing | Editorial & platform-safety convention | Emits `approval_required_before_post: true` on every rendered asset manifest. |

Please report any missing attribution or license notice issue via the repository tracker.
