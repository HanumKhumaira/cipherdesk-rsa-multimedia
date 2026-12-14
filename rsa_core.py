"""Core engine for educational RSA-OAEP + AES-256-GCM file encryption.

File format: magic(8) | JSON header length(4, big endian) | JSON header | ciphertext | GCM tag(16).
The complete header prefix is authenticated as AES-GCM AAD.
Only release decrypted file after authentication succeeds.
"""
from __future__ import annotations

import json
import os
import struct
import tempfile
from pathlib import Path

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

MAGIC = b"RSMEDIA1"
MAX_HEADER = 8192
TAG_SIZE = 16
CHUNK = 1024 * 1024
ALLOWED_EXT = {'.pdf','.doc','.docx','.txt','.csv','.json','.jpg','.jpeg','.png','.gif','.bmp','.webp','.mp3','.wav','.ogg','.flac','.m4a','.mp4','.mov','.mkv','.avi','.webm'}


def generate_keys(folder: str | Path, password: str) -> tuple[Path, Path]:
    if len(password) < 8:
        raise ValueError('Password private key minimal 8 karakter.')
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    public_path = folder / 'public.pem'
    private_path = folder / 'private.pem'
    if public_path.exists() or private_path.exists():
        raise FileExistsError('public.pem/private.pem sudah ada. Pilih folder kosong untuk mencegah tertimpa.')
    private = rsa.generate_private_key(public_exponent=65537, key_size=3072)
    public_bytes = private.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    private_bytes = private.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.BestAvailableEncryption(password.encode('utf-8')),
    )
    # Exclusive creation avoids overwriting existing keys.
    with public_path.open('xb') as f:
        f.write(public_bytes)
    with private_path.open('xb') as f:
        f.write(private_bytes)
    return public_path, private_path


def _rsa_padding():
    return padding.OAEP(mgf=padding.MGF1(algorithm=hashes.SHA256()), algorithm=hashes.SHA256(), label=None)


def _temporary_path(destination: Path) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix='.rsa_tmp_', dir=str(destination.parent))
    os.close(fd)
    return Path(name)


def _check_paths(source: Path, destination: Path):
    if not source.is_file():
        raise FileNotFoundError(f'File tidak ditemukan: {source}')
    if source.resolve() == destination.resolve():
        raise ValueError('File sumber dan hasil tidak boleh sama.')
    if destination.exists():
        raise FileExistsError('File keluaran sudah ada. Pilih nama file lain.')


def encrypt_file(input_path: str | Path, public_key_path: str | Path, output_path: str | Path) -> Path:
    source, destination = Path(input_path), Path(output_path)
    _check_paths(source, destination)
    if source.suffix.lower() not in ALLOWED_EXT:
        raise ValueError('Ekstensi belum didukung oleh antarmuka demo.')
    with Path(public_key_path).open('rb') as f:
        public_key = serialization.load_pem_public_key(f.read())
    if not isinstance(public_key, rsa.RSAPublicKey) or public_key.key_size < 2048:
        raise ValueError('Public key harus RSA minimal 2048 bit.')
    aes_key = os.urandom(32)
    nonce = os.urandom(12)
    wrapped_key = public_key.encrypt(aes_key, _rsa_padding())
    header = {
        'version': 1,
        'algorithm': 'RSA-OAEP-SHA256+AES-256-GCM',
        'name': source.name,
        'nonce': nonce.hex(),
        'wrapped_key': wrapped_key.hex(),
    }
    header_bytes = json.dumps(header, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    if len(header_bytes) > MAX_HEADER:
        raise ValueError('Header terlalu panjang.')
    prefix = MAGIC + struct.pack('>I', len(header_bytes)) + header_bytes
    tmp = _temporary_path(destination)
    try:
        encryptor = Cipher(algorithms.AES(aes_key), modes.GCM(nonce)).encryptor()
        encryptor.authenticate_additional_data(prefix)
        with source.open('rb') as incoming, tmp.open('wb') as outgoing:
            outgoing.write(prefix)
            while chunk := incoming.read(CHUNK):
                outgoing.write(encryptor.update(chunk))
            outgoing.write(encryptor.finalize())
            outgoing.write(encryptor.tag)
        if destination.exists():
            raise FileExistsError('File hasil baru saja dibuat oleh proses lain.')
        tmp.rename(destination)
        return destination
    finally:
        tmp.unlink(missing_ok=True)


def decrypt_file(input_path: str | Path, private_key_path: str | Path, password: str, output_path: str | Path) -> Path:
    source, destination = Path(input_path), Path(output_path)
    _check_paths(source, destination)
    with Path(private_key_path).open('rb') as f:
        private = serialization.load_pem_private_key(f.read(), password=password.encode('utf-8'))
    if not isinstance(private, rsa.RSAPrivateKey):
        raise ValueError('Private key tidak valid.')
    with source.open('rb') as incoming:
        magic = incoming.read(len(MAGIC))
        length_raw = incoming.read(4)
        if magic != MAGIC or len(length_raw) != 4:
            raise ValueError('Bukan file terenkripsi dari aplikasi ini.')
        header_length = struct.unpack('>I', length_raw)[0]
        if not (1 <= header_length <= MAX_HEADER):
            raise ValueError('Header terenkripsi tidak valid.')
        header_raw = incoming.read(header_length)
        if len(header_raw) != header_length:
            raise ValueError('Header tidak lengkap.')
        prefix = magic + length_raw + header_raw
        header = json.loads(header_raw.decode('utf-8'))
        if header.get('version') != 1 or header.get('algorithm') != 'RSA-OAEP-SHA256+AES-256-GCM':
            raise ValueError('Versi file tidak didukung.')
        nonce = bytes.fromhex(header['nonce'])
        wrapped_key = bytes.fromhex(header['wrapped_key'])
        if len(nonce) != 12:
            raise ValueError('Nonce tidak valid.')
        aes_key = private.decrypt(wrapped_key, _rsa_padding())
        if len(aes_key) != 32:
            raise ValueError('Kunci AES tidak valid.')
        offset = incoming.tell()
        full_size = source.stat().st_size
        cipher_len = full_size - offset - TAG_SIZE
        if cipher_len < 0:
            raise ValueError('Isi file terenkripsi terpotong.')
        incoming.seek(full_size - TAG_SIZE)
        tag = incoming.read(TAG_SIZE)
        incoming.seek(offset)
        tmp = _temporary_path(destination)
        try:
            decryptor = Cipher(algorithms.AES(aes_key), modes.GCM(nonce, tag)).decryptor()
            decryptor.authenticate_additional_data(prefix)
            with tmp.open('wb') as outgoing:
                remaining = cipher_len
                while remaining:
                    chunk = incoming.read(min(CHUNK, remaining))
                    if not chunk:
                        raise ValueError('Ciphertext terpotong.')
                    remaining -= len(chunk)
                    # Unauthenticated plaintext only goes to a temporary file.
                    outgoing.write(decryptor.update(chunk))
                outgoing.write(decryptor.finalize())
            if destination.exists():
                raise FileExistsError('File hasil baru saja dibuat oleh proses lain.')
            tmp.rename(destination)
            return destination
        except InvalidTag as ex:
            raise ValueError('Autentikasi gagal: file rusak/diubah atau kunci salah.') from ex
        finally:
            tmp.unlink(missing_ok=True)


def original_name(encrypted_path: str | Path) -> str:
    with Path(encrypted_path).open('rb') as f:
        magic = f.read(len(MAGIC))
        length_raw = f.read(4)
        if magic != MAGIC or len(length_raw) != 4:
            raise ValueError('Format file tidak dikenal.')
        n = struct.unpack('>I', length_raw)[0]
        if not (1 <= n <= MAX_HEADER):
            raise ValueError('Header salah.')
        head = json.loads(f.read(n))
        # Filename is untrusted: return only basename, never a directory.
        name = str(head.get('name', 'hasil_dekripsi'))
        return name.replace('\\', '/').split('/')[-1] or 'hasil_dekripsi'
