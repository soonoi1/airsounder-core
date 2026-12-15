# Airsounder Core

[![CI](https://github.com/soonoi1/airsounder-core/actions/workflows/ci.yml/badge.svg)](https://github.com/soonoi1/airsounder-core/actions/workflows/ci.yml)
[MIT](LICENSE) · Python 3.10+ · Zero runtime dependencies

Process live signed 16-bit little-endian PCM in small buffers. Extracted from the
Airsounder desktop audio pipeline, with a chunk-safe streaming resampler.
No microphone access, network calls, account or audio backend required.
The desktop apps, capture drivers, transport and session services are separate.

从 Airsounder 桌面端提取的音频处理 SDK。可以把 Breeze 的 24 kHz 单声道
PCM 流转成 48 kHz 立体声，检测峰值并压低过响的采样。无需连接设备或云服务。

## Install and run / 安装与运行

~~~sh
git clone https://github.com/soonoi1/airsounder-core.git
cd airsounder-core
python -m pip install .
python examples/tone.py
~~~

The demo writes a new one-second 48 kHz stereo file named `tone.wav`.
Delete or rename it before rerunning. No playback or recording occurs.

## Stream conversion / 流式转换

~~~python
from airsounder import Pcm16StereoResampler, pcm16_to_stereo, pcm16_soft_limit

def stereo_48k(mono_chunks):
    stream = Pcm16StereoResampler(24000, 48000)
    pending = b""
    for chunk in mono_chunks:
        data = pending + chunk
        end = len(data) // 2 * 2
        pending = data[end:]
        yield stream.process(pcm16_to_stereo(pcm16_soft_limit(data[:end]), 1))
    if pending:
        raise ValueError("Truncated mono sample")
    yield stream.finish()
~~~

Use raw PCM from the HTTP response, without a WAV header. Consume nonempty
outputs in order. Create a fresh stream per utterance.

| API | Contract |
| --- | --- |
| pcm16_peak_level(data) | Absolute peak from 0 to 1. Empty input returns 0. |
| pcm16_soft_limit(data, threshold=28000) | Compress peaks above the knee. Input must contain whole samples. |
| pcm16_to_stereo(data, channels) | Duplicate mono or take the first two channels of each complete frame. |
| Pcm16StereoResampler(source_rate, target_rate) | Interleaved stereo. process accepts partial frames. finish holds the final sample and rejects truncated frames. |

Linear interpolation has no anti-alias filter. Filter before downsampling
bandwidth-sensitive audio. This library does not handle clock drift or jitter.
重采样使用线性插值，降采样时需要按需求自行低通滤波。每条流结束时调用 finish。

## Development

~~~sh
python -m unittest discover -s tests -v
~~~

[Contribute](CONTRIBUTING.md) · [Security](SECURITY.md)
