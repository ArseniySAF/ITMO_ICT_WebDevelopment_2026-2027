#!/usr/bin/env python3
import os
import sys
from pathlib import Path

from django.core.management import execute_from_command_line


if __name__ == "__main__":
    if sys.argv[1:2] == ["practice31"]:
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "simple_django_web_project"))
        os.environ.setdefault("DJANGO_SETTINGS_MODULE", "django_project_safianchickov.settings")
    else:
        os.environ.setdefault("DJANGO_SETTINGS_MODULE", "practice.settings")
    execute_from_command_line(sys.argv)
