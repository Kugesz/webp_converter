#!/usr/bin/env python3
"""
Image Converter - Resizes images while maintaining aspect ratio.

Processes images in a folder and resizes them so the longer side is 2560px,
maintaining the original aspect ratio. Output is saved to a 'converted' subfolder.
"""

import os
import argparse
import sys
from pathlib import Path
from PIL import Image


# Supported image formats
SUPPORTED_FORMATS = {'.png', '.jpg', '.jpeg', '.gif', '.bmp', '.tiff', '.webp'}


def get_image_files(folder_path):
    """
    Get all supported image files from the specified folder.
    
    Args:
        folder_path (str): Path to the folder containing images
        
    Returns:
        list: List of image file paths
    """
    folder = Path(folder_path)
    
    if not folder.exists():
        raise FileNotFoundError(f"Folder not found: {folder_path}")
    
    if not folder.is_dir():
        raise NotADirectoryError(f"Path is not a directory: {folder_path}")
    
    image_files = [
        f for f in folder.iterdir() 
        if f.is_file() and f.suffix.lower() in SUPPORTED_FORMATS
    ]
    
    return sorted(image_files)


def resize_image(image_path, max_size=2560):
    """
    Resize an image so the longer side is max_size pixels while maintaining aspect ratio.
    
    Args:
        image_path (Path): Path to the image file
        max_size (int): Maximum size for the longer side (default: 2560)
        
    Returns:
        Image: Resized PIL Image object
    """
    try:
        img = Image.open(image_path)
        
        # Get original dimensions
        width, height = img.size
        
        # Determine the longer side
        longer_side = max(width, height)
        
        # If image is already smaller than or equal to max_size, return it as is
        if longer_side <= max_size:
            return img
        
        # Calculate the scaling factor
        scale_factor = max_size / longer_side
        
        # Calculate new dimensions
        new_width = int(width * scale_factor)
        new_height = int(height * scale_factor)
        
        # Resize using high-quality resampling
        resized_img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
        
        return resized_img
        
    except Exception as e:
        raise Exception(f"Error processing image {image_path}: {str(e)}")


def convert_images(input_folder, output_folder=None):
    """
    Convert and resize all images in the input folder.
    
    Args:
        input_folder (str): Path to the folder containing images
        output_folder (str): Path where the 'converted' subfolder will be created.
                            If None, uses the input folder.
    """
    # Get the base output folder
    if output_folder is None:
        output_folder = input_folder
    
    # Create the 'converted' subfolder
    converted_folder = Path(output_folder) / 'converted'
    converted_folder.mkdir(parents=True, exist_ok=True)
    
    # Get all image files
    image_files = get_image_files(input_folder)
    
    if not image_files:
        print(f"No image files found in {input_folder}")
        return
    
    print(f"Found {len(image_files)} image(s) to convert")
    print(f"Output folder: {converted_folder}\n")
    
    successful = 0
    failed = 0
    
    for idx, image_path in enumerate(image_files, 1):
        try:
            print(f"[{idx}/{len(image_files)}] Processing: {image_path.name}...", end=" ")
            
            # Resize the image
            resized_img = resize_image(image_path)
            
            # Save to converted folder
            output_path = converted_folder / image_path.name
            resized_img.save(output_path, quality=95)
            
            # Get file sizes for info
            original_size = image_path.stat().st_size / 1024  # KB
            output_size = output_path.stat().st_size / 1024  # KB
            
            print(f"✓ ({resized_img.width}x{resized_img.height}, "
                  f"{original_size:.1f}KB → {output_size:.1f}KB)")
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
        description="Convert and resize images while maintaining aspect ratio.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --input ./images
  %(prog)s --input ./images --output ./output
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
    
    args = parser.parse_args()
    
    try:
        convert_images(args.input, args.output)
    except Exception as e:
        print(f"Error: {str(e)}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
