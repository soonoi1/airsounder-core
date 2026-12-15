import math
import struct
import unittest

from airsounder import (pcm16_peak_level, pcm16_soft_limit,
                        pcm16_to_stereo, Pcm16StereoResampler)


def pcm(*values):
    return struct.pack(f"<{len(values)}h", *values)


class CoreTests(unittest.TestCase):
    def test_peak(self):
        self.assertEqual(pcm16_peak_level(b""), 0)
        self.assertEqual(pcm16_peak_level(pcm(-32768, 1)), 1)

    def test_knee(self):
        self.assertEqual(pcm16_soft_limit(pcm(28000)), pcm(28000))
        left, right = struct.unpack("<hh", pcm16_soft_limit(pcm(-32000, 32000)))
        self.assertTrue(28000 < right < 32000)
        self.assertEqual(-left, right)

    def test_channels(self):
        self.assertEqual(pcm16_to_stereo(pcm(1, 2), 1), pcm(1, 1, 2, 2))
        self.assertEqual(pcm16_to_stereo(pcm(1, 2, 3), 3), pcm(1, 2))
        with self.assertRaises(ValueError):
            pcm16_to_stereo(pcm(1), 2)

    def test_interpolation(self):
        r = Pcm16StereoResampler(24000, 48000)
        self.assertEqual(r.process(pcm(0, 0, 8, -8)) + r.finish(),
                         pcm(0, 0, 4, -4, 8, -8, 8, -8))
        self.assertEqual(r.finish(), b"")
        with self.assertRaises(RuntimeError):
            r.process(b"")

    def test_chunks(self):
        data = pcm(*range(2018))
        for src, dst in [(44100, 48000), (48000, 8000), (48000, 44100), (1, 1)]:
            r = Pcm16StereoResampler(src, dst)
            expected = r.process(data) + r.finish()
            self.assertEqual(len(expected), math.ceil(1009 * dst / src) * 4)
            if src == dst:
                self.assertEqual(expected, data)
            for size in [1, 7, 128, 513]:
                r = Pcm16StereoResampler(src, dst)
                out = b"".join(r.process(data[i:i+size]) for i in range(0, len(data), size))
                self.assertEqual(out + r.finish(), expected)

    def test_errors(self):
        with self.assertRaises(ValueError):
            Pcm16StereoResampler(0, 1)
        r = Pcm16StereoResampler(1, 1)
        r.process(b"x")
        with self.assertRaises(ValueError):
            r.finish()
