# RTL8720CM 4 MiB backup reader

Read-only adaptation of the H60B0 bench backup script, with paced ROM commands,
delayed-response link retries, a 3-second receive timeout and five transport
retries. Each 32 KiB block is buffered until its ROM SHA256 check succeeds;
failed blocks are discarded and retried up to four times. Fixed at
**115200 baud**, with no automatic reset or baud changes.

Run from the Govee repository root after entering ROM download mode:

```sh
tools/rtl8720cf/.venv/bin/python tools/rtl8720cm/backup_flash.py \
  --port /dev/cu.YOUR_ADAPTER --output-dir H6022/private/realtek
```

Uses the existing ltchiptool environment described in
[the CF tool guide](../rtl8720cf/README.md). This reader expects owner-confirmed
RTL8720CM hardware with 4 MiB flash. It records the chip identity register and
requires external-flash interface 0; that check alone is not model/capacity
identification. Do not use the CF UF2 installer on this chip.

Each invocation creates a private session directory. The backup stays
`.bin.partial` until all 4 MiB and ROM hash checks complete, then becomes `.bin`
with SHA256 and verification JSON sidecars. Keep failed partials and restart
into a new session after reconnecting. Progress reports
only blocks whose ROM hash check has finished successfully.

For a partial produced by the block-verified reader, `--verified-prefix PATH`
can reuse whole 32 KiB blocks in a new session. Before copying any bytes, the
reader compares the entire saved prefix against a fresh ROM SHA256 from the
connected device. A mismatch stops the attempt. This is for backup reads only;
it is not a flashing resume mechanism. Old partials are preserved.

The ROM hash offset selection uses an aborted empty transfer, as in the original
H60B0 reader; flash payload transmission is forbidden. No flashing, erasing or
application boot is requested. The device stays in download mode afterward.
