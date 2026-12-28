"""Sambungkan lagi mesin yang dibuat CLI ini sendiri bila catatan lokalnya hilang. Hanya endpoint terakhir yang tercatat dibuat oleh sesi itu yang diterima; mesin lain tidak disentuh. Token tidak dicetak."""
import json
import os
import re
import sys

from colab_cli.common import state
from colab_cli.state import SessionState

S = sys.argv[1]
L = [x for x in open(os.path.expanduser(f"~/.config/colab-cli/history/{S}.jsonl")) if "session_created" in x]
milik = re.search(r'"endpoint": *"([^"]+)"', L[-1])[1]
A = [a for a in state.client.list_assignments() if a.endpoint == milik]
if not A:
    raise SystemExit("TIDAK ADA mesin milik sesi ini")
a, p = A[0], A[0].runtime_proxy_info
state.store.add(SessionState(name=S, token=p.token, url=p.url, endpoint=a.endpoint, token_expires_at=p.expires_at(), variant="GPU", accelerator=a.accelerator.value, machine_shape=a.machine_shape.name))
print("TERSAMBUNG", a.endpoint)
