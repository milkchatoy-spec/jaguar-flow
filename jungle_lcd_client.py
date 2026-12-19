"""Cliente independente para o LCD Jungle Leopard (VID_33C3/PID_7792).

SPDX-License-Identifier: MIT
Copyright (c) 2026 Contributors of the Jungle Leopard Pro Flow 240
reverse-engineering notes. Sem afiliacao com Jungle Leopard/Hongtai.
Ver LICENSE e NOTICE.md.

Sequencia validada por captura passiva + teste ativo (ver pasta de docs):
  abertura estilo node-serialport (Get/SetCommState + EscapeCommFunction SETDTR)
  -> sync FF D9 FF D9 / 00 00 00 00 -> GET_INFO (0x06, JSON)
  -> 0x15 [mode,secs] -> 0x26 [secs] -> 0x03 [brightness] (ACKs lidos)
  -> loop: LIVE 0x11 (ACK) + JPEG ([LE32 size][JPEG][sum16 LE])
  -> encerramento: FF D9 FF D9 + 0x14 [mode,secs]

Uso (com o app oficial FECHADO):
  python jungle_lcd_client.py --image foto.jpg
  python jungle_lcd_client.py --image foto.png --loop 5 --fps 10 --brightness 80
  python jungle_lcd_client.py --info-only

Aceita qualquer imagem (JPEG/PNG/BMP/GIF...): o que nao for JPEG 960x480
e convertido automaticamente com letterbox e qualidade decrescente ate
caber no budget de 80 KB (limite observado na familia para este modelo).
"""
import argparse
import ctypes
import json
import os
import struct
import subprocess
import sys
import tempfile
import time
from ctypes import Structure, c_ubyte, byref, sizeof, wintypes

kernel32 = ctypes.windll.kernel32
BAUD = 2_000_000
SETDTR = 5
MAX_JPEG = 80 * 1024
# O firmware sai do modo live se parar de ouvir 0x11 (refs: hongtai-panel ~1,5 s,
# jl_lcd.h ~1 s). Reenviamos o keepalive com folga.
KEEPALIVE_INTERVAL = 1.0


class DCB(Structure):
    _fields_ = [
        ("DCBlength", wintypes.DWORD), ("BaudRate", wintypes.DWORD),
        ("fBinary", wintypes.DWORD, 1), ("fParity", wintypes.DWORD, 1),
        ("fOutxCtsFlow", wintypes.DWORD, 1), ("fOutxDsrFlow", wintypes.DWORD, 1),
        ("fDtrControl", wintypes.DWORD, 2), ("fDsrSensitivity", wintypes.DWORD, 1),
        ("fTXContinueOnXoff", wintypes.DWORD, 1), ("fOutX", wintypes.DWORD, 1),
        ("fInX", wintypes.DWORD, 1), ("fErrorChar", wintypes.DWORD, 1),
        ("fNull", wintypes.DWORD, 1), ("fRtsControl", wintypes.DWORD, 2),
        ("fAbortOnError", wintypes.DWORD, 1), ("fDummy2", wintypes.DWORD, 17),
        ("wReserved", wintypes.WORD), ("XonLim", wintypes.WORD), ("XoffLim", wintypes.WORD),
        ("ByteSize", wintypes.BYTE), ("Parity", wintypes.BYTE), ("StopBits", wintypes.BYTE),
        ("XonChar", wintypes.BYTE), ("XoffChar", wintypes.BYTE),
        ("ErrorChar", wintypes.BYTE), ("EofChar", wintypes.BYTE), ("EvtChar", wintypes.BYTE),
        ("wReserved1", wintypes.WORD),
    ]


class COMMTIMEOUTS(Structure):
    _fields_ = [
        ("ReadIntervalTimeout", wintypes.DWORD),
        ("ReadTotalTimeoutMultiplier", wintypes.DWORD),
        ("ReadTotalTimeoutConstant", wintypes.DWORD),
        ("WriteTotalTimeoutMultiplier", wintypes.DWORD),
        ("WriteTotalTimeoutConstant", wintypes.DWORD),
    ]


def sum16(data: bytes) -> int:
    return sum(data) & 0xFFFF


def build_packet(cmd: int, payload: bytes = b"") -> bytes:
    ln = 7 + len(payload)
    prefix = b"\x55\xaa" + struct.pack("<H", ln) + bytes([cmd]) + payload
    return prefix + struct.pack("<H", sum16(prefix))


# Conversao via System.Drawing (PowerShell, presente em todo Windows):
# letterbox 960x480 centrado e qualidade decrescente (90->30) ate <= 80 KB.
CONVERT_PS = r"""
param([string]$InPath, [string]$OutPath, [int]$MaxBytes)
Add-Type -AssemblyName System.Drawing
$img = [System.Drawing.Image]::FromFile($InPath)
try {
    $bmp = New-Object System.Drawing.Bitmap 960, 480
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    try {
        $g.Clear([System.Drawing.Color]::Black)
        $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
        $srcRatio = $img.Width / $img.Height
        $dstRatio = 960.0 / 480.0
        if ($srcRatio -gt $dstRatio) { $w = 960; $h = [int](960 / $srcRatio) }
        else { $h = 480; $w = [int](480 * $srcRatio) }
        $x = [int]((960 - $w) / 2); $y = [int]((480 - $h) / 2)
        $g.DrawImage($img, $x, $y, $w, $h)
    } finally { $g.Dispose() }
    $codec = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object { $_.MimeType -eq 'image/jpeg' } | Select-Object -First 1
    $enc = [System.Drawing.Imaging.Encoder]::Quality
    $q = 90
    do {
        $ep = New-Object System.Drawing.Imaging.EncoderParameters 1
        $ep.Param[0] = [System.Drawing.Imaging.EncoderParameter]::new($enc, [long]$q)
        $bmp.Save($OutPath, $codec, $ep)
        $ep.Dispose()
        $size = (Get-Item $OutPath).Length
        $q -= 10
    } while ($size -gt $MaxBytes -and $q -ge 30)
    $bmp.Dispose()
    if ($size -gt $MaxBytes) { Write-Error ('nao cabe em ' + $MaxBytes + ' B nem com q=30: ' + $size); exit 3 }
    Write-Output $size
} finally { $img.Dispose() }
"""


def jpeg_dimensions(data: bytes):
    """Retorna (largura, altura) de um JPEG, ou None se nao for JPEG."""
    if data[:2] != b"\xff\xd8":
        return None
    i, n = 2, len(data)
    while i + 9 < n:
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
            i += 2
            continue
        if marker == 0xD9:
            return None
        seg_len = int.from_bytes(data[i + 2:i + 4], "big")
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            h = int.from_bytes(data[i + 5:i + 7], "big")
            w = int.from_bytes(data[i + 7:i + 9], "big")
            return w, h
        i += 2 + seg_len
    return None


def prepare_image(path: str) -> bytes:
    """Le qualquer imagem; devolve JPEG 960x480 <= 80 KB pronto para envio."""
    with open(path, "rb") as f:
        data = f.read()
    if jpeg_dimensions(data) == (960, 480) and len(data) <= MAX_JPEG:
        return data  # ja e o formato ideal: envia sem reencodar

    tmp = tempfile.gettempdir()
    out = os.path.join(tmp, "jl_lcd_prepared.jpg")
    script = os.path.join(tmp, "jl_lcd_convert.ps1")
    with open(script, "w", encoding="utf-8") as f:
        f.write(CONVERT_PS)
    res = subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", script,
         "-InPath", os.path.abspath(path), "-OutPath", out, "-MaxBytes", str(MAX_JPEG)],
        capture_output=True, text=True, timeout=120,
    )
    if res.returncode != 0 or not os.path.exists(out):
        raise RuntimeError(f"conversao falhou: {(res.stderr or res.stdout).strip()}")
    with open(out, "rb") as f:
        conv = f.read()
    print(f"imagem convertida para 960x480 JPEG ({len(conv)} B)")
    return conv


def find_port(pid: str = "7792") -> str:
    ps = (
        "Get-CimInstance Win32_SerialPort | "
        "Where-Object { $_.PNPDeviceID -like '*VID_33C3&PID_%s*' } | "
        "Select-Object -First 1 -ExpandProperty Name" % pid
    )
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps],
            capture_output=True, text=True, timeout=30,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    for line in out.stdout.splitlines():
        line = line.strip()
        if line.startswith("COM"):
            return line.split()[0].strip("()") if "(" in line else line
    return None


class LcdClient:
    def __init__(self, port: str):
        self.port = port
        self.handle = None
        self._last_keepalive = 0.0

    def __enter__(self):
        self.open()
        return self

    def __exit__(self, *exc):
        self.close()
        return False

    def _get_state(self, label):
        d = DCB()
        d.DCBlength = sizeof(DCB)
        if not kernel32.GetCommState(self.handle, byref(d)):
            raise OSError(f"GetCommState falhou ({label})")
        return d

    def _set_state(self, d, label):
        if not kernel32.SetCommState(self.handle, byref(d)):
            raise OSError(f"SetCommState falhou ({label})")

    def _base_dcb(self, dtr_control: int):
        d = self._get_state("base")
        d.BaudRate = BAUD
        d.ByteSize = 8
        d.Parity = 0
        d.StopBits = 0
        d.fBinary = 1
        d.fParity = 0
        d.fRtsControl = 0
        d.fDtrControl = dtr_control
        return d

    def open(self):
        kernel32.CreateFileW.restype = wintypes.HANDLE
        kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        kernel32.GetCommState.argtypes = [wintypes.HANDLE, wintypes.LPVOID]
        kernel32.SetCommState.argtypes = [wintypes.HANDLE, wintypes.LPVOID]
        kernel32.PurgeComm.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        kernel32.EscapeCommFunction.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        kernel32.WriteFile.argtypes = [wintypes.HANDLE, wintypes.LPCVOID, wintypes.DWORD,
                                       wintypes.LPDWORD, wintypes.LPVOID]
        kernel32.ReadFile.argtypes = [wintypes.HANDLE, wintypes.LPVOID, wintypes.DWORD,
                                      wintypes.LPDWORD, wintypes.LPVOID]
        kernel32.SetCommTimeouts.argtypes = [wintypes.HANDLE, wintypes.LPVOID]

        h = kernel32.CreateFileW(wintypes.LPCWSTR(self.port), 0xC0000000, 0, None, 3, 0, None)
        if not h or h == wintypes.HANDLE(-1).value:
            raise OSError(
                f"nao foi possivel abrir {self.port} "
                "(o app oficial esta aberto? feche-o antes)"
            )
        self.handle = h
        try:
            # Sequencia estilo node-serialport (validada nos testes ativos):
            self._get_state("inicial")
            self._set_state(self._base_dcb(0), "DTR off")       # SET LINE CODING
            self._get_state("pos-set1")
            if not kernel32.EscapeCommFunction(h, SETDTR):      # SET CONTROL LINE STATE DTR=1
                raise OSError("EscapeCommFunction(SETDTR) falhou")
            time.sleep(0.05)
            self._set_state(self._base_dcb(2), "DTR on")        # SET LINE CODING de novo
            self._get_state("final")

            t = COMMTIMEOUTS()
            t.ReadIntervalTimeout = 0xFFFFFFFF
            t.ReadTotalTimeoutMultiplier = 0
            t.ReadTotalTimeoutConstant = 50
            t.WriteTotalTimeoutMultiplier = 0
            t.WriteTotalTimeoutConstant = 0
            kernel32.SetCommTimeouts(h, byref(t))
            kernel32.PurgeComm(h, 0x000C)
            time.sleep(0.55)  # ~513 ms observados entre LINE CODING e sync
        except Exception:
            self.close()
            raise

    def close(self):
        if self.handle:
            kernel32.CloseHandle(self.handle)
            self.handle = None

    def write(self, data: bytes, label: str = ""):
        w = wintypes.DWORD(0)
        ok = kernel32.WriteFile(self.handle, data, len(data), byref(w), None)
        if not ok or w.value != len(data):
            raise OSError(f"WriteFile falhou ({label} {w.value}/{len(data)})")

    def read_frame(self, deadline_s: float = 3.0) -> bytes:
        """Le ate completar 1 frame 55 AA (LEN LE16) ou o prazo acabar."""
        buf = bytearray()
        t0 = time.time()
        while time.time() - t0 < deadline_s:
            b = c_ubyte(0)
            rd = wintypes.DWORD(0)
            if kernel32.ReadFile(self.handle, byref(b), 1, byref(rd), None) and rd.value == 1:
                buf.append(b.value)
                if len(buf) >= 4 and buf[0] == 0x55 and buf[1] == 0xAA:
                    ln = struct.unpack_from("<H", bytes(buf), 2)[0]
                    if len(buf) >= ln:
                        return bytes(buf[:ln])
            else:
                time.sleep(0.02)
        return bytes(buf)

    @staticmethod
    def check_ack(data: bytes, cmd: int) -> bool:
        if len(data) < 7 or data[0] != 0x55 or data[1] != 0xAA:
            return False
        ln = struct.unpack_from("<H", data, 2)[0]
        chk = struct.unpack_from("<H", data, len(data) - 2)[0]
        return data[4] == cmd and ln == len(data) and chk == sum16(data[:-2])

    def command(self, cmd: int, payload: bytes = b"", expect_ack: bool = True,
                deadline_s: float = 3.0) -> bytes:
        if expect_ack:
            # Descarta ACKs atrasados de comandos anteriores. Evidencia (teste
            # final): o ACK do 0x21 so chegou quando ja esperavamos o do 0x03,
            # e o do 0x11 seguinte foi lido no lugar do 0x03 95.
            kernel32.PurgeComm(self.handle, 0x0008)  # PURGE_RXCLEAR
        self.write(build_packet(cmd, payload), f"cmd0x{cmd:02x}")
        if not expect_ack:
            return b""
        return self.read_frame(deadline_s)

    def get_info(self) -> dict:
        resp = self.command(0x06)
        if not self.check_ack(resp, 0x06):
            raise RuntimeError(f"GET_INFO sem resposta valida ({len(resp)} B)")
        return json.loads(resp[5:-2].decode("utf-8"))

    def sync(self):
        self.write(bytes.fromhex("ffd9ffd9"), "sync1")
        time.sleep(0.001)
        self.write(bytes.fromhex("00000000"), "sync2")

    def send_jpeg(self, jpeg: bytes):
        if jpeg[:2] != b"\xff\xd8":
            raise ValueError("dados nao sao JPEG (inicia com FFD8)")
        if len(jpeg) > MAX_JPEG:
            raise ValueError(f"JPEG de {len(jpeg)} B excede o limite de {MAX_JPEG} B")
        self.keepalive()  # 0x11 so quando vence o intervalo (~1 s)
        transfer = struct.pack("<I", len(jpeg)) + jpeg
        transfer += struct.pack("<H", sum16(transfer))
        self.write(transfer, "jpeg")

    def keepalive(self):
        """Reenvia LIVE (0x11) se passou >= KEEPALIVE_INTERVAL desde o ultimo.

        O firmware abandona o modo live sem isso. O ACK (fw 4.6 responde
        `55aa080011001801`) e consumido mas nao e obrigatorio.
        """
        now = time.time()
        if now - self._last_keepalive < KEEPALIVE_INTERVAL:
            return
        self.write(build_packet(0x11), "keepalive")
        self._last_keepalive = now
        ack = self.read_frame(deadline_s=0.5)
        if ack and not self.check_ack(ack, 0x11):
            print(f"  aviso: resposta inesperada ao keepalive: {ack.hex(' ')}")

    def set_brightness(self, percent: int):
        """Brilho no estilo jl_lcd.h: flush de EOI -> 0x03 -> rearma LIVE ou CLOSE.

        O EOI (`ff d9 ff d9`) faz o decoder de JPEG retornar ao modo comando.
        Retorna o ACK do 0x03 (pode vir vazio em algumas janelas).
        """
        percent = max(0, min(100, int(percent)))
        self.write(bytes.fromhex("ffd9ffd9"), "eoi-flush")
        time.sleep(0.03)
        ack = self.command(0x03, bytes([percent]))
        time.sleep(0.05)
        if percent > 0:
            self.write(build_packet(0x11), "live-rearm")
            self._last_keepalive = time.time()
        else:
            self.write(build_packet(0x21), "close-standby")
        time.sleep(0.02)
        return ack

    def shutdown(self, mode: int = 0, secs: int = 0):
        try:
            self.write(bytes.fromhex("ffd9ffd9"), "sync-stop")
            time.sleep(0.02)
            self.write(build_packet(0x14, bytes([mode & 0xFF, secs & 0xFF])), "cmd14")
            time.sleep(0.3)
        except OSError:
            pass


def main(argv=None):
    ap = argparse.ArgumentParser(description="Cliente LCD Jungle Leopard (USB CDC)")
    ap.add_argument("--port", default=None, help="porta serial (padrao: detectar VID_33C3&PID_7792)")
    ap.add_argument("--pid", default="7792", help="PID hex (padrao 7792)")
    ap.add_argument("--image", default=None, help="imagem a enviar (qualquer formato; convertida p/ 960x480 JPEG se preciso)")
    ap.add_argument("--loop", type=int, default=1, help="quantas vezes enviar a imagem (padrao 1)")
    ap.add_argument("--fps", type=float, default=5.0, help="FPS do loop (padrao 5)")
    ap.add_argument("--brightness", type=int, default=None, help="0..100 (padrao: o do GET_INFO)")
    ap.add_argument("--info-only", action="store_true", help="so abre, le GET_INFO e fecha")
    args = ap.parse_args(argv)

    port = args.port or find_port(args.pid)
    if not port:
        print("Dispositivo nao encontrado via PnP (VID_33C3).", file=sys.stderr)
        return 2

    jpeg = None
    if args.image:
        jpeg = prepare_image(args.image)

    with LcdClient(port) as lcd:
        lcd.sync()
        time.sleep(0.2)
        info = lcd.get_info()
        print(json.dumps(info, ensure_ascii=False, indent=2))
        if args.info_only:
            return 0

        data = info.get("data", {})
        brightness = args.brightness if args.brightness is not None else int(data.get("brightness", 95))
        lcd.command(0x15, bytes([0x00, 0x03]), expect_ack=False)
        time.sleep(0.5)
        ack26 = lcd.command(0x26, bytes([0x0A]))
        print(f"ACK 0x26: {'OK' if lcd.check_ack(ack26, 0x26) else ack26.hex(' ')}")
        ack03 = lcd.set_brightness(brightness)
        print(f"ACK 0x03 (brilho {brightness}): {'OK' if lcd.check_ack(ack03, 0x03) else '(sem ACK) ' + ack03.hex(' ')}")

        if jpeg is None:
            print("Nenhuma --image informada; encerrando apos o handshake.")
            lcd.shutdown()
            return 0

        interval = 1.0 / max(0.1, args.fps)
        for i in range(max(1, args.loop)):
            lcd.send_jpeg(jpeg)
            print(f"frame {i + 1}/{args.loop} enviado ({len(jpeg)} B)")
            time.sleep(interval)
        lcd.shutdown()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
