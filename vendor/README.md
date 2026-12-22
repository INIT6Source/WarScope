# vendor/

Python packages bundled with WarScope so that nothing has to be installed: `server.py` puts this folder first on Python's search path. Every package is pure Python (no compiled code), works on Python 3.9 or newer, and is the same on Windows, macOS and Linux. Each keeps its `.dist-info` folder: keyring finds its storage backends through the entry points recorded there, and the licences are there too.

| Package | Version | Why |
|---|---|---|
| keyring | 25.7.0 | Saves the WiGLE credentials in the system's credential store (macOS Keychain, Windows Credential Manager) |
| jaraco.classes | 3.4.0 | keyring |
| jaraco.functools | 4.4.0 | keyring |
| jaraco.context | 6.1.1 | keyring |
| more-itertools | 10.8.0 | jaraco.classes, jaraco.functools |
| pywin32-ctypes | 0.2.3 | keyring's Windows backend (Credential Manager) |
| importlib_metadata | 8.7.1 | keyring on Python 3.9–3.11 |
| zipp | 3.23.1 | importlib_metadata |
| backports.tarfile | 1.2.0 | jaraco.context on Python 3.9–3.11 |
| certifi | 2026.11.20 | Root certificates for HTTPS to WiGLE, used only when Python has none of its own (python.org's macOS Python before its "Install Certificates" step) |

Not bundled: keyring's Linux backend (SecretStorage and jeepney need the compiled `cryptography` package). On Linux, WarScope runs with one-time credentials unless a keyring backend is installed for that Python.

To refresh, download the wheels (pure Python only) and unpack them here, replacing the old folders:

```
python -m pip download keyring==25.7.0 pywin32-ctypes importlib_metadata zipp backports.tarfile certifi --python-version 3.9 --only-binary=:all: --platform win_amd64 -d wheels
for w in wheels/*.whl; do unzip -o "$w" -d vendor; done
```
