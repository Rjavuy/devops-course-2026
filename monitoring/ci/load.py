"""Controlled load for the monitoring lab: allocate ~64 MiB and burn CPU for 120 s."""
import time

buf = bytearray(64 * 1024 * 1024)
for i in range(0, len(buf), 4096):
    buf[i] = 1

end = time.monotonic() + 120
while time.monotonic() < end:
    pass

print("load finished", time.strftime("%H:%M:%SZ", time.gmtime()), flush=True)
