"""Local-only Flask frontend for the unchanged RSMEDIA1 hybrid encryption core.
Not suitable for public deployment without authentication, TLS and server hardening.
"""
from __future__ import annotations

import io
import os
import secrets
import tempfile
import time
import zipfile
from pathlib import Path
from flask import Flask, jsonify, render_template, request, send_file, session
from werkzeug.exceptions import HTTPException
from werkzeug.utils import secure_filename
from rsa_core import ALLOWED_EXT, encrypt_file, decrypt_file, generate_keys, original_name

APP = Flask(__name__)
APP.secret_key = secrets.token_bytes(32)
APP.config.update(MAX_CONTENT_LENGTH=110 * 1024 * 1024, SESSION_COOKIE_HTTPONLY=True,
                  SESSION_COOKIE_SAMESITE='Strict')
MAX_FILES = 10
MAX_FILE = 10 * 1024 * 1024


def valid_csrf():
    token = session.get('csrf')
    return bool(token and secrets.compare_digest(token, request.headers.get('X-CSRF-Token', '')))


def fail(message, status=400):
    return jsonify(ok=False, error=message), status


def safe_name(filename: str) -> str:
    name = secure_filename(filename or '')
    if not name or name in {'.', '..'}:
        raise ValueError('Nama file tidak valid.')
    return name


def unique_name(name: str, used: set[str]) -> str:
    stem, suffix = Path(name).stem, Path(name).suffix
    choice, i = name, 2
    while choice.lower() in used:
        choice = f'{stem}_{i}{suffix}'
        i += 1
    used.add(choice.lower())
    return choice


@APP.get('/')
def home():
    return render_template('index.html')


@APP.get('/api/config')
def config():
    token = session.setdefault('csrf', secrets.token_urlsafe(32))
    return jsonify(csrf=token, maxFiles=MAX_FILES, maxBytes=MAX_FILE,
                   extensions=sorted(ALLOWED_EXT), rsaBits=3072)


@APP.post('/api/keys')
def create_keys():
    if not valid_csrf():
        return fail('Sesi tidak valid. Muat ulang halaman.', 403)
    password = request.form.get('password', '')
    if len(password) < 8:
        return fail('Password private key minimal 8 karakter.')
    started = time.perf_counter()
    try:
        with tempfile.TemporaryDirectory(prefix='rsa_web_keys_') as tmp:
            public, private = generate_keys(tmp, password)
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
                archive.write(public, 'public.pem')
                archive.write(private, 'private.pem')
            buf.seek(0)
        return send_file(buf, mimetype='application/zip', as_attachment=True,
                         download_name='rsa_key_pair.zip', max_age=0,
                         headers=None)
    except (OSError, ValueError) as exc:
        return fail(str(exc))


@APP.post('/api/process/<mode>')
def process(mode):
    if not valid_csrf():
        return fail('Sesi tidak valid. Muat ulang halaman.', 403)
    if mode not in {'encrypt', 'decrypt'}:
        return fail('Jenis operasi tidak dikenal.', 404)
    uploads = request.files.getlist('files')
    key_upload = request.files.get('key')
    if not uploads or not (1 <= len(uploads) <= MAX_FILES):
        return fail(f'Pilih 1 sampai {MAX_FILES} file.')
    if not key_upload or not key_upload.filename:
        return fail('File kunci RSA (.pem) belum dipilih.')
    if key_upload.mimetype and not key_upload.filename.lower().endswith('.pem'):
        return fail('Kunci harus berformat .pem.')
    password = request.form.get('password', '')
    if mode == 'decrypt' and not password:
        return fail('Masukkan password private key.')
    summaries = []
    used_inputs: set[str] = set()
    used_outputs: set[str] = set()
    started = time.perf_counter()
    try:
        with tempfile.TemporaryDirectory(prefix='rsa_web_job_') as tmp:
            root = Path(tmp)
            inputs = root / 'input'
            outputs = root / 'output'
            inputs.mkdir()
            outputs.mkdir()
            key_path = root / 'uploaded.pem'
            key_bytes = key_upload.stream.read(64 * 1024 + 1)
            if len(key_bytes) > 64 * 1024:
                return fail('Berkas kunci terlalu besar.')
            key_path.write_bytes(key_bytes)
            for upload in uploads:
                t0 = time.perf_counter()
                rawname = upload.filename or ''
                try:
                    name = safe_name(rawname)
                    if mode == 'encrypt' and Path(name).suffix.lower() not in ALLOWED_EXT:
                        raise ValueError('Format file tidak didukung.')
                    if mode == 'decrypt' and not name.lower().endswith('.rsmedia'):
                        raise ValueError('Pilih file terenkripsi .rsmedia.')
                    name = unique_name(name, used_inputs)
                    source = inputs / name
                    size = 0
                    with source.open('wb') as dest:
                        while True:
                            chunk = upload.stream.read(256 * 1024)
                            if not chunk:
                                break
                            size += len(chunk)
                            if size > MAX_FILE:
                                raise ValueError('Ukuran file melebihi batas 10 MiB.')
                            dest.write(chunk)
                    if mode == 'encrypt':
                        outname = name + '.rsmedia'
                    else:
                        outname = 'dekripsi_' + safe_name(original_name(source))
                    outname = unique_name(outname, used_outputs)
                    target = outputs / outname
                    if mode == 'encrypt':
                        encrypt_file(source, key_path, target)
                    else:
                        decrypt_file(source, key_path, password, target)
                    summaries.append({'file': rawname, 'output': outname, 'success': True,
                                      'seconds': round(time.perf_counter() - t0, 4), 'size': size})
                except Exception as exc:
                    summaries.append({'file': rawname, 'success': False,
                                      'seconds': round(time.perf_counter() - t0, 4),
                                      'error': str(exc)})
            results = io.BytesIO()
            with zipfile.ZipFile(results, 'w', compression=zipfile.ZIP_STORED) as archive:
                for file in outputs.iterdir():
                    archive.write(file, f'hasil/{file.name}')
                import json
                metadata = {'mode': mode, 'total_seconds': round(time.perf_counter() - started, 4),
                            'results': summaries}
                archive.writestr('ringkasan.json', json.dumps(metadata, indent=2, ensure_ascii=False))
            results.seek(0)
            response = send_file(results, mimetype='application/zip', as_attachment=True,
                                 download_name=f'hasil_{mode}_rsa.zip', max_age=0)
            response.headers['X-Result-Summary'] = str(len([s for s in summaries if s['success']]))
            # Browser reads summary JSON from downloaded ZIP; send light summary in header for UI.
            import json
            response.headers['X-Process-Summary'] = json.dumps({
                'success': sum(s['success'] for s in summaries),
                'failed': sum(not s['success'] for s in summaries),
                'seconds': round(time.perf_counter() - started, 3),
                'items': summaries
            }, separators=(',', ':'), ensure_ascii=True)
            return response
    except Exception:
        APP.logger.exception('Gagal memproses batch')
        return fail('Terjadi kesalahan pemrosesan. Periksa berkas yang diunggah.', 500)


@APP.errorhandler(413)
def too_large(_):
    return fail('Total unggahan terlalu besar. Maksimal 10 file, 10 MiB per file.', 413)


if __name__ == '__main__':
    print('Buka http://127.0.0.1:5000 di browser')
    APP.run(host='127.0.0.1', port=5000, debug=False)
