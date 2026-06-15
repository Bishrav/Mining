from __future__ import annotations

import unittest

from app.config import MinerBinaryConfig, PoolConfig, WalletConfig
from app.mining.adapters import MinerProfile, default_miner_adapter_registry


class MinerAdapterTests(unittest.TestCase):
    def test_lolminer_command_contains_pool_and_wallet(self) -> None:
        registry = default_miner_adapter_registry()
        command = registry.get("lolminer").build_command(
            miner=MinerBinaryConfig("lolminer", "lolMiner.exe"),
            pool=PoolConfig("pool", "stratum+tcp://pool:3333", "etchash", "ETC"),
            wallet=WalletConfig("ETC", "wallet-address", "rig-001"),
            profile=MinerProfile("profile", "lolminer", "etchash"),
        )

        self.assertEqual(str(command.executable), "lolMiner.exe")
        self.assertIn("stratum+tcp://pool:3333", command.args)
        self.assertIn("wallet-address.rig-001", command.args)


if __name__ == "__main__":
    unittest.main()

