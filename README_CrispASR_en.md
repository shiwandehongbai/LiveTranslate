**English** | [繁體中文](README_CrispASR_zh_hant.md) | [简体中文](README_CrispASR_zh_hans.md)

[CrispASR](https://github.com/CrispStrobe/CrispASR)
One C++ binary, 148 backends — 71 of them TTS engines — plus multilingual text translation, zero Python dependencies.
## Overview

Through CrispASR's Realtime WebSocket API, audio captured by LiveTranslate is sent to an ASR model for speech recognition, relying entirely on FireRedVAD to detect speech onset and end, and to segment speech based on silence.

- In theory, all models available across CrispASR's 148 backends can be integrated.
- Get out of my life, torch. The total download size of the dependencies, excluding models but including CrispASR, is under 1 GB.
- Silence-based segmentation is handled by CrispASR's FireRedVAD. LiveTranslate's built-in VAD, silence-based segmentation, yasbd-lib, and confidence-based checks are not used.
- Only non-streaming recognition (commit-only) is supported. LiveTranslate processes final recognition results only, without incremental ASR or interim subtitle previews.

## Installation and Configuration

### Installation
#### LiveTranslate Dependencies
Run `install.bat` and select `2`:

```text
[1] Normal (all ASR engines)
[2] CrispASR (client dependencies only)
```

#### CrispASR
Download [CrispASR](https://github.com/CrispStrobe/CrispASR/releases/latest)
and the CrispASR-compatible GGUF version of the model you want to use (most are available from [CrispStrobe](https://huggingface.co/cstr)).
For example, [Haas-ja-v1.0](https://huggingface.co/cstr/Haas-ja-v1.0-GGUF/tree/main), currently the best Japanese ASR model.

Example launch commands:
CMD:
```cmd
"I:\Subtitle Edit\CrispASR\crispasr.exe" --server --backend haas -m "I:\Subtitle Edit\CrispASR\models\haas-ja-v1.0-q8_0.gguf" --vad --vad-model "I:\Subtitle Edit\CrispASR\models\firered-vad.gguf" -vsd 300 --port 8080 --ws-port 8081
```
PowerShell:
```powershell
& "I:\Subtitle Edit\CrispASR\crispasr.exe" --server --backend haas -m "I:\Subtitle Edit\CrispASR\models\haas-ja-v1.0-q8_0.gguf" --vad --vad-model "I:\Subtitle Edit\CrispASR\models\firered-vad.gguf" -vsd 300 --port 8080 --ws-port 8081
```
`-vsd` (VAD minimum silence duration) controls the minimum duration of silence required for FireRedVAD to detect the end of speech, measured in milliseconds (ms).

Recommended setting: `-vsd 300` (300 ms).

### Launch LiveTranslate and Configure the Translation API
Recommended translation models for local deployment:
[plamo-3-translate-2b-Q4_K_M](https://huggingface.co/pfnet/plamo-3-translate-2b-GGUF/blob/main/plamo-3-translate-2b-Q4_K_M.gguf)
[Hy-MT3-1.8B-Q8_0](https://huggingface.co/tencent/Hy-MT3-1.8B-GGUF/blob/main/Hy-MT3-1.8B-Q8_0.gguf)

I ran a few informal tests using [flores_plus](https://huggingface.co/datasets/openlanguagedata/flores_plus) to compare their English-to-Chinese translation performance.
I used [eng_Latn](https://huggingface.co/datasets/openlanguagedata/flores_plus/blob/main/devtest/eng_Latn.jsonl) and [cmn_Hant](https://huggingface.co/datasets/openlanguagedata/flores_plus/blob/main/devtest/cmn_Hant.jsonl).
Simplified Chinese was not tested.

| Metric | Hy-MT | PLaMo-3 | Absolute Score Difference | Relative Improvement |
| ------- | ------- | ----------- | ------- | ------- |
| chrF    | 30.7367 | **33.0685** | +2.3318 | +7.59%  |
| chrF++  | 23.7840 | **28.1629** | +4.3789 | +18.41% |
| BLEU_zh | 34.5848 | **37.4151** | +2.8303 | +8.18%  |

| Metric | Hy-MT | PLaMo-3 | Latency Reduction |
| ------ | ---------- | -------------- | ------ |
| Mean Latency   | 160.441 ms | **134.733 ms** | 16.02% |
| Median Latency  | 153.354 ms | **127.550 ms** | 16.83% |
| P95 Latency | 244.928 ms | **204.816 ms** | 16.38% |

PLaMo outperformed HY in translation quality, inference speed, and sentence-by-sentence comparisons. However, these tests were not particularly rigorous or thorough, so take the results as a reference only.

For Japanese-to-Chinese translation, the winner is even more obvious.

However, PLaMo supports fewer languages and has weaker support for European languages.

### Configure the CrispASR Connection
The default settings are as follows:
| Field | Value |
| --- | --- |
| Engine | `CrispASR` |
| WebSocket URL | `ws://127.0.0.1:8082/v1/realtime` |

> Note: This integration uses CrispASR's Realtime WebSocket API, which listens on the port specified by `--ws-port` plus 1. Therefore, with `--ws-port 8081` in the launch command above, enter `8082` in LiveTranslate, not `8081`.

### Max speech (LiveTranslate)

Adjust this setting under `Settings → VAD / ASR → Timing → Max speech`:

- Default: `8.0 s`
- Adjustable range: `2.0–30.0 s`
- Can be adjusted in real time without restarting LiveTranslate or CrispASR.

Once FireRedVAD reports the start of speech, LiveTranslate calculates the duration of continuous speech based on the amount of audio already sent. If FireRedVAD detects the end of speech first, CrispASR handles segmentation naturally. If speech continues until `Max speech` is reached, LiveTranslate proactively sends a commit to request recognition of the current audio segment.
