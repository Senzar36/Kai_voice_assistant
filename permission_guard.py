"""
KAI Permission Guard
Intercepts any access to personal directories and asks the user first.
This is Kai's core safety mechanism.
"""

import os
import config

class PermissionGuard:
    def __init__(self):
        self.granted_paths = set()  # Paths approved this session
        self.personal_dirs = [os.path.abspath(d) for d in config.PERSONAL_DIRS]

    def is_personal_path(self, path: str) -> bool:
        """Check if a path is inside a personal directory."""
        abs_path = os.path.abspath(os.path.expanduser(path))
        return any(abs_path.startswith(d) for d in self.personal_dirs)

    def check_permission(self, path: str, action: str) -> bool:
        """
        Returns True if access is allowed, False if denied.
        If the path is personal and not yet approved, asks the user.
        """
        abs_path = os.path.abspath(os.path.expanduser(path))

        # Not a personal path — always allowed
        if not self.is_personal_path(path):
            return True

        # Already approved this session
        if abs_path in self.granted_paths:
            return True

        # Need to ask
        return self._ask_permission(abs_path, action)

    def _ask_permission(self, path: str, action: str) -> bool:
        """Ask the user out loud and via console for permission."""
        from voice_out import speak
        from voice_in import listen_for_yesno

        short_path = path.replace(os.path.expanduser("~"), "~")
        message = f"Boss, I need access to {short_path} to {action}. Should I proceed?"

        print(f"\n[KAI PERMISSION REQUEST]")
        print(f"  Path: {short_path}")
        print(f"  Action: {action}")
        print(f"  Say 'yes' to allow or 'no' to deny.")
        print(f"  (You can also type: yes/no) ")

        speak(message)

        # Try voice first
        granted = listen_for_yesno()

        if granted:
            self.granted_paths.add(path)
            speak("Access granted.")
            print("[KAI] Access granted.")
        else:
            speak("Understood. I won't access that file, Boss.")
            print("[KAI] Access denied.")

        return granted

    def reset_session_permissions(self):
        """Clear all session-granted permissions (call on restart)."""
        self.granted_paths.clear()
