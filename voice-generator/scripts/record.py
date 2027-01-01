"""Windows用の本人録音。入力の列挙だけでは録音しない。"""
import io
import re
import shutil
import subprocess
import sys
import threading
import time
import uuid
import wave

import voice


def microphones(ffmpeg):
    # DirectShow は列挙だけでも終了コードが非ゼロになる。
    result = subprocess.run([ffmpeg, "-hide_banner", "-list_devices", "true",
                             "-f", "dshow", "-i", "dummy"], capture_output=True,
                            timeout=12, creationflags=subprocess.CREATE_NO_WINDOW)
    names = re.findall(r'"([^"\r\n]+)" \(audio\)', result.stderr.decode("utf8", "replace"))
    return [n for n in names if names.count(n) == 1 and not any(c in n for c in ":\ufffd")]


def save_take(raw):
    # 収録中はメモリ内に保持。停止後に検査したWAVだけを新規保存する。
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav:
        wav.setparams((1, 2, 24000, 0, "NONE", ""))
        wav.writeframes(raw)
    data = buf.getvalue()
    info = voice.inspect(data, True)
    path = voice.local("recordings", "take-" + uuid.uuid4().hex[:12], ".wav")
    voice.save(path, data)
    return path, info


def capture(ffmpeg, mic, stop, raw):
    cmd = [ffmpeg, "-hide_banner", "-loglevel", "error", "-f", "dshow",
           "-i", "audio=" + mic, "-t", "20", "-ac", "1", "-ar", "24000",
           "-f", "s16le", "pipe:1"]
    with subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW) as proc:
        # 入力待ちで画面を固めず、停止要求とタイムアウトはこの子プロセスだけに適用。
        def read():
            while chunk := proc.stdout.read1(8192):
                raw.extend(chunk)

        reader = threading.Thread(target=read)
        reader.start()
        deadline = time.monotonic() + 25
        while proc.poll() is None and not stop.wait(0.05) and time.monotonic() < deadline:
            pass
        interrupted = proc.poll() is None
        if interrupted:
            proc.terminate()
        code = proc.wait()
        reader.join()
        if (interrupted and not stop.is_set()) or (code and not interrupted):
            raise OSError("マイクの接続・使用許可を確認してください。")
    return save_take(raw)


def window(ffmpeg, devices):
    import tkinter as tk
    from tkinter import ttk
    import winsound
    from concurrent.futures import ThreadPoolExecutor

    root = tk.Tk()
    root.title("本人音声の録音")
    box = ttk.Frame(root, padding=20)
    box.pack()
    status = tk.StringVar(value="待機中。マイクを選んでください。")
    ttk.Label(box, textvariable=status, wraplength=500).pack()
    selector = ttk.Combobox(box, values=devices, state="readonly", width=52)
    selector.pack(pady=10)
    if len(devices) == 1:
        selector.current(0)
    ttk.Label(box, wraplength=500, font=("", 14),
              text="今日はいい天気ですね。朝ごはんを食べたら、近くの公園まで歩いてみようと思います。帰りにパンを買ってこようかな。").pack(pady=10)
    ttk.Label(box, text="「録音中」が出たら話してください。3〜20秒、停止後に端末内に保存します。").pack()
    stop = threading.Event()
    raw = bytearray()
    result = None
    closing = False

    def poll():
        if not result.done():
            if raw and not stop.is_set():
                status.set(f"録音中  {len(raw)/48000:.1f} 秒")
            root.after(100, poll)
            return
        start.config(state="normal")
        finish.config(state="disabled")
        selector.config(state="readonly")
        try:
            path, info = result.result()
        except (OSError, ValueError, EOFError, wave.Error):
            status.set("保存できませんでした。マイクの接続と許可を確認し、3秒以上話してください。")
            return
        warning = " 音割れに注意" if info["check_peak"] else ""
        status.set(f"保存済み {info['seconds']:.1f} 秒{warning}\n{path}")
        play.config(state="normal", command=lambda: winsound.PlaySound(
            str(path), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT))
        if closing:
            root.destroy()

    def begin():
        nonlocal result, closing
        if selector.get() not in devices:
            status.set("使用するマイクを選択してください。")
            return
        winsound.PlaySound(None, 0)
        closing = False
        stop.clear()
        raw.clear()
        for control in (start, selector, play):
            control.config(state="disabled")
        finish.config(state="normal")
        status.set("準備中…")
        result = pool.submit(capture, ffmpeg, selector.get(), stop, raw)
        poll()

    def close():
        nonlocal closing
        if str(finish["state"]) == "normal":
            closing = True
            stop.set()
        else:
            root.destroy()

    start = ttk.Button(box, text="録音開始", command=begin)
    finish = ttk.Button(box, text="停止して保存", command=stop.set, state="disabled")
    play = ttk.Button(box, text="聞き返す", state="disabled")
    for button in (start, finish, play):
        button.pack(side="left", expand=True, pady=12)
    root.protocol("WM_DELETE_WINDOW", close)
    with ThreadPoolExecutor(max_workers=1) as pool:
        root.mainloop()


if __name__ == "__main__":
    exe = shutil.which("ffmpeg.exe")
    if sys.platform != "win32" or not exe:
        sys.exit("Windows と DirectShow 対応の FFmpeg が必要です。")
    devices = microphones(exe)
    if not devices:
        sys.exit("識別できる入力がありません。端末の録音アプリで収録してください。")
    window(exe, devices)
