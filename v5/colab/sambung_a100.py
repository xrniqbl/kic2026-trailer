"""Daftarkan sesi A100 yang dibuka pengguna dari browser (akun yang sama) sebagai sesi kicfin di CLI Colab. Token tidak pernah dicetak."""
from colab_cli.common import state
from colab_cli.state import SessionState
A = [a for a in state.client.list_assignments() if a.endpoint.startswith("gpu-a100-")]
if len(A) != 1:
    raise SystemExit(f"JUMLAH A100 {len(A)}, tidak disambungkan")
a, p = A[0], A[0].runtime_proxy_info
state.store.add(SessionState(name="kicfin", token=p.token, url=p.url, endpoint=a.endpoint, token_expires_at=p.expires_at(), variant="GPU", accelerator=a.accelerator.value, machine_shape=a.machine_shape.name))
print("TERSAMBUNG", a.endpoint)
