"""
Video Generator using ComfyUI API
Implements real video generation via ComfyUI WebAPI
"""
import os
import sys
import time
import json
import uuid
import logging
import requests
import numpy as np
from typing import Dict, Any, Optional, List
from pathlib import Path
from datetime import datetime
import base64
import tempfile
import cv2

# Retry logic
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

# Import config
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import VideoGenerationConfig, ComfyUIConfig


class ComfyUIConnectionError(Exception):
    """Raised when cannot connect to ComfyUI API"""
    pass


class ComfyUIGenerationError(Exception):
    """Raised when video generation fails"""
    pass


class VideoGenerator:
    """
    Main class for video generation using ComfyUI API
    Supports text-to-video and image-to-video generation
    """
    
    def __init__(self, config: VideoGenerationConfig):
        """
        Initialize video generator with configuration
        
        Args:
            config: Video generation configuration
        """
        self.config = config
        self.comfyui_config = config.comfyui
        self.logger = self._setup_logger()
        self.logger.info("VideoGenerator initialized with ComfyUI API")
        
        # Session tracking
        self.current_session_id = None
        self.current_prompt_id = None
        
        # Validate connection on init (optional, can be disabled)
        self.is_connected = self._test_connection()
    
    def _setup_logger(self) -> logging.Logger:
        """Set up and configure logger"""
        logger = logging.getLogger("VideoGenerator")
        logger.setLevel(getattr(logging, self.config.log_level.upper()))
        
        if not logger.handlers:
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            
            # Console handler
            console_handler = logging.StreamHandler()
            console_handler.setLevel(getattr(logging, self.config.log_level.upper()))
            console_handler.setFormatter(formatter)
            logger.addHandler(console_handler)
            
            # File handler
            if self.config.log_file:
                log_dir = os.path.dirname(self.config.log_file)
                if log_dir:
                    os.makedirs(log_dir, exist_ok=True)
                file_handler = logging.FileHandler(self.config.log_file)
                file_handler.setLevel(getattr(logging, self.config.log_level.upper()))
                file_handler.setFormatter(formatter)
                logger.addHandler(file_handler)
        
        return logger
    
    def _test_connection(self) -> bool:
        """Test connection to ComfyUI API"""
        try:
            response = requests.get(
                f"{self.comfyui_config.api_base_url}/history",
                timeout=5
            )
            if response.status_code == 200:
                self.logger.info("Successfully connected to ComfyUI API")
                return True
            else:
                self.logger.warning(f"ComfyUI API returned status {response.status_code}")
                return False
        except requests.exceptions.ConnectionError:
            self.logger.error("Cannot connect to ComfyUI API - is the server running?")
            return False
        except Exception as e:
            self.logger.error(f"Error testing ComfyUI connection: {e}")
            return False
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((requests.exceptions.RequestException, ComfyUIConnectionError))
    )
    def _request(self, method: str, endpoint: str, **kwargs) -> requests.Response:
        """
        Make HTTP request to ComfyUI API with retry logic
        
        Args:
            method: HTTP method (GET, POST, etc.)
            endpoint: API endpoint
            **kwargs: Additional arguments for requests
            
        Returns:
            Response object
        """
        url = f"{self.comfyui_config.api_base_url}{endpoint}"
        kwargs.setdefault('timeout', 300)  # 5 minute timeout for generation
        
        try:
            response = requests.request(method, url, **kwargs)
            response.raise_for_status()
            return response
        except requests.exceptions.HTTPError as e:
            self.logger.error(f"HTTP error for {endpoint}: {e}")
            raise ComfyUIConnectionError(f"HTTP error: {e}")
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Request failed for {endpoint}: {e}")
            raise
    
    def generate_video_from_prompt(self, 
                                   prompt: str,
                                   frame_count: Optional[int] = None,
                                   seed: Optional[int] = None,
                                   **kwargs) -> Optional[str]:
        """
        Generate video from text prompt using ComfyUI API (Text-to-Video)
        
        Args:
            prompt: Text description for video generation
            frame_count: Number of frames to generate
            seed: Random seed for reproducibility
            **kwargs: Additional parameters
            
        Returns:
            Path to generated video file or None if failed
        """
        start_time = time.time()
        self.logger.info(f"Starting text-to-video generation: {prompt[:50]}...")
        
        try:
            # Use provided values or defaults from config
            frame_count = frame_count or self.comfyui_config.frame_count
            seed = seed if seed is not None else self.comfyui_config.seed
            
            # Build workflow for text-to-video
            workflow = self._build_txt_to_video_workflow(prompt, frame_count, seed)
            
            # Submit to ComfyUI
            result = self._submit_and_wait(workflow)
            
            if not result:
                self.logger.error("Generation returned no result")
                return None
            
            # Extract video from result and save
            video_path = self._save_output(result, prompt)
            
            elapsed = time.time() - start_time
            self.logger.info(f"Video generated successfully in {elapsed:.2f} seconds: {video_path}")
            return video_path
            
        except Exception as e:
            self.logger.error(f"Error generating video from prompt: {e}", exc_info=True)
            return None
    
    def generate_video_from_image(self,
                                  input_image_path: str,
                                  prompt: str = "",
                                  frame_count: Optional[int] = None,
                                  seed: Optional[int] = None,
                                  **kwargs) -> Optional[str]:
        """
        Generate video from input image using ComfyUI API (Image-to-Video)
        
        Args:
            input_image_path: Path to input image file
            prompt: Optional text prompt for guidance
            frame_count: Number of frames to generate
            seed: Random seed for reproducibility
            **kwargs: Additional parameters
            
        Returns:
            Path to generated video file or None if failed
        """
        start_time = time.time()
        self.logger.info(f"Starting image-to-video generation from: {input_image_path}")
        
        try:
            # Validate input image exists
            if not os.path.exists(input_image_image_path):
                self.logger.error(f"Input image not found: {input_image_path}")
                return None
            
            frame_count = frame_count or self.comfyui_config.frame_count
            seed = seed if seed is not None else self.comfyui_config.seed
            
            # Load and encode image
            image_data = self._load_image_as_base64(input_image_path)
            
            # Build workflow for image-to-video
            workflow = self._build_img_to_video_workflow(
                input_image_path, image_data, prompt, frame_count, seed
            )
            
            # Submit to ComfyUI
            result = self._submit_and_wait(workflow)
            
            if not result:
                self.logger.error("Generation returned no result")
                return None
            
            # Extract video from result and save
            video_path = self._save_output(result, prompt or "img2vid")
            
            elapsed = time.time() - start_time
            self.logger.info(f"Video generated successfully in {elapsed:.2f} seconds: {video_path}")
            return video_path
            
        except Exception as e:
            self.logger.error(f"Error generating video from image: {e}", exc_info=True)
            return None
    
    def _build_txt_to_video_workflow(self, prompt: str, frame_count: int, seed: int) -> dict:
        """
        Build ComfyUI workflow for text-to-video generation
        
        Args:
            prompt: Text prompt for video generation
            frame_count: Number of frames to generate
            seed: Random seed
            
        Returns:
            Workflow dictionary for ComfyUI API
        """
        # Quality-based settings
        quality_settings = self._get_quality_settings()
        
        workflow = {
            "3": {
                "class_type": "KSampler",
                "inputs": {
                    "cfg": self.comfyui_config.guidance_scale,
                    "denoise": 1.0,
                    "latent_image": [
                        "7",
                        0
                    ],
                    "model": [
                        "4",
                        0
                    ],
                    "negative": [
                        "6",
                        0
                    ],
                    "positive": [
                        "6",
                        0
                    ],
                    "sampler_name": quality_settings["sampler"],
                    "scheduler": quality_settings["scheduler"],
                    "seed": seed,
                    "steps": quality_settings["steps"]
                }
            },
            "4": {
                "class_type": "CheckpointLoaderWithDownload",
                "inputs": {
                    "ckpt_hash_link": self.comfyui_config.model_base
                }
            },
            "5": {
                "class_type": "VAEDecode",
                "inputs": {
                    "samples": [
                        "3",
                        0
                    ],
                    "vae": [
                        "4",
                        2
                    ]
                }
            },
            "6": {
                "class_type": "CLIPTextEncode",
                "inputs": {
                    "clip": [
                        "4",
                        1
                    ],
                    "text": prompt
                }
            },
            "7": {
                "class_type": "EmptyLatentImage",
                "inputs": {
                    "batch_size": 1,
                    "height": self.comfyui_config.height,
                    "width": self.comfyui_config.width
                }
            },
            "8": {
                "class_type": "SaveAnimatedWEBP",
                "inputs": {
                    "filename_prefix": "video_output",
                    "format": "image/webp",
                    "images": [
                        "5",
                        0
                    ],
                    "loop": 0,
                    "speed": self.comfyui_config.frame_rate,
                    "quality": quality_settings["webp_quality"],
                    "sub_dir": {
                        "copy_prefix": "",
                        "default": "",
                        "overrides": {
                            "clear": (
                                os.path.abspath(self.config.output_dir) if self.config.output_dir else ""
                            ),
                            "visible": True
                        },
                        "input": "text"
                    }
                }
            },
            "9": {
                "class_type": "SaveImage",
                "inputs": {
                    "filename_prefix": "video_frame_output",
                    "images": [
                        "5",
                        0
                    ],
                    "sub_dir": {
                        "copy_prefix": "",
                        "default": "",
                        "overrides": {
                            "clear": (
                                os.path.abspath(self.config.output_dir) if self.config.output_dir else ""
                            ),
                            "visible": True
                        },
                        "input": "text"
                    }
                }
            }
        }
        
        return workflow
    
    def _build_img_to_video_workflow(self, 
                                      input_image_path: str,
                                      image_base64: str,
                                      prompt: str,
                                      frame_count: int,
                                      seed: int) -> dict:
        """
        Build ComfyUI workflow for image-to-video generation
        
        Args:
            input_image_path: Path to input image
            image_base64: Base64 encoded image data
            prompt: Text prompt for guidance
            frame_count: Number of frames to generate
            seed: Random seed
            
        Returns:
            Workflow dictionary for ComfyUI API
        """
        quality_settings = self._get_quality_settings()
        
        workflow = {
            "1": {
                "class_type": "LoadImage",
                "inputs": {
                    "image": os.path.basename(input_image_path)
                }
            },
            "2": {
                "class_type": "KSampler",
                "inputs": {
                    "cfg": self.comfyui_config.guidance_scale,
                    "denoise": 0.8,
                    "latent_image": [
                        "5",
                        0
                    ],
                    "model": [
                        "4",
                        0
                    ],
                    "negative": [
                        "6",
                        0
                    ],
                    "positive": [
                        "6",
                        0
                    ],
                    "sampler_name": quality_settings["sampler"],
                    "scheduler": quality_settings["scheduler"],
                    "seed": seed,
                    "steps": quality_settings["steps"]
                }
            },
            "3": {
                "class_type": "VAEDecode",
                "inputs": {
                    "samples": [
                        "2",
                        0
                    ],
                    "vae": [
                        "4",
                        2
                    ]
                }
            },
            "4": {
                "class_type": "CheckpointLoaderWithDownload",
                "inputs": {
                    "ckpt_hash_link": self.comfyui_config.model_id
                }
            },
            "5": {
                "class_type": "VAEEncode",
                "inputs": {
                    "pixels": [
                        "1",
                        0
                    ],
                    "vae": [
                        "4",
                        2
                    ]
                }
            },
            "6": {
                "class_type": "CLIPTextEncode",
                "inputs": {
                    "clip": [
                        "4",
                        1
                    ],
                    "text": prompt if prompt else "high quality, detailed"
                }
            },
            "7": {
                "class_type": "SaveAnimatedWEBP",
                "inputs": {
                    "filename_prefix": "video_output",
                    "format": "image/webp",
                    "images": [
                        "3",
                        0
                    ],
                    "loop": 0,
                    "speed": self.comfyui_config.frame_rate,
                    "quality": quality_settings["webp_quality"],
                    "sub_dir": {
                        "copy_prefix": "",
                        "default": "",
                        "overrides": {
                            "clear": (
                                os.path.abspath(self.config.output_dir) if self.config.output_dir else ""
                            ),
                            "visible": True
                        },
                        "input": "text"
                    }
                }
            }
        }
        
        return workflow
    
    def _get_quality_settings(self) -> Dict[str, Any]:
        """
        Get quality-based generation settings
        
        Returns:
            Dictionary with quality settings
        """
        quality_map = {
            "low": {
                "steps": 10,
                "sampler": "euler",
                "scheduler": "normal",
                "webp_quality": 80
            },
            "medium": {
                "steps": 20,
                "sampler": "dpmpp_2m",
                "scheduler": "karras",
                "webp_quality": 90
            },
            "high": {
                "steps": 30,
                "sampler": "dpmpp_2m",
                "scheduler": "karras",
                "webp_quality": 95
            },
            "ultra": {
                "steps": 50,
                "sampler": "dpmpp_sde",
                "scheduler": "karras",
                "webp_quality": 100
            }
        }
        
        return quality_map.get(self.config.quality, quality_map["medium"])
    
    def _load_image_as_base64(self, image_path: str) -> str:
        """
        Load image and encode as base64
        
        Args:
            image_path: Path to image file
            
        Returns:
            Base64 encoded image string
        """
        with open(image_path, 'rb') as f:
            image_data = f.read()
        return base64.b64encode(image_data).decode('utf-8')
    
    def _submit_and_wait(self, workflow: dict) -> Optional[dict]:
        """
        Submit workflow to ComfyUI and wait for completion
        
        Args:
            workflow: Workflow dictionary to submit
            
        Returns:
            Generation result dictionary or None if failed
        """
        try:
            # Generate unique prompt ID
            prompt_id = str(uuid.uuid4())
            self.current_prompt_id = prompt_id
            
            # Prepare request data
            request_data = {
                "prompt": workflow,
                "client_id": prompt_id
            }
            
            self.logger.info("Submitting workflow to ComfyUI...")
            
            # Submit the prompt
            response = self._request(
                "POST",
                "/prompt",
                json=request_data
            )
            
            self.logger.info(f"Workflow submitted, waiting for completion...")
            
            # Poll for completion
            return self._poll_for_result(prompt_id)
            
        except Exception as e:
            self.logger.error(f"Error submitting workflow: {e}")
            return None
    
    def _poll_for_result(self, prompt_id: str, max_wait: int = 600) -> Optional[dict]:
        """
        Poll ComfyUI for generation result
        
        Args:
            prompt_id: The prompt ID to track
            max_wait: Maximum wait time in seconds (default: 10 minutes)
            
        Returns:
            Result dictionary or None if failed/timed out
        """
        start_time = time.time()
        poll_interval = 2  # seconds
        
        while time.time() - start_time < max_wait:
            try:
                # Check history for result
                history = self._request("GET", "/history").json()
                
                if prompt_id in history:
                    self.logger.info("Generation complete!")
                    return history[prompt_id]
                
                # Update progress if available
                queue = self._request("GET", "/queue").json()
                queue_items = queue.get('queue_running', []) + queue.get('queue_pending', [])
                
                for item in queue_items:
                    if item[1].get('id') == prompt_id:
                        self.logger.info("Generation in progress...")
                        break
                
                time.sleep(poll_interval)
                
            except Exception as e:
                self.logger.warning(f"Error polling for result: {e}")
                time.sleep(poll_interval)
        
        self.logger.error(f"Timed out waiting for generation after {max_wait} seconds")
        return None
    
    def _save_output(self, result: dict, prompt_identifier: str) -> Optional[str]:
        """
        Save output from ComfyUI generation result
        
        Args:
            result: Generation result from ComfyUI
            prompt_identifier: Identifier for the output file name
            
        Returns:
            Path to saved video file or None if failed
        """
        try:
            # Ensure output directory exists
            output_dir = Path(self.config.output_dir)
            output_dir.mkdir(parents=True, exist_ok=True)
            
            # Extract output nodes
            outputs = result.get('outputs', {})
            
            # Timestamp for unique filename
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            safe_prompt = "".join(c if c.isalnum() else '_' for c in prompt_identifier)[:30]
            
            saved_files = []
            
            for node_id, node_output in outputs.items():
                # Handle image outputs
                if 'images' in node_output:
                    for img_info in node_output['images']:
                        filename = img_info.get('filename', '')
                        subdir = img_info.get('subfolder', '')
                        output_type = img_info.get('type', 'output')
                        
                        # Fetch the image from ComfyUI
                        fetch_params = {
                            'filename': filename,
                            'type': output_type,
                            'subfolder': subdir
                        }
                        
                        response = self._request("GET", "/view", params=fetch_params)
                        
                        if response.status_code == 200:
                            # Determine file extension
                            content_type = response.headers.get('content-type', '')
                            if 'webp' in content_type or 'video' in content_type:
                                ext = '.webm'
                            elif 'png' in content_type:
                                ext = '.png'
                            elif 'jpg' in content_type or 'jpeg' in content_type:
                                ext = '.jpg'
                            else:
                                ext = '.mp4'
                            
                            # Save file
                            output_filename = f"video_{safe_prompt}_{timestamp}{ext}"
                            output_path = output_dir / output_filename
                            
                            with open(output_path, 'wb') as f:
                                f.write(response.content)
                            
                            saved_files.append(str(output_path))
                            self.logger.info(f"Saved output to: {output_path}")
            
            if saved_files:
                return saved_files[0]  # Return path to first saved file
            
            self.logger.warning("No output files found in generation result")
            return None
            
        except Exception as e:
            self.logger.error(f"Error saving output: {e}", exc_info=True)
            return None
    
    def validate_input(self, input_data: Dict[str, Any]) -> bool:
        """
        Validate input data for video generation
        
        Args:
            input_data: Dictionary containing generation parameters
            
        Returns:
            True if valid, False otherwise
        """
        try:
            if not isinstance(input_data, dict):
                self.logger.error("Input data must be a dictionary")
                return False
            
            required_fields = ['prompt', 'duration']
            for field in required_fields:
                if field not in input_data:
                    self.logger.error(f"Missing required field: {field}")
                    return False
            
            # Validate duration
            if not isinstance(input_data['duration'], (int, float)) or input_data['duration'] <= 0:
                self.logger.error("Duration must be a positive number")
                return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error validating input: {str(e)}")
            return False
    
    def generate_video(self, 
                       prompt: str, 
                       duration: int = 5,
                       input_image_path: Optional[str] = None,
                       **kwargs) -> Optional[str]:
        """
        Generate video from text prompt or image
        
        Args:
            prompt: Text description for video generation
            duration: Duration of the video in seconds
            input_image_path: Optional path to input image for img2vid
            **kwargs: Additional parameters
            
        Returns:
            Path to generated video file or None if failed
        """
        start_time = time.time()
        self.logger.info(f"Starting video generation for prompt: {prompt[:50]}...")
        
        try:
            # Validate input
            input_data = {
                'prompt': prompt,
                'duration': duration,
                **kwargs
            }
            
            if not self.validate_input(input_data):
                self.logger.error("Input validation failed")
                return None
            
            # Calculate frame count from duration
            frame_count = int(duration * self.comfyui_config.frame_rate)
            frame_count = max(frame_count, self.comfyui_config.frame_count)
            
            # Ensure output directory exists
            Path(self.config.output_dir).mkdir(parents=True, exist_ok=True)
            
            # Choose generation method
            if input_image_path:
                video_file = self.generate_video_from_image(
                    input_image_path=input_image_path,
                    prompt=prompt,
                    frame_count=frame_count,
                    **kwargs
                )
            else:
                video_file = self.generate_video_from_prompt(
                    prompt=prompt,
                    frame_count=frame_count,
                    **kwargs
                )
            
            end_time = time.time()
            self.logger.info(f"Video generation completed in {end_time - start_time:.2f} seconds")
            
            return video_file
            
        except Exception as e:
            self.logger.error(f"Error generating video: {str(e)}", exc_info=True)
            return None
    
    def batch_generate(self, prompts: list, **kwargs) -> Dict[str, Any]:
        """
        Generate multiple videos from a list of prompts
        
        Args:
            prompts: List of text prompts
            **