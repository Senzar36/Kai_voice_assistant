"""
KAI File Manager
Handles file read/write operations.
All personal directory access is gated by PermissionGuard.
"""

import os
import shutil
import glob
import config

class FileManager:
    def __init__(self, guard):
        self.guard = guard
        self.workspace = config.KAI_WORKSPACE

    def read_file(self, path: str) -> str:
        """Read a file, asking for permission if it's in a personal directory."""
        path = os.path.expanduser(path)

        if not self.guard.check_permission(path, "read it"):
            return "Access denied by user."

        try:
            with open(path, 'r', encoding='utf-8', errors='replace') as f:
                content = f.read()
            return content
        except FileNotFoundError:
            return f"File not found: {path}"
        except Exception as e:
            return f"Couldn't read file: {e}"

    def write_file(self, path: str, content: str) -> str:
        """Write a file, asking for permission if it's in a personal directory."""
        path = os.path.expanduser(path)

        # If no directory specified, default to workspace
        if not os.path.isabs(path):
            path = os.path.join(self.workspace, path)

        if not self.guard.check_permission(path, "write to it"):
            return "Access denied by user."

        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'w', encoding='utf-8') as f:
                f.write(content)
            return f"File written: {path}"
        except Exception as e:
            return f"Couldn't write file: {e}"

    def delete_file(self, path: str) -> str:
        """Delete a file with permission check."""
        path = os.path.expanduser(path)

        if not self.guard.check_permission(path, "delete it permanently"):
            return "Access denied by user."

        try:
            if os.path.isfile(path):
                os.remove(path)
                return f"Deleted: {path}"
            elif os.path.isdir(path):
                shutil.rmtree(path)
                return f"Deleted directory: {path}"
            else:
                return f"Not found: {path}"
        except Exception as e:
            return f"Couldn't delete: {e}"

    def list_directory(self, path: str = None) -> str:
        """List files in a directory."""
        path = path or self.workspace
        path = os.path.expanduser(path)

        if not self.guard.check_permission(path, "list its contents"):
            return "Access denied by user."

        try:
            items = os.listdir(path)
            if not items:
                return f"Directory is empty: {path}"
            
            result = []
            for item in sorted(items):
                full = os.path.join(path, item)
                kind = "📁" if os.path.isdir(full) else "📄"
                result.append(f"{kind} {item}")
            return "\n".join(result)
        except Exception as e:
            return f"Couldn't list directory: {e}"

    def search_files(self, pattern: str, directory: str = None) -> str:
        """Search for files matching a pattern."""
        directory = directory or config.KAI_WORKSPACE
        directory = os.path.expanduser(directory)

        if not self.guard.check_permission(directory, f"search for '{pattern}'"):
            return "Access denied by user."

        try:
            matches = glob.glob(os.path.join(directory, "**", pattern), recursive=True)
            if not matches:
                return f"No files matching '{pattern}' found."
            return "\n".join(matches[:20])
        except Exception as e:
            return f"Search failed: {e}"

    def copy_file(self, src: str, dst: str) -> str:
        """Copy a file."""
        src = os.path.expanduser(src)
        dst = os.path.expanduser(dst)

        if not self.guard.check_permission(src, "copy it"):
            return "Access denied."
        if not self.guard.check_permission(dst, "write to that location"):
            return "Access denied for destination."

        try:
            shutil.copy2(src, dst)
            return f"Copied {src} → {dst}"
        except Exception as e:
            return f"Copy failed: {e}"

    def get_workspace_path(self) -> str:
        return self.workspace
