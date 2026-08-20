import sys
import os

# Add the project root to Python path
ROOT_DIR = os.path.dirname(
    os.path.dirname(
        os.path.abspath(__file__)
    )
)

sys.path.insert(
    0,
    ROOT_DIR
)

# Import Flask application
from server.app import app