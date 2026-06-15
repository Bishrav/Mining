from __future__ import annotations

import unittest

from app.config import EconomicsConfig, MinerBinaryConfig, PlatformConfig, PoolConfig, SafetyConfig, WalletConfig
from app.control.models import CommandType
from app.mining.miner_process import MinerCommand
from miner_agent.hardware import LocalGPU
from miner_agent.runtime import AgentRuntime


class FakeMinerProcess:
    instances: list["FakeMinerProcess"] = []

    def __init__(self, command: MinerCommand) -> None:
        self.command = command
        self.started = False
        self.stopped = False
        FakeMinerProcess.instances.append(self)

    @property
    def is_running(self) -> bool:
        return self.started and not self.stopped

    def start(self) -> None:
        self.started = True

    def stop(self, timeout_seconds: float = 10) -> None:
        self.stopped = True


class AgentRuntimeTests(unittest.TestCase):
    def setUp(self) -> None:
        FakeMinerProcess.instances = []
        self.config = PlatformConfig(
            pools=[PoolConfig("pool", "stratum+tcp://pool:3333", "etchash", "ETC")],
            wallets=[WalletConfig("ETC", "wallet-address", "rig-001")],
            miners=[MinerBinaryConfig("lolminer", "lolMiner.exe")],
            safety=SafetyConfig(max_gpu_temp_c=70),
            economics=EconomicsConfig(),
        )

    def test_starts_and_stops_configured_miner(self) -> None:
        runtime = AgentRuntime(self.config, process_factory=FakeMinerProcess)

        started = runtime.execute({"command_type": CommandType.START_MINER.value, "payload": {}})
        stopped = runtime.execute({"command_type": CommandType.STOP_MINER.value, "payload": {}})

        self.assertTrue(started.success)
        self.assertTrue(stopped.success)
        self.assertEqual(len(FakeMinerProcess.instances), 1)
        self.assertTrue(FakeMinerProcess.instances[0].started)
        self.assertTrue(FakeMinerProcess.instances[0].stopped)

    def test_reports_unsupported_command_as_failure(self) -> None:
        runtime = AgentRuntime(self.config, process_factory=FakeMinerProcess)

        result = runtime.execute({"command_type": "format_disk", "payload": {}})

        self.assertFalse(result.success)
        self.assertEqual(runtime.status().failure_count, 1)

    def test_stops_miner_when_gpu_overheats(self) -> None:
        runtime = AgentRuntime(self.config, process_factory=FakeMinerProcess)
        runtime.execute({"command_type": CommandType.START_MINER.value, "payload": {}})

        actions = runtime.enforce_safety(
            [LocalGPU(id="nvidia-0", name="RTX 3080", vendor="nvidia", temperature_c=72)]
        )

        self.assertEqual(len(actions), 1)
        self.assertFalse(runtime.status().running)
        self.assertTrue(FakeMinerProcess.instances[0].stopped)

    def test_restarts_miner_when_process_exits_unexpectedly(self) -> None:
        runtime = AgentRuntime(self.config, process_factory=FakeMinerProcess)
        runtime.execute({"command_type": CommandType.START_MINER.value, "payload": {}})
        FakeMinerProcess.instances[0].stopped = True

        actions = runtime.supervise()

        self.assertEqual(len(actions), 1)
        self.assertEqual(len(FakeMinerProcess.instances), 2)
        self.assertTrue(runtime.status().running)


if __name__ == "__main__":
    unittest.main()
