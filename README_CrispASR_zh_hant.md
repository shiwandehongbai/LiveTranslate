[English](README_CrispASR_en.md) | **繁體中文** | [简体中文](README_CrispASR_zh_hans.md)

[CrispASR](https://github.com/CrispStrobe/CrispASR)
One C++ binary, 148 backends — 71 of them TTS engines — plus multilingual text translation, zero Python dependencies.
## 功能簡述

透過 CrispASR 的 Realtime WebSocket API，將 LiveTranslate 擷取的音訊交由 ASR model進行語音辨識，並完全使用 FireRedVAD 判斷語音起止及靜音斷句。

- 理論上支援接入 CrispASR 支持的148 backends下的所有模型
- torch 滾出我的世界。模型外requirements下載大小小於1G（包括CrispASR）
- 靜音斷句由 CrispASR 的 FireRedVAD 負責，不使用 LiveTranslate 內建的 VAD、靜音斷句、yasbd-lib及信心度（Confidence）判斷。
- 只做了非串流辨識（commit-only）的支持，LiveTranslate 僅處理最終辨識結果，不進行增量 ASR 或臨時字幕預覽。

## 安裝與配置

### 安裝
#### Livetranslate 依賴
`install.bat`，選`2`：

```text
[1] Normal (all ASR engines)
[2] CrispASR (client dependencies only)
```

#### CrispASR
下載[CrispASR](https://github.com/CrispStrobe/CrispASR/releases/latest)
與你想要用的模型的CrispASR版GGUF（絕大多數來自[CrispStrobe](https://huggingface.co/cstr)）
如目前日語最強ASR [Haas-ja-v1.0](https://huggingface.co/cstr/Haas-ja-v1.0-GGUF/tree/main)

啓動命令示例：
cmd:
```cmd
"I:\Subtitle Edit\CrispASR\crispasr.exe" --server --backend haas -m "I:\Subtitle Edit\CrispASR\models\haas-ja-v1.0-q8_0.gguf" --vad --vad-model "I:\Subtitle Edit\CrispASR\models\firered-vad.gguf" -vsd 300 --port 8080 --ws-port 8081
```
powershell:
```powershell
& "I:\Subtitle Edit\CrispASR\crispasr.exe" --server --backend haas -m "I:\Subtitle Edit\CrispASR\models\haas-ja-v1.0-q8_0.gguf" --vad --vad-model "I:\Subtitle Edit\CrispASR\models\firered-vad.gguf" -vsd 300 --port 8080 --ws-port 8081
```
`-vsd`（VAD minimum silence duration）用於調整 FireRedVAD 判定語音結束所需的最短靜音時間，單位為毫秒（ms）。

推薦設定：`-vsd 300`（300 ms）。

### 啟動 LiveTranslate 並配置翻譯 API
本地部署的翻譯模型推薦
[plamo-3-translate-2b-Q4_K_M](https://huggingface.co/pfnet/plamo-3-translate-2b-GGUF/blob/main/plamo-3-translate-2b-Q4_K_M.gguf)
[Hy-MT3-1.8B-Q8_0](https://huggingface.co/tencent/Hy-MT3-1.8B-GGUF/blob/main/Hy-MT3-1.8B-Q8_0.gguf)

我個人有使用[flores_plus](https://huggingface.co/datasets/openlanguagedata/flores_plus)稍微測試過兩者的英譯中水平
使用的是[eng_Latn](https://huggingface.co/datasets/openlanguagedata/flores_plus/blob/main/devtest/eng_Latn.jsonl)與[cmn_Hant](https://huggingface.co/datasets/openlanguagedata/flores_plus/blob/main/devtest/cmn_Hant.jsonl)
沒測簡中

| 評測指標    | Hy-MT   | PLaMo-3     | 絕對分差    | 相對提升    |
| ------- | ------- | ----------- | ------- | ------- |
| chrF    | 30.7367 | **33.0685** | +2.3318 | +7.59%  |
| chrF++  | 23.7840 | **28.1629** | +4.3789 | +18.41% |
| BLEU_zh | 34.5848 | **37.4151** | +2.8303 | +8.18%  |

| 評測指標   | Hy-MT      | PLaMo-3        | 延遲降低   |
| ------ | ---------- | -------------- | ------ |
| 平均延遲   | 160.441 ms | **134.733 ms** | 16.02% |
| 中位數延遲  | 153.354 ms | **127.550 ms** | 16.83% |
| P95 延遲 | 244.928 ms | **204.816 ms** | 16.38% |

結果是PLaMo 在翻譯品質、推理速度以及逐句比較上均優於 HY。不過沒搞太嚴謹和認真，參考一下就好
日譯中就更沒懸念了
但是PLaMo支持語言較少而且歐洲語言支持較差
### 配置 CrispASR 連線
默認設定如下：
| 欄位 | 設定值 |
| --- | --- |
| Engine | `CrispASR` |
| WebSocket URL | `ws://127.0.0.1:8082/v1/realtime` |

> 注意：此接入使用的是 CrispASR 的 Realtime WebSocket API，其連接埠為 `--ws-port` 指定的連接埠加 1。因此，上述啟動命令使用 `--ws-port 8081`，LiveTranslate 中應填寫 `8082`，而不是`8081`。

### Max speech（LiveTranslate）

在 `Settings → VAD / ASR → Timing → Max speech` 中調整：

- 預設值：`8.0 s`
- 可調範圍：`2.0–30.0 s`
- 支援運行期間即時調整，無須重新啟動 LiveTranslate 或 CrispASR。

當 FireRedVAD 回報語音開始後，LiveTranslate 依已傳送的音訊長度計算連續語音時長。若 FireRedVAD 先判定語音結束，則由 CrispASR 自然斷句；若持續說話並達到 `Max speech`，LiveTranslate 會主動發送 commit，要求 CrispASR 辨識目前的音訊片段
