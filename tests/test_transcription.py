import sys
from types import ModuleType, SimpleNamespace

import pytest

from app import db
from app.config import settings
from app.transcription import transcription_runtime


def test_admin_can_select_only_an_installed_transcription_model(admin):
    models_dir = settings.models_dir / 'transcription'
    (models_dir / 'tiny').mkdir(parents=True)
    (models_dir / 'tiny' / 'model.bin').write_bytes(b'tiny')
    (models_dir / 'base').mkdir()

    response = admin.get('/api/transcription/models')
    assert response.json()['selected'] == settings.transcription_model
    installed = {model['name']: model['installed'] for model in response.json()['models']}
    assert installed['tiny'] is True
    assert installed['base'] is False

    selected = admin.post('/api/transcription/models/base/select')
    assert selected.status_code == 409
    assert admin.post('/api/transcription/models/unknown/select').status_code == 404

    (models_dir / 'base' / 'model.bin').write_bytes(b'base')
    selected = admin.post('/api/transcription/models/base/select')
    assert selected.status_code == 200
    assert admin.get('/api/transcription/models').json()['selected'] == 'base'
    assert db.get_setting('transcription_model') == 'base'


def test_transcription_runtime_uses_selected_model_and_reloads_when_changed(admin, monkeypatch, tmp_path):
    loaded = []

    class FakeWhisperModel:
        def __init__(self, path, **kwargs):
            loaded.append(path)

        def transcribe(self, *args, **kwargs):
            return iter([SimpleNamespace(text='spoken words')]), SimpleNamespace(language='en', duration=1)

    fake_module = ModuleType('faster_whisper')
    fake_module.WhisperModel = FakeWhisperModel
    monkeypatch.setitem(sys.modules, 'faster_whisper', fake_module)
    monkeypatch.setattr(transcription_runtime, '_model', None)
    monkeypatch.setattr(transcription_runtime, '_model_key', None)
    for name in ('tiny', 'base'):
        model_dir = settings.models_dir / 'transcription' / name
        model_dir.mkdir(parents=True)
        (model_dir / 'model.bin').write_bytes(name.encode())
    audio = tmp_path / 'recording.wav'
    audio.write_bytes(b'audio')

    assert admin.post('/api/transcription/models/tiny/select').status_code == 200
    assert transcription_runtime.transcribe(audio)['text'] == 'spoken words'
    assert admin.post('/api/transcription/models/base/select').status_code == 200
    assert transcription_runtime.transcribe(audio)['text'] == 'spoken words'

    assert loaded == [
        str(settings.models_dir / 'transcription' / 'tiny'),
        str(settings.models_dir / 'transcription' / 'base'),
    ]
