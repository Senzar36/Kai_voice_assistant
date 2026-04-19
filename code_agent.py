"""
KAI Code Agent
Writes, saves, and executes code autonomously.
Supports Python execution with output capture.
"""

import os
import sys
import subprocess
import tempfile
import time
from datetime import datetime
import config

class CodeAgent:
    def __init__(self):
        self.workspace = config.KAI_WORKSPACE
        self.history = []  # Log of code executions this session

    def execute(self, code: str, language: str = "python") -> str:
        """
        Execute code and return the output.
        Saves the code file to the workspace for reference.
        """
        print(f"\n[KAI CODE] Executing:\n{'─'*40}\n{code}\n{'─'*40}")

        if language.lower() in ["python", "py"]:
            return self._run_python(code)
        elif language.lower() in ["bash", "sh", "shell"]:
            return self._run_bash(code)
        else:
            return f"Language '{language}' not supported for direct execution. Python and Bash only."

    def _run_python(self, code: str) -> str:
        """Run Python code in a subprocess with timeout."""
        # Save to file in workspace
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"kai_code_{timestamp}.py"
        filepath = os.path.join(self.workspace, filename)

        # Prepend common imports for convenience
        full_code = (
            "import os, sys, json, math, datetime, time, random\n"
            "from pathlib import Path\n\n"
            + code
        )

        with open(filepath, 'w') as f:
            f.write(full_code)

        try:
            result = subprocess.run(
                [sys.executable, filepath],
                capture_output=True,
                text=True,
                timeout=30,
                cwd=self.workspace
            )

            output = result.stdout.strip()
            errors = result.stderr.strip()

            self.history.append({
                "timestamp": timestamp,
                "file": filepath,
                "code": code,
                "output": output,
                "error": errors,
                "exit_code": result.returncode
            })

            if result.returncode == 0:
                return output if output else "Code ran successfully with no output."
            else:
                # Try to give a helpful error summary
                return f"Error:\n{errors[:500]}"

        except subprocess.TimeoutExpired:
            return "Execution timed out after 30 seconds."
        except Exception as e:
            return f"Failed to run code: {e}"

    def _run_bash(self, code: str) -> str:
        """Run a bash command with safety checks."""
        # Basic safety: block dangerous commands
        dangerous = ["rm -rf /", "mkfs", "dd if=", ":(){:", "sudo rm"]
        for cmd in dangerous:
            if cmd in code:
                return f"I blocked that command for safety reasons, Boss. It contained a potentially destructive operation."

        try:
            result = subprocess.run(
                code,
                shell=True,
                capture_output=True,
                text=True,
                timeout=15,
                cwd=self.workspace
            )
            output = result.stdout.strip()
            error = result.stderr.strip()
            return output or error or "Command completed with no output."
        except subprocess.TimeoutExpired:
            return "Command timed out."
        except Exception as e:
            return f"Bash execution failed: {e}"

    def write_file(self, filename: str, content: str, directory: str = None) -> str:
        """Write a file to the workspace (or specified directory)."""
        directory = directory or self.workspace
        filepath = os.path.join(directory, filename)
        try:
            os.makedirs(os.path.dirname(filepath), exist_ok=True)
            with open(filepath, 'w') as f:
                f.write(content)
            return f"File written: {filepath}"
        except Exception as e:
            return f"Failed to write file: {e}"

    def read_file(self, filepath: str) -> str:
        """Read a file and return its contents."""
        try:
            with open(filepath, 'r') as f:
                return f.read()
        except Exception as e:
            return f"Failed to read file: {e}"

    def list_workspace(self) -> str:
        """List files in Kai's workspace."""
        try:
            files = os.listdir(self.workspace)
            if not files:
                return "Workspace is empty."
            return "\n".join(files)
        except Exception as e:
            return f"Couldn't list workspace: {e}"

    def get_session_history(self) -> list:
        """Return this session's code execution history."""
        return self.history
