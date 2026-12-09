"""The session listener (system/aop-wakeword-listen): event decoding and model choice. Standard library only."""
import importlib.machinery
import importlib.util
import json
import os
import struct
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))


def load_listener(env):
    old = {k: os.environ.get(k) for k in env}
    os.environ.update(env)
    try:
        path = os.path.join(HERE, "..", "system", "aop-wakeword-listen")
        loader = importlib.machinery.SourceFileLoader("aop_wakeword_listen", path)
        spec = importlib.util.spec_from_loader(loader.name, loader)
        mod = importlib.util.module_from_spec(spec)
        loader.exec_module(mod)
        return mod
    finally:
        for k, v in old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


class Listener(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.data = os.path.join(self.tmp.name, "data")
        self.run_dir = os.path.join(self.tmp.name, "run")
        self.m = load_listener({"XDG_DATA_HOME": self.data, "XDG_RUNTIME_DIR": self.run_dir,
                                "AOP_WAKEWORD_MODEL": ""})

    def tearDown(self):
        self.tmp.cleanup()

    def test_an_event_is_32_bytes_as_the_abi_says(self):
        self.assertEqual(self.m.EVENT.size, 32)

    def test_whole_records_are_decoded_and_a_partial_one_ignored(self):
        rec = struct.pack("<QQQfI", 5_000_000_000, 123, 456, 0.75, 0)
        got = list(self.m.events(rec * 2 + rec[:10]))
        self.assertEqual(got, [(5.0, 123, 456, 0.75)] * 2)

    def _model(self, d, phrase):
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "active.bin"), "wb").write(b"CBLOB")
        json.dump({"phrase": phrase}, open(os.path.join(d, "active.json"), "w"))

    def test_the_installed_model_is_used(self):
        self._model(os.path.join(self.data, "aopww"), "Hey Aurora")
        self.assertEqual(self.m.model_path(), os.path.join(self.data, "aopww", "active.bin"))
        self.assertEqual(self.m.phrase(), "Hey Aurora")

    def test_a_live_only_model_comes_first(self):
        self._model(os.path.join(self.data, "aopww"), "Hey Aurora")
        self._model(os.path.join(self.run_dir, "aopww"), "Hey Neon")
        self.assertEqual(self.m.model_path(), os.path.join(self.run_dir, "aopww", "active.bin"))
        self.assertEqual(self.m.phrase(), "Hey Neon")

    def test_the_model_goes_to_the_device_in_one_write(self):
        self._model(os.path.join(self.data, "aopww"), "Hey Aurora")
        r, w = os.pipe()
        try:
            self.assertTrue(self.m.load(w))
            self.assertEqual(os.read(r, 100), b"CBLOB")
        finally:
            os.close(r)
            os.close(w)

    def test_no_model_listens_to_nothing(self):
        r, w = os.pipe()
        try:
            self.assertFalse(self.m.load(w))
        finally:
            os.close(r)
            os.close(w)


if __name__ == "__main__":
    unittest.main()
