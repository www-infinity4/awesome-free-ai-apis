# Resonance Research Phase 2 packet — Kris Dec 26, NOT pushed

Offline simulation only: in-memory synthetic PCM, own generated test
messages, deliberately weak toy ciphers on own generated data. No audio
playback, no physical signal transmission, no network, no third-party
communications or encryption touched. Existing verified modules untouched
(standalone new files; omni-index-lab not modified).

## Files
- `src/resonance_phase2.py` 15526B sha256 `d407f43b63d7f23a5588f86c029399540c9147293639e6d6c2c71a7878341f15`
- `src/test/test_resonance_phase2.py` 5246B sha256 `18163b6358549e9b0c7002fb01e95fb2fb2937e6a914aaa33da46470fad7d8ef`
- `RECEIPT.json` 2162B sha256 `eee1db61c97183510009542926c9533d48668c4bc2770e3dd5268a99e513211b`
  (reproducible examination receipt, seed 43; timing fields vary per run)

## Built
1. Synthetic musical encoder: byte -> two nibble symbols; pitch MIDI
   60+nibble, duration 0.12–0.24s (low bits), rhythm gap 0.03–0.09s
   (high bits), amplitude 0.45/0.75 (parity), combined second tone
   MIDI 84+(15-nibble) at 0.35x (complement). Max 256 bytes, 8 kHz PCM.
2. Decoder: silence segmentation, Goertzel (Fourier) pitch + second-tone
   identification, redundant-channel cross-checks (complement, duration,
   amplitude, gap), low-confidence bursts rejected not guessed.
3. Pattern recognition: Fourier spectrum scan + autocorrelation pitch and
   repeating-pattern detection.
4. Toy-cipher security tests on own data: Caesar, single-byte XOR, and
   repeating-key XOR all cracked by brute force / frequency analysis.
5. Separate operations compared in code + receipt: encoding (no secrecy),
   encryption (secrecy, toy versions weak, no tamper proof), authentication
   (HMAC-SHA256 detects tamper, hides nothing), error correction
   (Hamming(7,4) repairs 1 bit/codeword, no secrecy/origin proof).
6. Metrics: reconstruction accuracy, false positives, speed, noise
   tolerance (seeded Gaussian noise).

## Measured receipt (seed 43, this machine)
- Clean reconstruction exact: 43-byte message, 86 symbols, 165920 samples;
  all redundant-channel checks pass; 0 rejected bursts.
- Noise byte accuracy: sigma 0 / 0.02 / 0.05 / 0.10 = 100% exact;
  sigma 0.20 = 0% (decoded 8 wrong bytes) — measured failure limit.
- False positives: 0 bytes from 20 silence/noise-only trials.
- Fourier peak first symbol 330 Hz vs true 329.63 Hz; autocorrelation
  333.33 Hz, strength 0.974.
- Toy cracks: Caesar yes, XOR single yes, repeating XOR key `KEY`
  recovered. HMAC tamper detected. Hamming(7,4) all 16x7 single-bit
  errors corrected.
- Speed: encode ~0.07s, decode ~0.38s, toy cracks ~0.05s (43-byte msg).

## Tests
`python3 -m unittest discover -s src/test` — **16/16 pass** (~6.6s here;
includes full 0–255 byte roundtrip, noise, false positives, Fourier,
autocorrelation, toy ciphers, HMAC, Hamming, receipt).
CLI: `python3 src/resonance_phase2.py --receipt RECEIPT.json`

## Verified vs hypothesis / honest limits
- Verified: only this synthetic codec + toy ciphers on own generated data.
- Not verified: any claim about resonance in nature, real-world signal
  channels, or real cryptography. Encoding is not encryption; the musical
  codebook is public in the source, so it provides zero secrecy.
- Decoder assumes the encoder's timing/amplitude ranges and a quiet
  synthetic channel; sigma 0.20 noise breaks it (above). No microphone,
  speaker, room acoustics, or multi-path tested. Phone run/tap owed;
  pure stdlib Python, no numpy needed.
- Deterministic except timing fields in receipt.

## Next (Kris approval only)
Branch `resonance-phase2-dec26`, push/PR, merge only checks enumerated
pass + mergeable rechecked, verify MERGED, phone pull/run receipt.
