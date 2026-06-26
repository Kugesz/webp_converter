# Image Converter

A Python utility to batch convert and resize images while maintaining aspect ratio.

## Features

- Processes PNG, JPG, JPEG, and other common image formats
- Maintains original aspect ratio during resizing
- Resizes the longer side of images to 2560px
- Automatically creates a `converted` subfolder for output
- Supports batch processing of entire folders

## Requirements

- Python 3.7+
- Pillow (PIL)

## Installation

```bash
pip install -r requirements.txt
```

## Usage

```bash
python converter.py --input <path_to_input_folder> [--output <path_to_output_folder>]
```

### Arguments

- `--input` (required): Path to the folder containing images to convert
- `--output` (optional): Path where the `converted` subfolder will be created. If not specified, the `converted` subfolder will be created in the input directory.

### Examples

```bash
# Creates converted folder in the input directory
python converter.py --input ./images

# Creates converted folder in a specific output directory
python converter.py --input ./images --output ./output
```

## Output

All converted images will be saved in the `converted` subfolder with the same filename as the original.
