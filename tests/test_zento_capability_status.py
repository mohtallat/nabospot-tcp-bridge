import unittest
from unittest.mock import Mock
from zento_live_commands import LiveCommandChannel

class CapabilityStatusTests(unittest.TestCase):
    def test_read_only_and_fail_closed(self):
        channel = LiveCommandChannel.__new__(LiveCommandChannel)
        channel.serial = "6003791910"
        channel.address = 0
        channel.identity = "pilot"
        channel.enabled = True
        channel.registry = Mock()
        channel.registry.snapshot.return_value = {
            "connected": True, "online": True, "generation": 1, "barrier_state": "closed"}
        request = {"type": "capability_status", "serial": channel.serial, "address": 0}
        response = channel.capability_status(request)
        self.assertTrue(response["physical_execution_enabled"])
        self.assertFalse(response["transmitted"])
        channel.registry.snapshot.assert_called_once_with("pilot")
        channel.enabled = False
        self.assertFalse(channel.capability_status(request)["physical_execution_enabled"])
        channel.enabled = True
        channel.registry.snapshot.return_value["online"] = False
        self.assertFalse(channel.capability_status(request)["physical_execution_enabled"])
        self.assertFalse(channel.capability_status({"type": "movement"})["accepted"])

if __name__ == "__main__":
    unittest.main()
