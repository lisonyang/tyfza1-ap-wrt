# SPDX-License-Identifier: GPL-2.0-only
import hashlib
import unittest
import zlib

from scripts.verify import verify_hashes


class FitHashTests(unittest.TestCase):
    def setUp(self):
        self.payload = b'synthetic FIT payload'
        self.hashes = [
            ('crc32', zlib.crc32(self.payload).to_bytes(4, 'big')),
            ('sha1', hashlib.sha1(self.payload).digest()),
        ]

    def test_valid_upstream_format(self):
        verify_hashes(self.payload, self.hashes)
        verify_hashes(self.payload, self.hashes[::-1])

    def test_corrupted_payload(self):
        with self.assertRaisesRegex(ValueError, 'digest mismatch'):
            verify_hashes(self.payload + b'changed', self.hashes)

    def test_each_digest_checked(self):
        for index in range(2):
            hashes = self.hashes.copy()
            algo, digest = hashes[index]
            hashes[index] = (algo, b'\0' * len(digest))
            with self.subTest(algo=algo), self.assertRaisesRegex(ValueError, algo + ' digest mismatch'):
                verify_hashes(self.payload, hashes)

    def test_missing_duplicate_or_unknown_algorithms(self):
        for hashes in (
            self.hashes[:1],
            self.hashes[:1] * 2,
            [],
            [self.hashes[0], ('sha256', hashlib.sha256(self.payload).digest())],
        ):
            with self.subTest(hashes=hashes), self.assertRaisesRegex(ValueError, 'Unexpected FIT hashes'):
                verify_hashes(self.payload, hashes)


if __name__ == '__main__':
    unittest.main()
