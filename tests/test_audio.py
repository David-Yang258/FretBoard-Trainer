import io
import unittest
import wave

from fretboard_trainer.app import AudioPlayer


class AudioSynthesisTests(unittest.TestCase):
    def test_plucked_tone_is_valid_nontrivial_wav(self) -> None:
        audio = AudioPlayer._pluck_wav(40, 620)
        self.assertTrue(audio.startswith(b"RIFF"))
        with wave.open(io.BytesIO(audio), "rb") as wav_file:
            self.assertEqual(wav_file.getnchannels(), 1)
            self.assertEqual(wav_file.getsampwidth(), 2)
            self.assertEqual(wav_file.getframerate(), 22_050)
            self.assertGreater(wav_file.getnframes(), 10_000)


if __name__ == "__main__":
    unittest.main()
