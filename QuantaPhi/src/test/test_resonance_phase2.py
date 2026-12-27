import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import resonance_phase2 as r


class TestMusicalCodec(unittest.TestCase):
    def test_clean_roundtrip(self):
        for msg in (b"", b"A", b"Bubbles", b"hello resonance 123!",
                    bytes(range(256))):
            pcm, _ = r.encode(msg)
            out, report = r.decode(pcm)
            self.assertEqual(out, msg)
            self.assertEqual(report["rejected"], 0)

    def test_redundant_channels_agree(self):
        pcm, _ = r.encode(b"Omni 43")
        _, report = r.decode(pcm)
        for s in report["symbols"]:
            self.assertTrue(all(s["checks"].values()), s)
            self.assertGreaterEqual(s["confidence"], 8.0)

    def test_symbol_params_encode_all_channels(self):
        seen = set()
        for n in range(16):
            p = r.symbol_params(n)
            seen.add(p["midi"])
            self.assertEqual(p["second_midi"], 84 + (15 - n))
            self.assertIn(p["duration"], (0.12, 0.16, 0.20, 0.24))
            self.assertIn(p["gap"], (0.03, 0.05, 0.07, 0.09))
        self.assertEqual(len(seen), 16)

    def test_oversize_rejected(self):
        with self.assertRaises(ValueError):
            r.encode(b"x" * (r.MAX_MESSAGE_BYTES + 1))

    def test_noise_tolerance(self):
        msg = b"Bubbles resonance phase two test 0123456789"
        pcm, _ = r.encode(msg)
        for sigma in (0.02, 0.05, 0.10):
            out, _ = r.decode(r.add_noise(pcm, sigma, seed=43))
            self.assertEqual(out, msg, f"sigma={sigma}")

    def test_no_false_positives_silence_or_noise(self):
        import random
        rng = random.Random(43)
        self.assertEqual(r.decode([0.0] * r.SAMPLE_RATE)[0], b"")
        for _ in range(10):
            junk = [rng.gauss(0, 0.05) for _ in range(r.SAMPLE_RATE)]
            self.assertEqual(r.decode(junk)[0], b"")


class TestFourierAutocorr(unittest.TestCase):
    def test_fourier_peak_finds_pitch(self):
        pcm, schedule = r.encode(b"\x50")  # first nibble 5 -> MIDI 65
        first = schedule[0]
        seg = pcm[first["start"]:first["start"] + first["samples"]]
        peak = max(r.spectrum_scan(seg), key=lambda fp: fp[1])[0]
        self.assertAlmostEqual(peak, first["freq"], delta=10)

    def test_autocorr_pitch(self):
        pcm, schedule = r.encode(b"\x50")
        first = schedule[0]
        seg = pcm[first["start"]:first["start"] + first["samples"]]
        freq, strength = r.autocorr_pitch(seg)
        self.assertAlmostEqual(freq, first["freq"], delta=40)
        self.assertGreater(strength, 0.5)

    def test_autocorr_repeating_pattern(self):
        pattern = [1.0, 0.0, -1.0, 0.0] * 50
        ac = r.autocorrelation(pattern, 8)
        self.assertGreater(ac[4], ac[2])
        self.assertAlmostEqual(ac[4], 0.98, delta=0.05)


class TestToyCiphersAndSeparateOps(unittest.TestCase):
    PLAIN = (b"the quick brown fox jumps over the lazy dog and then "
             b"the dog runs home through the green field at sunset ") * 3

    def test_caesar_cracked(self):
        self.assertEqual(r.crack_caesar(r.caesar(self.PLAIN, 17)), self.PLAIN)

    def test_xor_single_cracked(self):
        self.assertEqual(
            r.crack_xor_single(r.xor_bytes(self.PLAIN, b"K")), self.PLAIN)

    def test_xor_repeating_cracked(self):
        key, recovered = r.crack_xor_repeating(
            r.xor_bytes(self.PLAIN, b"KEY"), 3)
        self.assertEqual(key, b"KEY")
        self.assertEqual(recovered, self.PLAIN)

    def test_encoding_is_not_encryption(self):
        # Anyone with the public codebook decodes; no key exists to withhold.
        pcm, _ = r.encode(b"secret-ish")
        self.assertEqual(r.decode(pcm)[0], b"secret-ish")

    def test_hmac_authentication(self):
        tag = r.authenticate(b"message", b"own-test-key")
        self.assertTrue(r.verify_auth(b"message", b"own-test-key", tag))
        self.assertFalse(r.verify_auth(b"Message", b"own-test-key", tag))
        self.assertFalse(r.verify_auth(b"message", b"wrong-key", tag))

    def test_hamming74_corrects_single_bit(self):
        for n in range(16):
            code = r.hamming74_encode(n)
            self.assertEqual(r.hamming74_decode(code), (n, 0))
            for bit in range(7):
                fixed, pos = r.hamming74_decode(code ^ (1 << bit))
                self.assertEqual(fixed, n)
                self.assertNotEqual(pos, 0)


class TestReceipt(unittest.TestCase):
    def test_run_experiments(self):
        receipt = r.run_experiments(seed=43)
        self.assertTrue(receipt["offline_simulation_only"])
        self.assertTrue(receipt["clean_exact_reconstruction"])
        self.assertTrue(receipt["redundant_channel_checks_all_pass"])
        self.assertEqual(receipt["false_positive_bytes"], 0)
        self.assertTrue(all(receipt["toy_cipher_cracks"].values()))
        self.assertTrue(receipt["hmac_tamper_detected"])
        self.assertTrue(
            receipt["hamming74_all_single_bit_errors_corrected"])
        self.assertEqual(
            receipt["noise_sigma"]["0.05"]["byte_accuracy"], 1.0)
        self.assertIn("encoding", receipt["comparison"])


if __name__ == "__main__":
    unittest.main()
