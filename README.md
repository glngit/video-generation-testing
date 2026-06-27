# Video Generation Application

A production-ready, modular Python application for generating videos from text prompts.

## Features

- **Modular Design**: Clean separation of concerns with configuration, logging, and core functionality
- **Error Handling**: Comprehensive error handling and logging throughout the application
- **Batch Processing**: Support for generating multiple videos in batch mode
- **Command-Line Interface**: Easy-to-use CLI for running video generation tasks
- **Configuration Management**: Flexible configuration system for different environments
- **Production Ready**: Follows Python best practices and packaging standards

## Installation

### Prerequisites

- Python 3.7 or higher
- pip (Python package installer)

### Install from Source

1. Clone or download this repository
2. Navigate to the project directory
3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Install the application in development mode (optional):

```bash
pip install -e .
```

## Usage

### Command-Line Interface

The application provides a command-line interface for easy execution:

#### Single Video Generation

```bash
python cli.py --prompt "A beautiful sunset over the ocean" --duration 5
```

#### Batch Processing

Create a text file with one prompt per line (e.g., `prompts.txt`):

```
A cat playing with a ball
A dog running in the park
A bird flying in the sky
```

Then run:

```bash
python cli.py --batch-file prompts.txt --duration 3
```

#### Additional Options

```bash
python cli.py --prompt "Your prompt" \
              --duration 5 \
              --output-dir "./my_videos" \
              --log-level DEBUG \
              --quality high
```

### Programmatic Usage

You can also use the application programmatically:

```python
from main import VideoGenerator, VideoGenerationConfig

# Configure the generator
config = VideoGenerationConfig()
config.output_dir = "my_videos"
config.log_level = "INFO"

# Initialize generator
generator = VideoGenerator(config)

# Generate a single video
result = generator.generate_video(
    prompt="A beautiful sunset",
    duration=5
)

# Generate multiple videos in batch
prompts = ["Prompt 1", "Prompt 2", "Prompt 3"]
batch_results = generator.batch_generate(prompts, duration=3)
```

## Project Structure

```
video-generation-app/
├── main.py              # Main application logic and entry point
├── cli.py               # Command-line interface
├── config.py            # Configuration management
├── logger.py            # Logging setup
├── requirements.txt     # Python dependencies
├── setup.py             # Package setup
├── README.md            # This file
└── output/              # Default output directory (created automatically)
```

## Configuration

The application uses a `VideoGenerationConfig` class to manage settings:

- `output_dir`: Directory where generated videos will be saved
- `log_level`: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
- `log_file`: Path to log file
- `duration`: Default video duration in seconds
- `quality`: Video quality setting (low, medium, high, ultra)

## Error Handling

The application includes comprehensive error handling:

- Input validation for all parameters
- Try-catch blocks around critical operations
- Detailed logging of errors and warnings
- Graceful degradation when errors occur

## Logging

All operations are logged to both console and file:

- `video_generation.log` (default log file)
- Console output with timestamps and severity levels

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## License

MIT License

## Acknowledgements

This application provides a foundation for video generation that can be extended with specific video generation models such as:
- Stable Video Diffusion
- Runway ML
- Pika Labs
- Other AI video generation tools

The modular design allows easy integration with any of these platforms.