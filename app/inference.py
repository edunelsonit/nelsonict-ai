"""One local model; exclusive generation without blocking administration."""
import threading
import time
import re
import json
import httpx
from pathlib import Path
from .config import settings
from .model_resources import assess_model
from .schemas import ModelConfig

_STRUCTURED_CONTENT_TEMPLATE = re.compile(
    r"message\[\s*['\"]content['\"]\s*\]\s*\[\s*0\s*\]\s*\[\s*['\"]type['\"]\s*\]"
)

class ModelRuntime:
    def __init__(self):
        self.gate = threading.Lock()
        self.model = None
        self.config = None
        self.error = None
        self.loading = False
        self.active = {}

    def path(self, filename):
        if Path(filename).name != filename or not filename.lower().endswith(".gguf"):
            raise ValueError("Choose a GGUF filename from the model directory.")
        root = settings.models_dir.resolve()
        path = (root / filename).resolve()
        if path.parent != root or not path.is_file():
            raise ValueError("Model file is missing or outside the model directory.")
        return path

    def load(self, config):
        if not self.gate.acquire(blocking=False):
            raise RuntimeError("Model is busy. Stop generation before changing it.")
        self.loading = True
        self.error = None
        try:
            # Saved startup settings pass through the same validation and memory
            # policy as API loads. Profiles cannot turn this guard off.
            config = ModelConfig(**config).model_dump()
            path = self.path(config["filename"])
            assessment = assess_model(path, config["context"])
            if not assessment["allowed"]:
                raise ValueError(assessment["reason"])
            from llama_cpp import Llama
            if self.model:
                if hasattr(self.model, "close"): self.model.close()
                self.model = None
                self.config = None
            self.model = Llama(model_path=str(path), n_ctx=config["context"],
                               n_threads=config["threads"], n_gpu_layers=config["gpu_layers"],
                               chat_format=config.get("chat_format") or None, verbose=False)
            self.config = config
        except Exception as exc:
            self.error = str(exc)[:400]
            raise
        finally:
            self.loading = False
            self.gate.release()

    def unload(self):
        if not self.gate.acquire(blocking=False):
            raise RuntimeError("Model is busy. Stop generation first.")
        try:
            if self.model and hasattr(self.model, "close"):
                self.model.close()
            self.model = None
            self.config = None
        finally:
            self.gate.release()

    def reserve(self, conversation_id, user_id):
        if not self.gate.acquire(blocking=False):
            raise RuntimeError("Another response or model operation is running. Try again shortly.")
        if not self.model:
            self.gate.release()
            raise RuntimeError("No model is loaded. Ask an administrator to load a GGUF model.")
        event = threading.Event()
        self.active[conversation_id] = (user_id, event)
        return event

    def connect_ollama(self, url, model):
        if not self.gate.acquire(blocking=False): raise RuntimeError("Another response or model operation is running.")
        try:
            base=url.rstrip('/')
            with httpx.Client(base_url=base,timeout=10) as client:
                response=client.get('/api/tags'); response.raise_for_status()
                names={item.get('name') for item in response.json().get('models',[])}
            if model not in names and not any(name and name.split(':')[0]==model.split(':')[0] for name in names):
                raise ValueError("Ollama model is not installed on that server. Pull it with: ollama pull "+model)
            self.model={'ollama':base};self.config={'provider':'ollama','url':base,'model':model,'context':8192,'max_tokens':1024}
            self.error=None
        except Exception as exc:
            self.error=str(exc)[:400];raise
        finally: self.gate.release()

    def release(self, conversation_id):
        self.active.pop(conversation_id, None)
        self.gate.release()

    def cancel(self, conversation_id, user_id):
        item = self.active.get(conversation_id)
        if item and item[0] == user_id:
            item[1].set()
            return True
        return False

    def fit(self, instructions, question, history, sources):
        budget = self.config["context"] - self.config["max_tokens"] - 384
        def tokens(text):
            return max(1,len(text)//4) if self.config.get('provider')=='ollama' else len(self.model.tokenize(text.encode("utf-8")))
        system = instructions
        selected = []
        used = tokens(system) + tokens(question) + 32
        if used >= budget:
            raise ValueError("Message or assistant instructions exceed the model context. Shorten them.")
        for source in sources:
            passage = f"\n[{source['id']}] {source['name']} {source.get('location') or 'page ' + str(source['page'])}\n{source['text']}\n"
            cost = tokens(passage) + 16
            if used + cost < budget:
                system += passage
                used += cost
                selected.append(source)
        kept = []
        for message in reversed(history):
            cost = tokens(message["content"]) + 32
            if used + cost >= budget:
                break
            kept.insert(0, {"role": message["role"], "content": message["content"]})
            used += cost
        return [{"role": "system", "content": system}, *kept,
                {"role": "user", "content": question}], selected

    def _chat_messages(self, messages):
        metadata = getattr(self.model, "metadata", None) or {}
        template = metadata.get("tokenizer.chat_template", "")
        if not _STRUCTURED_CONTENT_TEMPLATE.search(template):
            return messages
        return [{**message, "content": [{"type": "text", "text": message["content"]}]}
                if isinstance(message["content"], str) else message for message in messages]

    def _without_thoughts(self, chunks):
        pending = ""
        thinking = False
        for chunk in chunks:
            pending += chunk
            while pending:
                marker = "</think>" if thinking else "<think>"
                position = pending.find(marker)
                if position >= 0:
                    visible = pending[:position]
                    if visible and not thinking:
                        yield visible
                    pending = pending[position + len(marker):]
                    thinking = not thinking
                    continue
                held = 0
                for size in range(min(len(pending), len(marker) - 1), 0, -1):
                    if marker.startswith(pending[-size:]):
                        held = size
                        break
                visible = pending[:-held] if held else pending
                if visible and not thinking:
                    yield visible
                pending = pending[-held:] if held else ""
                break

    def stream(self, messages, stop):
        started = time.monotonic()
        if self.config.get('provider')=='ollama':
            with httpx.Client(base_url=self.config['url'],timeout=None) as client:
                with client.stream('POST','/api/chat',json={'model':self.config['model'],'messages':messages,'stream':True,'options':{'num_predict':self.config['max_tokens']}},timeout=300) as response:
                    response.raise_for_status()
                    for line in response.iter_lines():
                        if stop.is_set() or time.monotonic()-started>300: break
                        if line:
                            item=json.loads(line); text=item.get('message',{}).get('content','')
                            if text: yield text
            return
        events = self.model.create_chat_completion(
            messages=self._chat_messages(messages), stream=True, max_tokens=self.config["max_tokens"],
            temperature=self.config["temperature"])
        def content_chunks():
            for item in events:
                if stop.is_set() or time.monotonic() - started > 300:
                    break
                text = item["choices"][0].get("delta", {}).get("content")
                if text:
                    yield text
        yield from self._without_thoughts(content_chunks())
        if time.monotonic() - started > 300:
            raise TimeoutError("Generation time limit reached; partial answer saved.")

    def status(self):
        return {"loaded": self.model is not None, "config": self.config, "error": self.error,
                "loading": self.loading, "busy": self.gate.locked()}


runtime = ModelRuntime()
