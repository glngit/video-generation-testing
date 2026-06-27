"""
Tests for Video Generation Application
"""
import os
import sys
import tempfile
import shutil
from pathlib import Path

# Add current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from main import VideoGenerator, VideoGenerationConfig

def test_config_creation():
    """Test that configuration can be created successfully"""
    config = VideoGenerationConfig()
    assert config is not None
    assert config.output_dir == "output"
    assert config.log_level == "INFO"
    print("✓ Configuration creation test passed")

def test_generator_initialization():
    """Test that generator can be initialized successfully"""
    config = VideoGenerationConfig()
    generator = VideoGenerator(config)
    assert generator is not None
    assert generator.config == config
    print("✓ Generator initialization test passed")

def test_input_validation():
    """Test input validation functionality"""
    config = VideoGenerationConfig()
    generator = VideoGenerator(config)
    
    # Valid input
    valid_input = {"prompt": "test prompt", "duration": 5}
    assert generator.validate_input(valid_input) == True
    
    # Invalid input - missing required field
    invalid_input = {"prompt": "test prompt"}
    assert generator.validate_input(invalid_input) == False
    
    # Invalid input - negative duration
    invalid_input = {"prompt": "test prompt", "duration": -1}
    assert generator.validate_input(invalid_input) == False
    
    print("✓ Input validation test passed")

def test_single_generation():
    """Test single video generation"""
    config = VideoGenerationConfig()
    
    # Create a temporary output directory for testing
    with tempfile.TemporaryDirectory() as temp_dir:
        config.output_dir = temp_dir
        generator = VideoGenerator(config)
        
        # Generate a single video
        result = generator.generate_video(
            prompt="Test video generation",
            duration=2
        )
        
        # Check that we got a result (path to file)
        assert result is not None
        assert isinstance(result, str)
        print("✓ Single generation test passed")

def test_batch_generation():
    """Test batch video generation"""
    config = VideoGenerationConfig()
    
    # Create a temporary output directory for testing
    with tempfile.TemporaryDirectory() as temp_dir:
        config.output_dir = temp_dir
        generator = VideoGenerator(config)
        
        # Generate multiple videos
        prompts = [
            "Test prompt 1",
            "Test prompt 2", 
            "Test prompt 3"
        ]
        
        results = generator.batch_generate(prompts, duration=1)
        
        # Check results structure
        assert 'successful' in results
        assert 'failed' in results
        assert 'total' in results
        assert results['total'] == 3
        assert isinstance(results['successful'], list)
        assert isinstance(results['failed'], list)
        print("✓ Batch generation test passed")

def test_error_handling():
    """Test error handling in various scenarios"""
    config = VideoGenerationConfig()
    generator = VideoGenerator(config)
    
    # Test with invalid input data
    result = generator.generate_video(prompt="", duration=-1)
    # Should return None due to validation failure
    assert result is None
    
    print("✓ Error handling test passed")

def main():
    """Run all tests"""
    print("Running Video Generation Application Tests...")
    print("=" * 50)
    
    try:
        test_config_creation()
        test_generator_initialization()
        test_input_validation()
        test_single_generation()
        test_batch_generation()
        test_error_handling()
        
        print("=" * 50)
        print("✓ All tests passed!")
        return 0
        
    except Exception as e:
        print(f"✗ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())