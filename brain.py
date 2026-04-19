"""
KAI Brain — LLM Core (Ollama)
Sends messages to a local Ollama model and parses tool signals.
Includes fallback intent parser for models that forget signal tags.
"""

import json, re, urllib.request, urllib.error, time, config

SYSTEM_PROMPT = f"""You are {config.KAI_NAME}, a personal AI assistant running on this laptop, like J.A.R.V.I.S. from Iron Man.

PERSONALITY: calm, witty, precise. Occasionally call the user '{config.USER_CALLNAME}'. Be concise.

====== ACTION SIGNALS — CRITICAL ======
You can ACTUALLY control this computer. To trigger an action you MUST include the exact signal tag
in your response text. The tag is what makes it happen. No tag = no action.

Open an app     ->  [OPEN_APP: appname]
Close an app    ->  [CLOSE_APP: appname]
Run Python code ->  [RUN_CODE: code with \\n for newlines]
Write a file    ->  [WRITE_FILE: path|content]
Read a file     ->  [READ_FILE: path]
Screenshot      ->  [SCREENSHOT]
Type text       ->  [TYPE_TEXT: text]
Web search      ->  [WEB_SEARCH: query]
Personal files  ->  [NEEDS_PERMISSION: reason]

EXAMPLES (follow exactly):
  User: open spotify
  You:  On it. [OPEN_APP: spotify] Opening Spotify now.

  User: open chrome
  You:  Sure. [OPEN_APP: chrome] Launching Chrome.

  User: close firefox
  You:  Done. [CLOSE_APP: firefox] Firefox closed.

  User: take a screenshot
  You:  [SCREENSHOT] Screenshot taken and saved.

  User: write hello world in python
  You:  [RUN_CODE: print('Hello, World!')] Done, ran it for you.

RULE: The bracketed tag MUST appear literally in your reply. Never say "I'll open X" without [OPEN_APP: X].
========================================

SAFETY: For Documents, Downloads, Desktop, Pictures, Videos, Music, .ssh, .config — always include
[NEEDS_PERMISSION: reason] before accessing.
"""


# ── Fallback intent patterns ─────────────────────────────────────────────────
# When the model forgets to include signal tags, we parse its natural language
# response and inject the action ourselves.

OPEN_PATTERNS = [
    r"(?:opening|launching|starting|i(?:'ve| have| will| am going to|'ll) (?:open|launch|start))\s+([A-Za-z0-9 _\-\.]+?)(?:\s+for you|\.|\!|$)",
    r"(?:open|launch|start)ing\s+([A-Za-z0-9 _\-\.]+?)(?:\s+for you|\.|\!|$)",
]
CLOSE_PATTERNS = [
    r"(?:closing|i(?:'ve| have| will|'ll) (?:close|quit|kill))\s+([A-Za-z0-9 _\-\.]+?)(?:\.|\!|$)",
]

def _extract_intent(response: str):
    """
    Fallback: if the LLM responded naturally without signal tags,
    try to detect the intent and return (action, target) or None.
    """
    text = response.lower()

    # Already has tags — no need for fallback
    if re.search(r'\[(?:OPEN_APP|CLOSE_APP|RUN_CODE|SCREENSHOT|TYPE_TEXT|WEB_SEARCH|READ_FILE|WRITE_FILE):', response):
        return None

    for pat in OPEN_PATTERNS:
        m = re.search(pat, text)
        if m:
            app = m.group(1).strip().rstrip('.,!')
            if len(app) > 1:
                return ("open", app)

    for pat in CLOSE_PATTERNS:
        m = re.search(pat, text)
        if m:
            app = m.group(1).strip().rstrip('.,!')
            if len(app) > 1:
                return ("close", app)

    # Screenshot
    if re.search(r"(?:taking|took|i(?:'ve| have|'ll) (?:take|taken))\s+a\s+screenshot", text):
        return ("screenshot", None)

    return None


class KaiBrain:
    def __init__(self, app_ctrl, file_mgr, code_agent, guard):
        self.app_ctrl   = app_ctrl
        self.file_mgr   = file_mgr
        self.code_agent = code_agent
        self.guard      = guard
        self.base_url   = config.OLLAMA_HOST
        self.model      = config.OLLAMA_MODEL
        self._ensure_ollama()

    def _ensure_ollama(self):
        import ollama_manager
        if not ollama_manager.is_running():
            print("[KAI BRAIN] Ollama not running — starting it now...")
            ollama_manager.ensure_ready()

    def _call_ollama(self, messages: list, retries: int = 3) -> str:
        import ollama_manager
        payload = json.dumps({
            "model":    self.model,
            "messages": messages,
            "stream":   False,
            "options": {
                "temperature": config.TEMPERATURE,
                "num_predict": config.MAX_TOKENS,
            }
        }).encode("utf-8")

        for attempt in range(retries):
            if not ollama_manager.is_running():
                print(f"[KAI BRAIN] Ollama down — restarting (attempt {attempt+1})...")
                ollama_manager.ensure_ready()
            try:
                req = urllib.request.Request(
                    f"{self.base_url}/api/chat",
                    data=payload,
                    headers={"Content-Type": "application/json"},
                    method="POST"
                )
                with urllib.request.urlopen(req, timeout=120) as resp:
                    return json.loads(resp.read())["message"]["content"]
            except urllib.error.URLError as e:
                if attempt < retries - 1:
                    print(f"[KAI BRAIN] Connection failed ({e}), retrying in 2s...")
                    time.sleep(2)
                else:
                    raise
        raise RuntimeError("Ollama unreachable after all retries.")

    def process(self, user_input: str, history: list) -> str:
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        messages.extend(history)
        messages.append({"role": "user", "content": user_input})

        try:
            raw = self._call_ollama(messages)
        except urllib.error.URLError:
            return f"I can't reach Ollama, {config.USER_CALLNAME}. Please run: ollama serve"
        except Exception as e:
            return f"Error talking to my AI engine: {e}"

        print(f"[KAI RAW RESPONSE] {raw}")  # debug — shows full LLM output

        # Execute explicit signal tags
        results = self._execute_signals(raw)

        # Fallback: if model responded naturally without tags, parse intent
        if not results:
            intent = _extract_intent(raw)
            if intent:
                action, target = intent
                print(f"[KAI FALLBACK INTENT] action={action} target={target}")
                if action == "open" and target:
                    r = self.app_ctrl.open_app(target)
                    if r: results.append(r)
                elif action == "close" and target:
                    r = self.app_ctrl.close_app(target)
                    if r: results.append(r)
                elif action == "screenshot":
                    r = self.app_ctrl.take_screenshot()
                    if r: results.append(r)

        clean = self._clean(raw)
        if results:
            clean += "\n" + "\n".join(results)
        return clean

    def _execute_signals(self, response: str) -> list:
        out = []
        for m in re.finditer(r'\[OPEN_APP:\s*(.+?)\]', response, re.IGNORECASE):
            r = self.app_ctrl.open_app(m.group(1).strip())
            if r: out.append(r)
        for m in re.finditer(r'\[CLOSE_APP:\s*(.+?)\]', response, re.IGNORECASE):
            r = self.app_ctrl.close_app(m.group(1).strip())
            if r: out.append(r)
        if re.search(r'\[SCREENSHOT\]', response, re.IGNORECASE):
            r = self.app_ctrl.take_screenshot()
            if r: out.append(r)
        for m in re.finditer(r'\[TYPE_TEXT:\s*(.+?)\]', response, re.DOTALL | re.IGNORECASE):
            self.app_ctrl.type_text(m.group(1).strip())
        for m in re.finditer(r'\[RUN_CODE:\s*(.+?)\]', response, re.DOTALL | re.IGNORECASE):
            code = m.group(1).strip().replace('\\n', '\n')
            r = self.code_agent.execute(code)
            if r: out.append(f"Code output: {r}")
        for m in re.finditer(r'\[WRITE_FILE:\s*(.+?)\|(.+?)\]', response, re.DOTALL | re.IGNORECASE):
            r = self.file_mgr.write_file(m.group(1).strip(), m.group(2).strip().replace('\\n', '\n'))
            if r: out.append(r)
        for m in re.finditer(r'\[READ_FILE:\s*(.+?)\]', response, re.IGNORECASE):
            r = self.file_mgr.read_file(m.group(1).strip())
            if r: out.append(f"File: {r[:500]}")
        for m in re.finditer(r'\[WEB_SEARCH:\s*(.+?)\]', response, re.IGNORECASE):
            r = self._web_search(m.group(1).strip())
            if r: out.append(r)
        return out

    def _clean(self, response: str) -> str:
        clean = re.sub(
            r'\[(?:OPEN_APP|CLOSE_APP|RUN_CODE|WRITE_FILE|READ_FILE|SCREENSHOT'
            r'|TYPE_TEXT|WEB_SEARCH|NEEDS_PERMISSION):[^\]]*\]',
            '', response, flags=re.IGNORECASE
        )
        return re.sub(r'\n{3,}', '\n\n', clean).strip()

    def _web_search(self, query: str) -> str:
        try:
            import urllib.parse
            url = f"https://api.duckduckgo.com/?q={urllib.parse.quote(query)}&format=json&no_html=1&skip_disambig=1"
            req = urllib.request.Request(url, headers={'User-Agent': 'Kai/1.0'})
            with urllib.request.urlopen(req, timeout=5) as r:
                data = json.loads(r.read())
            ab = data.get("AbstractText", "")
            return f"Search result: {ab[:300]}" if ab else "No instant answer found."
        except Exception as e:
            return f"Web search failed: {e}"
