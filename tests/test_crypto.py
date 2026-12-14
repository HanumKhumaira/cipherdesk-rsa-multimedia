import os
import tempfile
import unittest
from pathlib import Path

from rsa_core import decrypt_file, encrypt_file, generate_keys, original_name


class CryptoTests(unittest.TestCase):
    def test_roundtrip_all_media(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            pub, priv = generate_keys(base, 'password-untuk-test')
            for name, content in [
                ('data.pdf', b'%PDF-1.4\n' + os.urandom(100)),
                ('gambar.png', b'\x89PNG\r\n\x1a\n' + os.urandom(100)),
                ('lagu.mp3', b'ID3' + os.urandom(100)),
                ('video.mp4', os.urandom(3 * 1024 * 1024 + 7)),
                ('tulisan.txt', 'Halo, enkripsi media!'.encode()),
            ]:
                with self.subTest(name=name):
                    source = base / name
                    source.write_bytes(content)
                    encrypted = base / (name + '.rsmedia')
                    restored = base / ('pulih_' + name)
                    encrypt_file(source, pub, encrypted)
                    self.assertEqual(original_name(encrypted), name)
                    decrypt_file(encrypted, priv, 'password-untuk-test', restored)
                    self.assertEqual(restored.read_bytes(), content)

    def test_tamper_rejected_no_plaintext(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            pub, priv = generate_keys(base, 'password-untuk-test')
            source = base / 'x.txt'
            source.write_bytes(b'hello secret')
            target = base / 'x.rsmedia'
            recovered = base / 'recovered.txt'
            encrypt_file(source, pub, target)
            tampered = bytearray(target.read_bytes())
            tampered[-17] ^= 1
            target.write_bytes(tampered)
            with self.assertRaisesRegex(ValueError, 'Autentikasi gagal'):
                decrypt_file(target, priv, 'password-untuk-test', recovered)
            self.assertFalse(recovered.exists())

    def test_wrong_password(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            pub, priv = generate_keys(base, 'password-untuk-test')
            source = base / 'x.txt'
            source.write_text('test')
            enc = base / 'x.rsmedia'
            encrypt_file(source, pub, enc)
            with self.assertRaises((TypeError, ValueError)):
                decrypt_file(enc, priv, 'salah-password', base / 'output.txt')


if __name__ == '__main__':
    unittest.main()
