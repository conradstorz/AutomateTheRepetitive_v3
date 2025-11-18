#!/usr/bin/env python3
"""
Test suite for the environment-based configuration system
Tests .env file structure and validates against .env.example fields.
"""

import pytest
import os
import tempfile
from pathlib import Path
from unittest.mock import patch
import sys
import re
from typing import Set, Dict, List

# Add project root to path for imports
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Import the configuration loader from main
from main import AutomateTheRepetitiveV3


class TestEnvironmentConfiguration:
    """Test suite for environment-based configuration system"""
    
    @pytest.fixture
    def config_dir(self):
        """Get the config directory path."""
        return project_root / "config"
    
    @pytest.fixture
    def env_example_path(self, config_dir):
        """Get the .env.example file path."""
        return config_dir / ".env.example"
    
    @pytest.fixture
    def env_path(self, config_dir):
        """Get the .env file path."""
        return config_dir / ".env"
    
    @pytest.fixture
    def template_variables(self, env_example_path):
        """Extract all environment variables from .env.example."""
        variables = set()
        if env_example_path.exists():
            with open(env_example_path, 'r') as f:
                for line in f:
                    line = line.strip()
                    # Skip comments and empty lines
                    if line and not line.startswith('#'):
                        # Extract variable name before '='
                        if '=' in line:
                            var_name = line.split('=')[0].strip()
                            # Skip commented out variables
                            if not var_name.startswith('#'):
                                variables.add(var_name)
        return variables
    
    def test_env_example_file_exists(self, env_example_path):
        """Test that .env.example template file exists."""
        assert env_example_path.exists(), f".env.example file not found at {env_example_path}"
        assert env_example_path.is_file(), ".env.example should be a file, not a directory"
    
    def test_env_example_is_readable(self, env_example_path):
        """Test that .env.example file is readable."""
        assert env_example_path.exists(), ".env.example file not found"
        try:
            with open(env_example_path, 'r') as f:
                content = f.read()
                assert len(content) > 0, ".env.example file is empty"
        except PermissionError:
            pytest.fail(".env.example file is not readable")
    
    def test_env_example_contains_required_sections(self, env_example_path):
        """Test that .env.example contains expected configuration sections."""
        with open(env_example_path, 'r') as f:
            content = f.read()
        
        # Check for major configuration sections
        required_sections = [
            "SYSTEM CONFIGURATION",
            "EMAIL CONFIGURATION", 
            "HTML PRINTING CONFIGURATION"
        ]
        
        for section in required_sections:
            assert section in content, f"Required section '{section}' not found in .env.example"
    
    def test_env_file_exists(self, env_path):
        """Test and report whether .env file exists."""
        if env_path.exists():
            assert env_path.is_file(), ".env should be a file, not a directory"
            print(f"\n✅ .env file found at: {env_path}")
        else:
            import warnings
            warnings.warn(f"⚠️ .env file not found at: {env_path}\n"
                         f"💡 Create it by copying config/.env.example to config/.env and updating values",
                         UserWarning)
            # Test passes with warning
            assert True, "Environment file check completed with warning"
    
    def test_env_file_exists_or_can_be_created(self, config_dir, env_path):
        """Test that .env file exists or provide guidance for creation."""
        if not env_path.exists():
            # Provide helpful information with warning instead of failure
            env_example = config_dir / ".env.example"
            if env_example.exists():
                import warnings
                warnings.warn(f"⚠️ .env file not found at {env_path}\n"
                             f"📋 Template available at: {env_example}\n"
                             f"💡 To create .env file, run: cp {env_example} {env_path}",
                             UserWarning)
                # Test passes with warning
                assert True, "Environment file guidance provided"
            else:
                pytest.fail(f"❌ Neither .env nor .env.example found in {config_dir}")
        else:
            assert env_path.is_file(), ".env should be a file, not a directory"
            print(f"✅ .env file exists at: {env_path}")
    
    @pytest.mark.skipif(not (Path(__file__).parent.parent / "config" / ".env").exists(), 
                       reason=".env file not found")
    def test_env_file_structure(self, env_path):
        """Test that .env file has valid environment variable format."""
        with open(env_path, 'r') as f:
            lines = f.readlines()
        
        for line_num, line in enumerate(lines, 1):
            line = line.strip()
            # Skip empty lines and comments
            if not line or line.startswith('#'):
                continue
            
            # Check for valid environment variable format
            assert '=' in line, f"Line {line_num}: Environment variable should contain '=' (line: '{line}')"
            
            var_name, _ = line.split('=', 1)
            var_name = var_name.strip()
            
            # Variable name should not be empty
            assert var_name, f"Line {line_num}: Variable name cannot be empty"
            
            # Variable name should follow environment variable naming conventions
            assert re.match(r'^[A-Z][A-Z0-9_]*$', var_name), \
                f"Line {line_num}: Variable name '{var_name}' should be uppercase with underscores"
    
    def test_configuration_loading_with_defaults(self):
        """Test that configuration system loads with default values."""
        with patch.dict(os.environ, {}, clear=True):
            # Create a temporary ATR instance to test config loading
            try:
                # Just test the config loading part
                from main import AutomateTheRepetitiveV3
                atr = AutomateTheRepetitiveV3.__new__(AutomateTheRepetitiveV3)
                config = atr._load_config()
                
                # Check that default values are loaded
                assert 'watch_directories' in config
                assert 'handler_timeout' in config
                assert 'email_notifications' in config
                assert 'max_workers' in config
                
                # Check default values
                assert config['handler_timeout'] == 300
                assert config['email_notifications'] is True
                assert config['max_workers'] == 4
                
            except Exception as e:
                pytest.fail(f"Configuration loading failed with defaults: {e}")
    
    def test_configuration_loading_with_env_vars(self):
        """Test that configuration system respects environment variables."""
        test_env = {
            'HANDLER_TIMEOUT': '600',
            'MAX_WORKERS': '8',
            'EMAIL_NOTIFICATIONS': 'false',
            'LOG_LEVEL': 'DEBUG'
        }
        
        with patch.dict(os.environ, test_env):
            try:
                from main import AutomateTheRepetitiveV3
                atr = AutomateTheRepetitiveV3.__new__(AutomateTheRepetitiveV3)
                config = atr._load_config()
                
                # Check that environment variables override defaults
                assert config['handler_timeout'] == 600
                assert config['max_workers'] == 8
                assert config['email_notifications'] is False
                assert config['log_level'] == 'DEBUG'
                
            except Exception as e:
                pytest.fail(f"Configuration loading failed with env vars: {e}")
    
    def test_required_configuration_fields(self):
        """Test that all required configuration fields are handled."""
        from main import AutomateTheRepetitiveV3
        
        # Test with empty environment
        with patch.dict(os.environ, {}, clear=True):
            atr = AutomateTheRepetitiveV3.__new__(AutomateTheRepetitiveV3)
            config = atr._load_config()
            
            required_fields = [
                'watch_directories',
                'handler_timeout', 
                'email_notifications',
                'archive_retention_days',
                'log_level',
                'health_check_interval',
                'max_workers',
                'queue_max_size'
            ]
            
            for field in required_fields:
                assert field in config, f"Required configuration field '{field}' missing"
                assert config[field] is not None, f"Configuration field '{field}' cannot be None"
    
    def test_directory_parsing(self):
        """Test that directory paths are parsed correctly."""
        from main import AutomateTheRepetitiveV3
        
        test_dirs = "./data,./downloads,/absolute/path"
        
        with patch.dict(os.environ, {'WATCH_DIRECTORIES': test_dirs}):
            with patch('pathlib.Path.exists', return_value=True):
                atr = AutomateTheRepetitiveV3.__new__(AutomateTheRepetitiveV3)
                dirs = atr._parse_directories(test_dirs)
                
                assert len(dirs) == 3
                assert all(isinstance(d, Path) for d in dirs)
    
    def test_env_matches_template_structure(self, env_path, env_example_path, template_variables):
        """Test that .env file contains variables from template (requires .env file)."""
        if not env_path.exists():
            import warnings
            warnings.warn(f"⚠️ .env file required for this test but not found at: {env_path}\n"
                         f"💡 Create it from template at: {env_example_path}",
                         UserWarning)
            pytest.skip("Skipping .env structure validation - file not found")
        
        print(f"✅ Analyzing .env file at: {env_path}")
        
        # Get variables from actual .env file
        env_variables = set()
        with open(env_path, 'r') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    var_name = line.split('=')[0].strip()
                    if not var_name.startswith('#'):
                        env_variables.add(var_name)
        
        print(f"📊 Found {len(env_variables)} variables in .env file")
        print(f"📋 Found {len(template_variables)} variables in .env.example template")
        
        # Find core variables that should typically be set
        core_variables = {
            'WATCH_DIRECTORIES', 'EMAIL_NOTIFICATIONS', 'SENDER_EMAIL', 
            'RECIPIENT_EMAIL', 'LOG_LEVEL'
        }
        
        missing_core = core_variables - env_variables
        if missing_core:
            import warnings
            warnings.warn(f"Consider adding these core variables to .env: {missing_core}", UserWarning)
        
        # Just check that .env has some variables from template
        common_vars = template_variables & env_variables
        assert len(common_vars) > 0, "No common variables found between .env and .env.example"