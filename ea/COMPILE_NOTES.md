# Compilation notes

The file `ea/LocalWebhookReceiverEA.mq5` is source-only in this repository.

What was checked on 2026-12-06:

- The source was reviewed for file and localhost-only WebRequest input, symbol selection, lot normalisation, magic number filtering, slippage (`InpDeviationPoints`), filling mode, and broker stop / freeze levels.
- No `wine`, `metaeditor`, or `metaeditor64` command was available on the PATH in the environment used to prepare this tree.
- A `MetaEditor64.exe` file existed under a pre-existing Wine prefix, but there was no usable command-line Wine binary to run it, so compilation was not attempted.
- No `.ex5` is included, on purpose.

Please compile in MetaEditor on Windows or in a working MetaTrader 5 installation (`F7`), then test on a **demo** account with `InpDryRun=true` first.

This expert advisor must not be pointed at SynxBridge production URLs. It is a local teaching demo only.
