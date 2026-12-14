"""Integration tests (run after `pip install -r requirements.txt pytest`)."""
import io
import json
import zipfile
from pathlib import Path

import pytest

from server import APP


@pytest.fixture
def client():
    APP.config.update(TESTING=True)
    with APP.test_client() as test:
        yield test


def csrf(client):
    return {'X-CSRF-Token': client.get('/api/config').json['csrf']}


def test_home_and_csrf(client):
    assert client.get('/').status_code == 200
    assert client.post('/api/keys', data={'password': 'password123'}).status_code == 403


def test_generate_encrypt_decrypt_batch_and_timing(client):
    headers = csrf(client)
    response = client.post('/api/keys', data={'password': 'testingpassword'}, headers=headers)
    assert response.status_code == 200
    with zipfile.ZipFile(io.BytesIO(response.data)) as z:
        public = z.read('public.pem')
        private = z.read('private.pem')
    response = client.post('/api/process/encrypt', data={
        'key': (io.BytesIO(public), 'public.pem'),
        'files': [(io.BytesIO(b'example first'), 'test.txt'),
                  (io.BytesIO(b'%PDF-1.4\n%%EOF'), 'other.pdf')],
    }, headers=headers, content_type='multipart/form-data')
    assert response.status_code == 200
    summary = json.loads(response.headers['X-Process-Summary'])
    assert summary['success'] == 2
    assert all(row['seconds'] >= 0 for row in summary['items'])
    with zipfile.ZipFile(io.BytesIO(response.data)) as z:
        crypt1 = z.read('hasil/test.txt.rsmedia')
        crypt2 = z.read('hasil/other.pdf.rsmedia')
    response = client.post('/api/process/decrypt', data={
        'key': (io.BytesIO(private), 'private.pem'),
        'password': 'testingpassword',
        'files': [(io.BytesIO(crypt1), 'test.txt.rsmedia'),
                  (io.BytesIO(crypt2), 'other.pdf.rsmedia')],
    }, headers=headers, content_type='multipart/form-data')
    assert response.status_code == 200
    with zipfile.ZipFile(io.BytesIO(response.data)) as z:
        assert z.read('hasil/dekripsi_test.txt') == b'example first'
        assert z.read('hasil/dekripsi_other.pdf') == b'%PDF-1.4\n%%EOF'


def test_reject_unsupported_and_large_file(client):
    headers = csrf(client)
    response = client.post('/api/process/encrypt', data={
        'key': (io.BytesIO(b'bad'), 'bad.pem'),
        'files': [(io.BytesIO(b'script'), 'danger.exe')],
    }, headers=headers, content_type='multipart/form-data')
    assert response.status_code == 200
    summary = json.loads(response.headers['X-Process-Summary'])
    assert summary['failed'] == 1
    assert summary['success'] == 0
