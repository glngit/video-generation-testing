"""
Configuration for Video Generation Application
Supports ComfyUI API-based video generation
"""
from dataclasses import dataclass, field
from typing import Optional, List


@dataclass
class ComfyUIConfig:
    """Configuration for ComfyUI API connection"""
    # Connection settings
    host: str = "127.0.0.1"
    port: int = 8188
    api_base_url: str = "http://127.0.0.1:8188"
    
    # Generation settings
    seed: int = 42
    steps: int = 20
    guidance_scale: float = 7.5
    width: int = 1280
    height: int = 720
    fps: int = 24
    motion_bucket_id: int = 127
    fps_slider: int = 6
    
    # Frame settings for video
    frame_count: int = 25
    frame_rate: int = 12
    
    # Augmentation & conditioning
    augment_conditioning_start: float = 0.0
    augment_conditioning_end: float = 0.0
    
    # Auto-progression
    auto_progression: bool = False
    progression_min: float = 0.0
    progression_max: float = 1.0
    
    # Model settings
    model_id: str = "Civitai/model/869669"  # Flux-Animate LoRA
    model_base: str = "black-forest-labs/FLUX.1-dev"  # Base model for single-frame
    remote_model_path: Optional[str] = None
    
    # Input image (for image-to-video)
    input_image_path: Optional[str] = None
    
    # Workflow template path
    workflow_template_path: Optional[str] = None
    
    @property
    def api_url(self) -> str:
        """Full API URL"""
        return f"http://{self.host}:{self.port}"
    
    def __post_init__(self):
        """Update api_base_url if host/port changed"""
        self.api_base_url = self.api_url


@dataclass
class VideoGenerationConfig:
    """Configuration class for video generation settings"""
    
    # Output directory
    output_dir: str = "output"
    
    # Model settings
    model_name: str = "default_model"
    model_path: Optional[str] = None
    
    # Generation parameters
    duration: int = 5  # seconds
    fps: int = 24
    resolution: str = "1280x720"  # "1280x720", "1920x1080"
    
    # Quality settings
    quality: str = "medium"  # low, medium, high, ultra
    
    # Logging
    log_level: str = "INFO"
    log_file: str = "video_generation.log"
    
    # ComfyUI configuration
    comfyui: ComfyUIConfig = field(default_factory=ComfyUIConfig)
    
    # API settings (if applicable)
    api_key: Optional[str] = None
    
    def __post_init__(self):
        """Validate configuration values"""
        if self.duration <= 0:
            raise ValueError("Duration must be positive")
        if self.fps <= 0:
            raise ValueError("FPS must be positive")
        if self.quality not in ["low", "medium", "high", "ultra"]:
            raise ValueError("Quality must be one of: low, medium, high, ultra")