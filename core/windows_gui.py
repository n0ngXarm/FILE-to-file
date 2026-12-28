"""Cross-platform desktop GUI for FILE-to-file (Windows primary, Linux/macOS fallback)."""
import os
import queue
import shutil
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from core.auto_convert import execute_conversion, get_ready_options_for_files


def _open_folder(folder: Path):
    if sys.platform == "win32":
        os.startfile(str(folder))
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(folder)])
    else:
        subprocess.Popen(["xdg-open", str(folder)])


def _backend_summary() -> str:
    tools = [
        ("Pillow", True),
        ("FFmpeg", bool(shutil.which("ffmpeg"))),
        ("LibreOffice", bool(shutil.which("soffice") or shutil.which("libreoffice"))),
        ("Poppler", bool(shutil.which("pdftoppm"))),
    ]
    ready = [name for name, ok in tools if ok]
    missing = [name for name, ok in tools if not ok]
    text = f"พร้อมใช้งาน: {', '.join(ready)}"
    if missing:
        text += f"  ·  ตัวแปลงเสริมที่ยังไม่ได้ติดตั้ง: {', '.join(missing)}"
    return text


def main(paths=(), smoke=False):
    root = tk.Tk()
    root.title("FILE-to-file — แปลงไฟล์ออฟไลน์")
    root.geometry("760x540")
    root.minsize(640, 460)
    try:
        icon_path = Path(__file__).resolve().parents[1] / "assets" / "app.ico"
        if icon_path.is_file():
            root.iconbitmap(str(icon_path))
    except tk.TclError:
        pass

    items = [str(Path(p).absolute()) for p in paths if Path(p).is_file()]
    current_options = []
    last_output_dir = None
    events = queue.Queue()
    busy = False

    container = ttk.Frame(root, padding=14)
    container.pack(fill="both", expand=True)

    header = ttk.Frame(container)
    header.pack(fill="x", pady=(0, 8))
    ttk.Label(header, text="FILE-to-file", font=("Segoe UI", 15, "bold")).pack(side="left")
    ttk.Label(header, text="แปลงไฟล์ออฟไลน์ 100% ไม่เขียนทับไฟล์เดิม").pack(side="left", padx=(10, 0))

    ttk.Label(container, text=_backend_summary(), foreground="#555555", wraplength=720).pack(anchor="w", pady=(0, 8))

    # File list card
    files_frame = ttk.LabelFrame(container, text="ไฟล์ที่เลือก", padding=8)
    files_frame.pack(fill="both", expand=True, pady=(0, 10))

    list_wrap = ttk.Frame(files_frame)
    list_wrap.pack(fill="both", expand=True)
    listing = tk.Listbox(list_wrap, selectmode="extended", height=8)
    scrollbar = ttk.Scrollbar(list_wrap, orient="vertical", command=listing.yview)
    listing.configure(yscrollcommand=scrollbar.set)
    listing.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

    file_btns = ttk.Frame(files_frame)
    file_btns.pack(fill="x", pady=(8, 0))

    # Target format section
    target_frame = ttk.LabelFrame(container, text="เลือกรูปแบบปลายทางที่พร้อมใช้", padding=8)
    target_frame.pack(fill="x", pady=(0, 10))

    format_var = tk.StringVar()
    format_combo = ttk.Combobox(target_frame, textvariable=format_var, state="readonly")
    format_combo.pack(fill="x")

    hint_var = tk.StringVar(value="เลือกไฟล์ด้านบนเพื่อแสดงรูปแบบที่แปลงได้ทันที")
    ttk.Label(target_frame, textvariable=hint_var, foreground="#555555", wraplength=700).pack(anchor="w", pady=(6, 0))

    # Status and action footer
    progress = ttk.Progressbar(container, mode="indeterminate")
    progress.pack(fill="x", pady=(0, 6))

    footer = ttk.Frame(container)
    footer.pack(fill="x")
    status_var = tk.StringVar(value="พร้อมใช้งาน")
    ttk.Label(footer, textvariable=status_var, wraplength=460).pack(side="left", fill="x", expand=True)

    open_btn = ttk.Button(footer, text="เปิดโฟลเดอร์ปลายทาง", state="disabled")
    open_btn.pack(side="right", padx=(6, 0))
    convert_btn = ttk.Button(footer, text="เริ่มแปลงไฟล์", state="disabled")
    convert_btn.pack(side="right")

    controls = []

    def update_targets():
        nonlocal current_options
        current_options = []
        format_combo["values"] = []
        format_var.set("")
        if not items:
            hint_var.set("เพิ่มไฟล์อย่างน้อย 1 ไฟล์ (รองรับรูปภาพ, PDF, วิดีโอ, เสียง, เอกสาร)")
            convert_btn.state(["disabled"])
            return
        try:
            infos, ready, unavailable = get_ready_options_for_files(items)
        except Exception as exc:
            hint_var.set(f"ตรวจสอบไฟล์ไม่สำเร็จ: {exc}")
            convert_btn.state(["disabled"])
            return
        current_options = ready
        if ready:
            labels = [f"{opt[0].upper()} — {opt[1]}" for opt in ready]
            format_combo["values"] = labels
            format_combo.current(0)
            note = f"ตรวจพบ: {infos[0].get('desc', infos[0].get('category', ''))}"
            if unavailable:
                hidden = ", ".join(item["key"].upper() for item in unavailable[:8])
                note += f"  (ซ่อนที่ยังไม่พร้อม: {hidden})"
            hint_var.set(note)
            if not busy:
                convert_btn.state(["!disabled"])
        else:
            reasons = list(dict.fromkeys(item["reason"] for item in unavailable))
            hint_var.set("ยังไม่พบรูปแบบที่พร้อมแปลง: " + ("; ".join(reasons) if reasons else "กรุณาเลือกไฟล์ประเภทเดียวกัน"))
            convert_btn.state(["disabled"])

    def refresh_list():
        listing.delete(0, "end")
        for item in items:
            listing.insert("end", f"{os.path.basename(item)}  —  {os.path.dirname(item)}")
        update_targets()

    def add_files():
        selected = filedialog.askopenfilenames(parent=root, title="เลือกไฟล์ที่ต้องการแปลง")
        for path in selected:
            norm = str(Path(path).absolute())
            if norm not in items and Path(norm).is_file():
                items.append(norm)
        refresh_list()

    def remove_selected():
        for idx in reversed(listing.curselection()):
            items.pop(idx)
        refresh_list()

    def clear_files():
        items.clear()
        refresh_list()

    def open_last_folder():
        if last_output_dir and Path(last_output_dir).is_dir():
            try:
                _open_folder(Path(last_output_dir))
            except OSError as exc:
                messagebox.showerror("FILE-to-file", f"เปิดโฟลเดอร์ไม่สำเร็จ:\n{exc}", parent=root)

    open_btn.configure(command=open_last_folder)

    def worker(option, selected_files):
        _, _, module, action = option
        try:
            outputs, errors = execute_conversion(module, action, selected_files)
            events.put((outputs, errors))
        except Exception as exc:
            events.put(([], [str(exc)]))

    def start_conversion():
        nonlocal busy
        if busy or not items or not current_options:
            return
        idx = format_combo.current()
        if idx < 0 or idx >= len(current_options):
            return
        option = current_options[idx]
        busy = True
        status_var.set(f"กำลังแปลง {len(items)} ไฟล์เป็น {option[0].upper()}...")
        progress.start(12)
        for btn in controls:
            btn.state(["disabled"])
        convert_btn.state(["disabled"])
        threading.Thread(target=worker, args=(option, list(items)), daemon=True).start()

    convert_btn.configure(command=start_conversion)

    for label, cmd in [
        ("เพิ่มไฟล์…", add_files),
        ("นำที่เลือกออก", remove_selected),
        ("ล้างรายการ", clear_files),
    ]:
        btn = ttk.Button(file_btns, text=label, command=cmd)
        btn.pack(side="left", padx=(0, 6))
        controls.append(btn)

    def poll():
        nonlocal busy, last_output_dir
        try:
            outputs, errors = events.get_nowait()
        except queue.Empty:
            pass
        else:
            busy = False
            progress.stop()
            for btn in controls:
                btn.state(["!disabled"])
            if current_options:
                convert_btn.state(["!disabled"])
            if outputs:
                last_output_dir = str(Path(outputs[0]).parent)
                open_btn.state(["!disabled"])
                status_var.set(f"แปลงสำเร็จ {len(outputs)} ไฟล์ (บันทึกไว้ข้างต้นฉบับโดยไม่เขียนทับ)")
            else:
                status_var.set("แปลงไฟล์ไม่สำเร็จ")
            if errors:
                messagebox.showerror("FILE-to-file", "\n".join(errors), parent=root)
        root.after(100, poll)

    def on_close():
        if busy:
            messagebox.showinfo("FILE-to-file", "กรุณารอให้การแปลงไฟล์เสร็จก่อนปิดโปรแกรม", parent=root)
        else:
            root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_close)
    refresh_list()
    poll()
    if smoke:
        root.after(300, root.destroy)
    root.mainloop()
