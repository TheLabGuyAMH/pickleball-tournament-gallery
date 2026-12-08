# Lower-memory Rust RAW color correction

Test a Rust implementation of the neutral color-correction pass in [the RAW finisher](../../scripts/raw/finalize.py). The goal is to lower peak memory when running batch exports with the same photo appearance.

## Benchmark

Both implementations processed the same synthetic 16-bit RGB images in 64-row strips with four workers. Times are medians from seven samples per implementation on Linux x86-64, using Rust 1.100.1. Peak process memory was measured separately.

| Test image | NumPy | Rust |
|---|---:|---:|
| 3,840 × 2,160 | 109 ms / 217 MiB | 112 ms / 145 MiB |
| 6,144 × 3,456 | 299 ms / 480 MiB | 266 ms / 367 MiB |

Per-channel output matched within the benchmark’s stated normalized tolerance. The matched typical run shows a memory improvement with similar throughput. The benchmark measures the color stage only. It leaves TIFF decoding, final JPEG comparison, and batch export time unverified.

## Proposed change

- Keep the [RAW development pipeline](../../scripts/raw/develop.sh) and current TIFF-to-JPEG contract. Apply the existing crop and neutral-sample rules, then process bounded strips with the same conversion between encoded and linear RGB. Keep the current implementation available during parity testing.
- Keep RawTherapee, export-size selection, sharpening, color profile, 4:4:4 JPEG settings, and metadata handling at their existing boundaries.
- Measure an equivalent four-worker Python control so memory and time effects can be attributed to the port and its data handling.

## Acceptance checks

- Compare generated JPEGs on representative cropped and uncropped photos, including skin tones, highlights, saturated colors and images with too few neutral samples. Check channel tolerances and inspect any visible differences.
- Verify exact image dimensions, ICC profile, required EXIF fields and location metadata removal. Confirm that held-back inputs still skip and originals are only read.
- Run a representative batch through the normal local export path to a temporary output directory. Compare elapsed time and peak memory without publishing or changing existing gallery files.
