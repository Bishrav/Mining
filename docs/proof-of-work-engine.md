# Proof-of-Work Engine

The Proof-of-Work engine is the automation layer between blockchain jobs and mining
hardware.

## Responsibilities

- Normalize mining jobs from a pool, node RPC, or simulator.
- Dispatch work to a local simulator or external miner process.
- Validate and record accepted, rejected, stale, and error shares.
- Track worker telemetry such as hashrate, share counts, power, and temperature.
- Estimate gross and net work value after pool fees and electricity.

## Integration points

Real mining should be connected through miner adapters instead of reimplementing GPU
hashing in Python. The Python simulator is only for validating orchestration.

Expected production adapters:

- Stratum pool client
- Local blockchain node RPC client
- XMRig adapter
- lolMiner adapter
- SRBMiner adapter
- TeamRedMiner adapter
- NVIDIA/AMD hardware telemetry adapter

## Control flow

```text
Pool or blockchain node
  -> normalized MiningJob
  -> ProofOfWorkEngine
  -> miner adapter / GPU worker
  -> share submission
  -> ShareResult + WorkerTelemetry
  -> profit and alert engines
```

