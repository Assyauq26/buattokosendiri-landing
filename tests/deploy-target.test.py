import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('target', Path(__file__).resolve().parents[1] / 'deploy/verify-target.py')
target = importlib.util.module_from_spec(spec)
spec.loader.exec_module(target)


class TargetTests(unittest.TestCase):
    def test_identity_binding(self):
        machine_id = 'a' * 32
        config = dict(hostname='VM-0-14-ubuntu', public_ipv4='43.173.1.205', machine_id=machine_id)
        self.assertTrue(target.matches_target(config, 'VM-0-14-ubuntu', machine_id))
        self.assertFalse(target.matches_target(config, 'VM-0-14-ubuntu', 'b' * 32))
        self.assertFalse(target.matches_target(config, 'VM-0-15-ubuntu', machine_id))
        self.assertFalse(target.matches_target({**config, 'public_ipv4': '43.173.41.24'}, 'VM-0-14-ubuntu', machine_id))
        self.assertFalse(target.matches_target({}, 'VM-0-14-ubuntu', machine_id))


if __name__ == '__main__':
    unittest.main()
