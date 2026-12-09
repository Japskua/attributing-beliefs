"""
Functional Theory of Mind Study - Source Package
"""

import warnings

# Suppress deprecation warnings from google-generativeai (used by instructor library)
# This is a known deprecation that doesn't affect functionality
warnings.filterwarnings("ignore", category=FutureWarning, module="google.generativeai")
warnings.filterwarnings("ignore", category=FutureWarning, module="instructor.providers.gemini")

__version__ = "1.0.0"
