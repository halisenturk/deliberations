"""python3 -m unittest discover -s tests      (needs: pip install cryptography)"""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "samples"))
import login_guard
import open_points
import vault


class Vault(unittest.TestCase):
    def test_round_trip(self):
        key = vault.new_data_key()
        document = {"title": "Délibération n° 1", "votes": 15}
        stored = vault.encrypt(key, document)
        self.assertNotIn("Délibération", stored)
        self.assertEqual(vault.decrypt(key, stored), document)

    def test_same_document_never_looks_the_same(self):
        key = vault.new_data_key()
        self.assertNotEqual(vault.encrypt(key, "same"), vault.encrypt(key, "same"))

    def test_password_and_recovery_code_open_the_same_key(self):
        key, code = vault.new_data_key(), vault.new_recovery_code()
        by_password, by_code = vault.lock(key, "correct horse"), vault.lock(key, code)
        self.assertEqual(vault.unlock(by_password, "correct horse"), key)
        typed = code.lower().replace("-", " ")
        self.assertEqual(vault.unlock(by_code, vault.normalise_code(typed)), key)

    def test_wrong_secret_or_key_is_refused(self):
        key = vault.new_data_key()
        with self.assertRaises(vault.WrongKey):
            vault.unlock(vault.lock(key, "right"), "wrong")
        with self.assertRaises(vault.WrongKey):
            vault.decrypt(vault.new_data_key(), vault.encrypt(key, "secret"))

    def test_changed_data_is_refused(self):
        key = vault.new_data_key()
        stored = vault.encrypt(key, "secret")
        flipped = stored[:-2] + ("A" if stored[-2] != "A" else "B") + stored[-1]
        with self.assertRaises(vault.WrongKey):
            vault.decrypt(key, flipped)

    def test_new_password_keeps_old_documents(self):
        key = vault.new_data_key()
        stored = vault.encrypt(key, "written before the change")
        relocked = vault.lock(vault.unlock(vault.lock(key, "old"), "old"), "new")
        self.assertEqual(vault.decrypt(vault.unlock(relocked, "new"), stored), "written before the change")


class Guard(unittest.TestCase):
    def setUp(self):
        self.now = 0.0
        self.guard = login_guard.LoginGuard(clock=lambda: self.now)

    def test_five_mistakes_block_one_address_only(self):
        for _ in range(5):
            self.assertFalse(self.guard.blocked("a"))
            self.guard.mistake("a")
        self.assertTrue(self.guard.blocked("a"))
        self.assertFalse(self.guard.blocked("b"))

    def test_many_addresses_reach_the_total(self):
        for i in range(30):
            self.guard.mistake(f"address {i}")
        self.assertTrue(self.guard.blocked("a new one"))

    def test_block_ends_after_the_window(self):
        for _ in range(5):
            self.guard.mistake("a")
        self.now = login_guard.WINDOW + 1
        self.assertFalse(self.guard.blocked("a"))


class OpenPoints(unittest.TestCase):
    def test_marks_are_found(self):
        draft = "Vu le code [À VÉRIFIER : article], le [À COMPLÉTER : date de la séance], décide"
        self.assertEqual([(p.kind, p.note) for p in open_points.open_points(draft)],
                         [("verify", "article"), ("complete", "date de la séance")])
        self.assertFalse(open_points.ready_to_sign(draft))
        self.assertTrue(open_points.ready_to_sign("Adopté à l'unanimité"))


if __name__ == "__main__":
    unittest.main()
