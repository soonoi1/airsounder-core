"""Write a synthetic 440 Hz tone to a new stereo file. No audio device needed."""
import math
import struct
import wave

from airsounder import Pcm16StereoResampler, pcm16_to_stereo

if __name__ == "__main__":
    stream = Pcm16StereoResampler(24000, 48000)
    with open("tone.wav", "xb") as file, wave.open(file, "wb") as output:
        output.setparams((2, 2, 48000, 0, "NONE", "PCM"))
        for start in range(0, 24000, 240):
            mono = struct.pack("<240h", *(
                round(4000 * math.sin(2 * math.pi * 440 * i / 24000))
                for i in range(start, start + 240)))
            output.writeframesraw(stream.process(pcm16_to_stereo(mono, 1)))
        output.writeframes(stream.finish())
