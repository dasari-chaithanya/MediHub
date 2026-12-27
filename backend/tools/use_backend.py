"""Import this first in a tool: it lets the tool use the app's code, which is one folder up."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
