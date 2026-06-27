"""
Command-line interface for video generation application
"""
import argparse
import sys
import os
from pathlib import Path

# Add current directory to Python path to ensure imports work
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from main import VideoGenerator, VideoGenerationConfig

def create_parser():
    """Create argument parser for command-line interface"""
    parser = argparse.ArgumentParser(
        description="Video Generation Application",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python cli.py --prompt "A beautiful sunset" --duration 5
  python cli.py --batch-file prompts.txt
  python cli.py --help
        """
    )
    
    # Main arguments
    parser.add_argument(
        '--prompt',
        type=str,
        help='Text prompt for video generation'
    )
    
    parser.add_argument(
        '--duration',
        type=int,
        default=5,
        help='Duration of the video in seconds (default: 5)'
    )
    
    parser.add_argument(
        '--batch-file',
        type=str,
        help='Path to file containing multiple prompts (one per line)'
    )
    
    parser.add_argument(
        '--output-dir',
        type=str,
        default='output',
        help='Output directory for generated videos (default: output)'
    )
    
    parser.add_argument(
        '--log-level',
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'],
        default='INFO',
        help='Logging level (default: INFO)'
    )
    
    parser.add_argument(
        '--quality',
        choices=['low', 'medium', 'high', 'ultra'],
        default='medium',
        help='Video quality (default: medium)'
    )
    
    return parser

def read_prompts_from_file(file_path):
    """Read prompts from a text file, one per line"""
    try:
        with open(file_path, 'r') as f:
            prompts = [line.strip() for line in f if line.strip()]
        return prompts
    except Exception as e:
        print(f"Error reading prompts file: {e}")
        return []

def main():
    """Main CLI function"""
    parser = create_parser()
    args = parser.parse_args()
    
    # Create configuration
    config = VideoGenerationConfig()
    config.output_dir = args.output_dir
    config.log_level = args.log_level
    config.quality = args.quality
    
    # Initialize generator
    generator = VideoGenerator(config)
    
    try:
        if args.prompt:
            # Single video generation
            print(f"Generating video with prompt: {args.prompt}")
            result = generator.generate_video(
                prompt=args.prompt,
                duration=args.duration
            )
            
            if result:
                print(f"Video generated successfully: {result}")
            else:
                print("Failed to generate video")
                return 1
                
        elif args.batch_file:
            # Batch generation
            print(f"Reading prompts from: {args.batch_file}")
            prompts = read_prompts_from_file(args.batch_file)
            
            if not prompts:
                print("No prompts found in file")
                return 1
                
            print(f"Generating {len(prompts)} videos...")
            batch_results = generator.batch_generate(prompts, duration=args.duration)
            
            print(f"Batch results - Successful: {len(batch_results['successful'])}, Failed: {len(batch_results['failed'])}")
            print(f"Total time: {batch_results['duration']:.2f}s")
            
        else:
            # Show help if no arguments provided
            parser.print_help()
            return 0
            
    except KeyboardInterrupt:
        print("\nOperation cancelled by user")
        return 1
    except Exception as e:
        print(f"Error in CLI execution: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())