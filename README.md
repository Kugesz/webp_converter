# WebP Converter

Batch-convert images to WebP, with optional resizing or a file-size cap.

## Features

- Converts PNG, JPG, JPEG, GIF, BMP, TIFF, and WebP to WebP
- Walks subfolders and preserves the folder structure in the output
- Three modes: keep original dimensions, cap the longer side, or fit under a MB limit
- Writes everything into a `converted` subfolder (skipped on re-runs)

## Requirements

- Python 3.7+
- Pillow (PIL)

## Installation

```bash
pip install -r requirements.txt
```

## Usage

```bash
python converter.py --input <path_to_input_folder> [--output <path>] [--mode keep-size|resize|max-mb] [--max-size N] [--max-mb N]
```

### Arguments

- `--input` (required): Folder containing images to convert
- `--output` (optional): Where the `converted` subfolder is created (default: input folder)
- `--mode` (optional): `keep-size`, `resize` (default), or `max-mb`
- `--max-size` (optional): Max longer-side length in pixels for `resize` mode (default: 2560)
- `--max-mb` (optional): Max output size in MB for `max-mb` mode (default: 1)

### Modes

| Mode        | Behavior                                                                   |
| ----------- | -------------------------------------------------------------------------- |
| `keep-size` | Convert to WebP without changing dimensions                                |
| `resize`    | Shrink so the longer side is at most `--max-size` (aspect ratio preserved) |
| `max-mb`    | Shrink (and if needed lower quality) so each WebP is at most `--max-mb`    |

### Examples

```bash
# Resize (default): longer side ≤ 2560px
python converter.py --input ./images

# Keep original dimensions
python converter.py --input ./images --mode keep-size

# Custom max dimension
python converter.py --input ./images --mode resize --max-size 1920

# Fit each file under 0.5 MB
python converter.py --input ./images --mode max-mb --max-mb 0.5

# Custom output location
python converter.py --input ./images --output ./output --mode keep-size
```

## Output

Converted images are saved as `.webp` under `converted/`, mirroring the input folder tree.
