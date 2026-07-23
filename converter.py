#!/usr/bin/env python3
"""
Image Converter - Converts images to WebP.

Processes images in a folder (including subfolders). Supports three modes:
  - keep-size: convert to WebP without changing dimensions
  - resize: shrink so the longer side is at most 2560px (aspect ratio preserved)
  - max-mb: shrink (and if needed lower quality) so the WebP stays under a MB limit

Output is saved as WebP in a 'converted' subfolder, preserving the original
folder structure.
"""

import argparse
import io
import sys
from pathlib import Path
from PIL import Image


# Supported image formats
SUPPORTED_FORMATS = {'.png', '.jpg', '.jpeg', '.gif', '.bmp', '.tiff', '.webp'}
DEFAULT_MAX_SIZE = 2560
DEFAULT_MAX_MB = 1.0
DEFAULT_QUALITY = 95
MIN_LONGER_SIDE = 320


def get_image_files(folder_path, exclude_path=None):
    """
    Get all supported image files from the specified folder and its subfolders.
    
    Args:
        folder_path (str): Path to the folder containing images
        exclude_path (Path, optional): Directory to skip (e.g. the output folder)
        
    Returns:
        list: List of image file paths
    """
    folder = Path(folder_path).resolve()
    exclude = Path(exclude_path).resolve() if exclude_path else None
    
    if not folder.exists():
        raise FileNotFoundError(f"Folder not found: {folder_path}")
    
    if not folder.is_dir():
        raise NotADirectoryError(f"Path is not a directory: {folder_path}")
    
    image_files = []
    for f in folder.rglob('*'):
        if not f.is_file() or f.suffix.lower() not in SUPPORTED_FORMATS:
            continue
        if exclude and (exclude in f.parents or f == exclude):
            continue
        image_files.append(f)
    
    return sorted(image_files)


def load_image(image_path):
    """Open an image without changing its dimensions."""
    try:
        return Image.open(image_path)
    except Exception as e:
        raise Exception(f"Error processing image {image_path}: {str(e)}")


def resize_image(image_path, max_size=DEFAULT_MAX_SIZE):
    """
    Resize an image so the longer side is max_size pixels while maintaining aspect ratio.
    
    Args:
        image_path (Path): Path to the image file
        max_size (int): Maximum size for the longer side (default: 2560)
        
    Returns:
        Image: Resized PIL Image object
    """
    img = load_image(image_path)
    width, height = img.size
    longer_side = max(width, height)

    # If image is already smaller than or equal to max_size, return it as is
    if longer_side <= max_size:
        return img

    scale_factor = max_size / longer_side
    new_width = int(width * scale_factor)
    new_height = int(height * scale_factor)

    return img.resize((new_width, new_height), Image.Resampling.LANCZOS)


def prepare_for_webp(img):
    """Convert image to a mode suitable for WebP export."""
    if img.mode in ('RGBA', 'LA') or (img.mode == 'P' and 'transparency' in img.info):
        return img.convert('RGBA')
    return img.convert('RGB')


def save_as_webp(img, output_path, quality=DEFAULT_QUALITY, method=4):
    """Save an image as WebP.

    method: encoder effort 0–6 (higher = slower, slightly smaller). Default 4
    is a good balance; 6 is extremely slow on large keep-size photos.
    """
    prepare_for_webp(img).save(
        output_path, format='WEBP', quality=quality, method=method
    )


def encode_webp_bytes(img, quality=DEFAULT_QUALITY, method=4):
    """Encode an image to WebP and return the raw bytes."""
    buf = io.BytesIO()
    prepare_for_webp(img).save(buf, format='WEBP', quality=quality, method=method)
    return buf.getvalue()


def fit_under_mb(img, max_mb=DEFAULT_MAX_MB, quality=DEFAULT_QUALITY, method=4):
    """
    Resize (and if needed lower quality) so the WebP is at most max_mb megabytes.

    Uses binary search on the longer side, then reduces quality if still too large
    at the minimum dimension.

    Returns:
        tuple: (processed PIL Image, webp bytes, quality used)
    """
    max_bytes = int(max_mb * 1024 * 1024)
    width, height = img.size
    longer = max(width, height)

    data = encode_webp_bytes(img, quality=quality, method=method)
    if len(data) <= max_bytes:
        return img, data, quality

    lo, hi = MIN_LONGER_SIDE, longer - 1
    best_img = None
    best_data = None

    while lo <= hi:
        mid = (lo + hi) // 2
        scale = mid / longer
        new_w = max(1, int(width * scale))
        new_h = max(1, int(height * scale))
        resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
        data = encode_webp_bytes(resized, quality=quality, method=method)

        if len(data) <= max_bytes:
            best_img, best_data = resized, data
            lo = mid + 1
        else:
            hi = mid - 1

    if best_img is not None:
        return best_img, best_data, quality

    # Still over limit at minimum size — drop quality until it fits
    scale = MIN_LONGER_SIDE / longer
    new_w = max(1, int(width * scale))
    new_h = max(1, int(height * scale))
    resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)

    for q in range(quality - 5, 9, -5):
        data = encode_webp_bytes(resized, quality=q, method=method)
        if len(data) <= max_bytes:
            return resized, data, q

    data = encode_webp_bytes(resized, quality=10, method=method)
    return resized, data, 10


def convert_images(
    input_folder,
    output_folder=None,
    mode='resize',
    max_size=DEFAULT_MAX_SIZE,
    max_mb=DEFAULT_MAX_MB,
):
    """
    Convert all images in the input folder to WebP.
    
    Args:
        input_folder (str): Path to the folder containing images
        output_folder (str): Path where the 'converted' subfolder will be created.
                            If None, uses the input folder.
        mode (str): 'keep-size', 'resize', or 'max-mb'
        max_size (int): Max longer-side length when mode is 'resize'
        max_mb (float): Max output file size in MB when mode is 'max-mb'
    """
    input_path = Path(input_folder).resolve()
    
    if output_folder is None:
        output_folder = input_folder
    
    converted_folder = Path(output_folder).resolve() / 'converted'
    converted_folder.mkdir(parents=True, exist_ok=True)
    
    image_files = get_image_files(input_path, exclude_path=converted_folder)
    
    if not image_files:
        print(f"No image files found in {input_folder}")
        return
    
    if mode == 'keep-size':
        mode_label = "keep-size (original dimensions)"
    elif mode == 'max-mb':
        mode_label = f"max-mb (target ≤ {max_mb:g} MB)"
    else:
        mode_label = f"resize (max longer side {max_size}px)"

    print(f"Found {len(image_files)} image(s) to convert")
    print(f"Mode: {mode_label}")
    print(f"Output folder: {converted_folder}\n")
    
    successful = 0
    failed = 0
    
    for idx, image_path in enumerate(image_files, 1):
        try:
            relative_path = image_path.relative_to(input_path)
            print(f"[{idx}/{len(image_files)}] Processing: {relative_path}...", end=" ", flush=True)
            
            output_path = (converted_folder / relative_path).with_suffix('.webp')
            output_path.parent.mkdir(parents=True, exist_ok=True)

            if mode == 'max-mb':
                processed_img, webp_data, used_quality = fit_under_mb(
                    load_image(image_path), max_mb=max_mb
                )
                output_path.write_bytes(webp_data)
            elif mode == 'keep-size':
                processed_img = load_image(image_path)
                save_as_webp(processed_img, output_path)
                used_quality = DEFAULT_QUALITY
            else:
                processed_img = resize_image(image_path, max_size=max_size)
                save_as_webp(processed_img, output_path)
                used_quality = DEFAULT_QUALITY
            
            # Get file sizes for info
            original_size = image_path.stat().st_size / 1024  # KB
            output_size = output_path.stat().st_size / 1024  # KB
            output_mb = output_size / 1024
            
            quality_note = (
                f", q={used_quality}"
                if mode == 'max-mb' and used_quality != DEFAULT_QUALITY
                else ""
            )
            print(
                f"✓ ({processed_img.width}x{processed_img.height}{quality_note}, "
                f"{original_size:.1f}KB → {output_size:.1f}KB / {output_mb:.2f}MB)"
            )
            successful += 1
            
        except Exception as e:
            print(f"✗ Error: {str(e)}")
            failed += 1
    
    print(f"\n{'='*60}")
    print(f"Conversion complete!")
    print(f"Successful: {successful}")
    print(f"Failed: {failed}")
    print(f"Output location: {converted_folder}")


def main():
    """Main entry point for the script."""
    parser = argparse.ArgumentParser(
        description="Convert images to WebP, optionally resizing while maintaining aspect ratio.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Modes:
  keep-size  Convert to WebP without changing image dimensions
  resize     Shrink images so the longer side is at most --max-size (default: 2560)
  max-mb     Shrink (and if needed lower quality) so each WebP is at most --max-mb

Examples:
  %(prog)s --input ./images --mode keep-size
  %(prog)s --input ./images --mode resize
  %(prog)s --input ./images --mode resize --max-size 1920
  %(prog)s --input ./images --mode max-mb --max-mb 1
  %(prog)s --input ./images --mode max-mb --max-mb 0.5
  %(prog)s --input ./images --output ./output --mode keep-size
        """
    )
    
    parser.add_argument(
        '--input',
        type=str,
        required=True,
        help='Path to the folder containing images to convert'
    )
    
    parser.add_argument(
        '--output',
        type=str,
        default=None,
        help='Path where the converted subfolder will be created (default: input folder)'
    )
    
    parser.add_argument(
        '--mode',
        type=str,
        choices=['keep-size', 'resize', 'max-mb'],
        default='resize',
        help='Conversion mode: keep-size, resize, or max-mb (default: resize)'
    )
    
    parser.add_argument(
        '--max-size',
        type=int,
        default=DEFAULT_MAX_SIZE,
        help=f'Maximum longer-side length in pixels when using resize mode (default: {DEFAULT_MAX_SIZE})'
    )

    parser.add_argument(
        '--max-mb',
        type=float,
        default=DEFAULT_MAX_MB,
        help=f'Maximum output file size in MB when using max-mb mode (default: {DEFAULT_MAX_MB:g})'
    )
    
    args = parser.parse_args()

    if args.mode == 'max-mb' and args.max_mb <= 0:
        parser.error('--max-mb must be greater than 0')
    
    try:
        convert_images(
            args.input,
            args.output,
            mode=args.mode,
            max_size=args.max_size,
            max_mb=args.max_mb,
        )
    except Exception as e:
        print(f"Error: {str(e)}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
