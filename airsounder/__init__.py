"""Airsounder audio core. All buffers are interleaved, signed 16-bit little endian."""
import sys
from array import array

SOFT_LIMITER_THRESHOLD = 28000


def _pcm16_array(data: bytes) -> array:
    if len(data) % 2:
        raise ValueError("Incomplete PCM16 sample")
    samples = array("h")
    samples.frombytes(data)
    if sys.byteorder != "little":
        samples.byteswap()
    return samples


def _pcm16_bytes(samples: array) -> bytes:
    output = array("h", samples)
    if sys.byteorder != "little":
        output.byteswap()
    return output.tobytes()


def pcm16_peak_level(data: bytes) -> float:
    samples = _pcm16_array(data)
    if not samples:
        return 0.0
    return max(abs(sample) for sample in samples) / 32768


def pcm16_soft_limit(data: bytes, threshold: int = SOFT_LIMITER_THRESHOLD) -> bytes:
    samples = _pcm16_array(data)
    if not samples:
        return data

    knee = max(1, min(32766, int(threshold)))
    if max(abs(sample) for sample in samples) <= knee:
        return data

    limit_range = 32767 - knee
    limited = array("h")
    for sample in samples:
        sign = -1 if sample < 0 else 1
        magnitude = abs(sample)
        if magnitude <= knee:
            limited.append(sample)
            continue
        over = magnitude - knee
        compressed = knee + round(limit_range * over / (over + limit_range))
        limited.append(sign * min(32767, compressed))
    return _pcm16_bytes(limited)


def pcm16_to_stereo(data: bytes, channels: int) -> bytes:
    samples = _pcm16_array(data)
    if not isinstance(channels, int) or channels < 1 or len(samples) % channels:
        raise ValueError("Expected complete frames and a positive channel count")
    if channels == 2:
        return _pcm16_bytes(samples)

    stereo = array("h")
    if channels <= 1:
        for sample in samples:
            stereo.append(sample)
            stereo.append(sample)
        return _pcm16_bytes(stereo)

    frame_count = len(samples) // channels
    for frame_index in range(frame_count):
        offset = frame_index * channels
        stereo.append(samples[offset])
        stereo.append(samples[offset + 1])
    return _pcm16_bytes(stereo)


class Pcm16StereoResampler:
    """One linear interpolator per stream. Call finish() at end of input."""

    def __init__(self, source_rate: int, target_rate: int) -> None:
        if any(type(rate) is not int or rate <= 0 for rate in (source_rate, target_rate)):
            raise ValueError("Rates must be positive integer Hz")
        self._source = source_rate
        self._target = target_rate
        self._phase = 0
        self._tail = array("h")
        self._pending = b""
        self._closed = False

    def process(self, data: bytes) -> bytes:
        """Accept any byte boundary, keeping incomplete frames for the next call."""
        if self._closed:
            raise RuntimeError("Stream already finished")
        data = self._pending + data
        end = len(data) // 4 * 4
        self._pending = data[end:]
        self._tail.extend(_pcm16_array(data[:end]))
        return self._render(False)

    def finish(self) -> bytes:
        """Hold the last frame through its duration. Reject truncated input."""
        if self._pending:
            raise ValueError("Incomplete stereo frame")
        self._closed = True
        return self._render(True)

    def _render(self, final: bool) -> bytes:
        samples = self._tail
        frames = len(samples) // 2
        output = array("h")
        # Integer phase preserves the sample grid across arbitrary chunk sizes.
        while self._phase < (frames if final else frames - 1) * self._target:
            base, fraction = divmod(self._phase, self._target)
            nxt = min(base + 1, frames - 1)
            for channel in (0, 1):
                x = samples[base * 2 + channel]
                y = samples[nxt * 2 + channel]
                output.append(round(x + (y - x) * fraction / self._target))
            self._phase += self._source
        consumed = min(frames, self._phase // self._target)
        self._tail = samples[2 * consumed:]
        self._phase -= consumed * self._target
        return _pcm16_bytes(output)
